import argparse
import html
import json
import os
import re
import smtplib
import ssl
import subprocess
import sys
import time
from contextlib import contextmanager
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path

from market import quote, positive, require
from rules import evaluate, levels, money, stamp, validate

ROOT = Path(__file__).resolve().parent
CLOUD = os.getenv("GITHUB_ACTIONS") == "true"
STATE = ROOT / ("history/state.json" if CLOUD else "state.json")
KEYS = ("GMAIL_USER", "GMAIL_APP_PASSWORD", "EMAIL_TO")


def read(path):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs))
        return dict(pairs)

    return json.loads(path.read_text("utf-8-sig"), object_pairs_hook=unique)


@contextmanager
def lock():
    # O sistema libera o bloqueio mesmo se o processo morrer.
    with (ROOT / "state.lock").open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def save(s):
    tmp = STATE.with_suffix(".tmp")
    with tmp.open("w", encoding="utf8") as f:
        json.dump(s, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(STATE)
    if CLOUD:
        for args in (
            ["add", "-f", "state.json"],
            ["commit", "--allow-empty", "-m", "Atualizar monitor"],
            ["push", "origin", "HEAD:estado"],
        ):
            subprocess.run(["git", *args], cwd=STATE.parent, check=True, timeout=30)


def message(c, q, notes):
    lines = list(notes)
    url = "https://www.tradingview.com/chart/?symbol=COINBASE%3ABTCUSD"
    if q:
        p = q["p"]
        if q["source"] == "Kraken":
            url = url.replace("COINBASE", "KRAKEN")
        lines += [
            f"Última cotação • {money(p)} • {q['source']} BTC/USD",
            stamp(q["t"]) + " • Brasília",
            f"1 h {q['hour']:+.2f}%  |  24 h {q['day']:+.2f}%",
            f"Mínima 24 h {money(q['lo'])}  |  Máxima {money(q['hi'])}",
        ]
        below = [x for g, x, _ in levels(c) if g == "down" and x < p]
        above = [x for g, x, _ in levels(c) if g != "down" and x > p]
        lines += [
            "Próxima baixa • " + (money(max(below)) if below else "nenhuma"),
            "Próxima alta • " + (money(min(above)) if above else "nenhuma"),
        ]
    else:
        lines.append("Sem cotação validada.")
    lines.append(
        "Horários de Brasília. Este aviso não constitui recomendação financeira."
    )
    m = EmailMessage()
    m["Subject"] = (
        "BTC WATCH • "
        + " ".join(notes[0].split())[:95]
        + (f" (+{len(notes) - 1})" if len(notes) > 1 else "")
    )
    m["Date"] = formatdate()
    m["Message-ID"] = make_msgid(domain="btc-watch.invalid")
    m.set_content("\n".join(lines) + "\nGráfico • " + url)
    cards = "".join(
        '<p style="padding:10px;background:#eef4f5">' + html.escape(x) + "</p>"
        for x in lines
    )
    m.add_alternative(
        '<div style="max-width:560px;margin:auto;font:16px Arial;color:#123442">'
        "<h2>BTC WATCH</h2>"
        + cards
        + '<a href="'
        + url
        + '">Abrir gráfico BTC/USD</a></div>',
        subtype="html",
    )
    return m


def send(m):
    user, password, to = [os.environ[k].strip() for k in KEYS]
    for address in (user, to):
        require(re.fullmatch(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}", address))
    m["From"] = user
    m["To"] = to
    with smtplib.SMTP_SSL(
        "smtp.gmail.com", 465, timeout=15, context=ssl.create_default_context()
    ) as smtp:
        smtp.login(user, password.replace(" ", ""))
        require(not smtp.send_message(m))


def cycle(c):
    s = read(STATE) if CLOUD or STATE.exists() else {"version": 1, "pending": []}
    require(s["version"] == 1 and isinstance(s["pending"], list))
    now = int(time.time())
    last = s.get("last", {}).get("t", 0)
    try:
        q = quote(last)
    except ConnectionError:
        q = None
        since = s.setdefault("failure", last or now)
        if now - since >= 60 * c["failure_minutes"] and not s.get("warned"):
            s["pending"].append("⚠ Falha no monitoramento desde " + stamp(since))
            s["warned"] = True
    if q:
        if s.pop("warned", False):
            s["pending"].append("Consultas restabelecidas • " + stamp(q["t"]))
        s.pop("failure", None)
        s["pending"].extend(evaluate(c, s, q))
        print(q["source"], money(q["p"]), stamp(q["t"]))
    # Confirmar persistência remota antes de tentar SMTP.
    save(s)
    if not all(os.getenv(k) for k in KEYS):
        print("::warning::E-mail inativo. Configure os três Secrets. Fila preservada.")
    elif s["pending"]:
        send(message(c, s.get("last"), s["pending"]))
        s["pending"] = []
        s["sent"] = int(time.time())
        # Contar a pausa a partir da entrega ao servidor, inclusive após falhas.
        for f in s.get("flags", {}).values():
            if f.get("queued", 0) > s.get("ack", 0):
                f["queued"] = s["sent"]
        s["ack"] = max(s["sent"], s.get("last", {}).get("t", 0))
        save(s)
        print("Gmail aceitou a mensagem.")
    if not q:
        raise ConnectionError()


def main():
    sys.stdout.reconfigure(encoding="utf8")
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--simulate", nargs="+", type=float)
    modes.add_argument("--preview", action="store_true")
    modes.add_argument("--test-email", action="store_true")
    a = parser.parse_args()
    c = read(ROOT / "config.json")
    validate(c)
    if a.simulate:
        s = {}
        t = int(time.time())
        for p in a.simulate:
            q = dict(t=t, p=positive(p), bars={}, hour=0, day=0, source="Simulação")
            print(money(p), evaluate(c, s, q))
            t += 300
        return
    if not CLOUD and (ROOT / ".env").exists() and not a.preview:
        for line in (ROOT / ".env").read_text("utf-8-sig").splitlines():
            k, _, v = line.partition("=")
            if k in KEYS:
                os.environ.setdefault(k, v.strip())
    if a.preview or a.test_email:
        q = quote()
        m = message(c, q, ["Teste"] + evaluate(c, {}, q))
        print(m.get_body(("plain",)).get_content())
        if a.test_email:
            send(m)
            print("Gmail aceitou o teste.")
        else:
            (ROOT / "preview.eml").write_bytes(m.as_bytes())
        return
    with lock():
        cycle(c)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        # Respostas SMTP podem conter endereços. Não exibir a exceção completa.
        print("Falha:", type(e).__name__)
        sys.exit(1)

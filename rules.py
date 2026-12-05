from datetime import datetime
from zoneinfo import ZoneInfo
from market import positive, require

BR = ZoneInfo("America/Sao_Paulo")


def local(t):
    return datetime.fromtimestamp(t, BR)


def stamp(t):
    return local(t).strftime("%d/%m/%Y %H:%M:%S")


def money(p):
    return "US$ " + format(p, ",.2f").translate(str.maketrans(",.", ".,"))


def levels(c):
    for group in ("down", "up", "profit"):
        for x, label in c[group].items():
            yield group, positive(x), label


def validate(c):
    require(c["pair"] == "BTC-USD")
    seen = set()
    for g, x, label in levels(c):
        require(isinstance(label, str) and label.strip() and (g, x) not in seen)
        seen.add((g, x))
    for k in ("hour", "day"):
        require(isinstance(c[k], list) and len(set(c[k])) == len(c[k]))
        for x in c[k]:
            require(type(x) in (float, int) and 0 < abs(x) < 100)
    for k in ("before_minutes", "after_minutes", "failure_minutes", "cooldown_minutes"):
        require(type(c[k]) is int and c[k] >= 0)
    require(type(c["reset_pct"]) in (float, int) and 0 < c["reset_pct"] < 100)
    h = c["daily_hour"]
    require(h is None or type(h) is int and 0 <= h < 24)
    for label, date in c["events"].items():
        require(label.strip() and datetime.fromisoformat(date).tzinfo is not None)


def evaluate(c, s, q):
    t, p = q["t"], q["p"]
    old = s.get("last", {})
    same = old.get("source") == q["source"]
    notes = []
    if not old:
        notes.append("Monitor iniciado • condições já atingidas")
    if old and not same:
        print("Mudança de bolsa. Avaliação pontual.")
    # Somente minutos inteiros posteriores à amostra anterior.
    bars = sorted((k, v) for k, v in q["bars"].items() if same and k >= old["t"])
    if (
        same
        and q["source"] != "Simulação"
        and len(bars) < max(0, t // 60 - (old["t"] + 59) // 60)
    ):
        print("Histórico parcial entre consultas")
    flags = s.setdefault("flags", {})
    active = set()
    reset = c["reset_pct"] / 100

    def check(key, hit, away, msg):
        active.add(key)
        f = flags.setdefault(key, {"armed": True})
        if hit and f["armed"]:
            f["armed"] = False
            # Guardar o toque mesmo quando ocorrer durante a pausa.
            f.setdefault("waiting", msg)
        if away:
            f["armed"] = True

    for group, x, label in levels(c):
        key = f"{group}:{x}"
        down = group == "down"
        kind = {"down": "Baixa", "up": "Recuperação", "profit": "Revisão de lucro"}[
            group
        ]
        msg = f"{kind} • {money(x)} • {label}"
        # Extremo prova toque, fechamento prova afastamento posterior.
        points = (bars if key in flags else []) + [(t, (p, p, p))]
        for k, (low, high, close) in points:
            check(
                key,
                low <= x if down else high >= x,
                close >= round(x * (1 + reset), 8)
                if down
                else close <= round(x * (1 - reset), 8),
                f"{msg} • {q['source']} • " + ("minuto " if k != t else "") + stamp(k),
            )

    for period, title in (("hour", "1 h"), ("day", "24 h")):
        for x in c[period]:
            v = q[period] * (1 if x > 0 else -1)
            check(
                f"{period}:{float(x)}",
                v > abs(x),
                v <= max(0, abs(x) - c["reset_pct"]),
                f"{'Alta' if x > 0 else 'Queda'} superior a {abs(x)}% em {title} "
                f"({q[period]:+.2f}%) • {q['source']} • {stamp(t)}",
            )
    count = 0
    for key in list(flags):
        f = flags[key]
        if key not in active:
            del flags[key]
        elif "waiting" in f and t - f.get("queued", 0) >= 60 * c["cooldown_minutes"]:
            notes.append(f.pop("waiting"))
            f["queued"] = t
            count += 1

    for label, date in c["events"].items():
        at = datetime.fromisoformat(date).timestamp()
        event = s.setdefault("events", {}).setdefault(label + date, {})
        if at - c["before_minutes"] * 60 <= t < at:
            if "base" not in event:
                notes.append(f"Agenda • {label} às {stamp(at)}")
            event["base"] = [p, t, q["source"]]
        due = at + c["after_minutes"] * 60
        if due <= t <= due + 86400 and not event.get("done"):
            event["done"] = True
            base = event.get("base")
            detail = "sem amostra anterior comparável"
            if base and base[2] == q["source"]:
                detail = f"{100 * (p / base[0] - 1):+.2f}% desde {stamp(base[1])} ({money(base[0])})"
            notes.append(
                f"Após {label} • {detail}. A variação não demonstra causalidade."
            )

    today = str(local(t).date())
    s["count"] = count + (s.get("count", 0) if today == s.get("date") else 0)
    s["date"] = today
    if (
        c["daily_hour"] is not None
        and local(t).hour >= c["daily_hour"]
        and s.get("daily") != today
    ):
        s["daily"] = today
        notes.append(
            f"Monitor ativo • {s['count']} alertas de mercado registrados hoje até agora"
        )
    s["brasilia"] = stamp(t)
    s["last"] = {k: v for k, v in q.items() if k != "bars"}
    return notes

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import main
import market
from rules import evaluate, validate


class Monitor(unittest.TestCase):
    def setUp(self):
        self.c = dict(
            pair="BTC-USD",
            down={"40000": "A", "35000": "B"},
            up={"47000": "C"},
            profit={},
            hour=[-3],
            day=[-5, -10, 5, 10],
            reset_pct=2,
            cooldown_minutes=60,
            daily_hour=None,
            failure_minutes=30,
            events={},
            before_minutes=30,
            after_minutes=60,
        )
        self.s = {}
        self.q = dict(
            t=1800000000,
            source="Coinbase",
            hi=60000,
            lo=30000,
            p=41000,
            bars={},
            hour=0,
            day=0,
        )
        evaluate(self.c, self.s, self.q)

    def step(self, p, dt=60, **kw):
        self.q.update(t=self.q["t"] + dt, p=p, **kw)
        return evaluate(self.c, self.s, self.q)

    def test_cross_restart_reset(self):
        self.assertIn("40.000", self.step(39900)[0])
        self.s = json.loads(json.dumps(self.s))
        for p in [39900, 40799, 39900, 40800, 39900]:
            self.assertFalse(self.step(p))
        self.assertEqual(len(self.step(39900, 3600)), 1)
        self.assertFalse(self.step(39900, 3600))

    def test_recovery(self):
        self.assertIn("Recuperação", self.step(47000)[0])
        self.assertFalse(self.step(48000))

    def test_multi(self):
        self.assertEqual(len(self.step(34000)), 2)
        self.assertEqual(len(evaluate(self.c, {}, self.q)), 3)

    def test_candle(self):
        self.assertIn(
            "minuto", self.step(41000, bars={1800000000: (39100, 41000, 41000)})[0]
        )

    def test_percent(self):
        self.assertFalse(self.step(41000, hour=-3, day=-5))
        self.assertEqual(len(self.step(41000, hour=-3.1, day=-11)), 3)
        self.assertEqual(len(self.step(41000, day=11)), 2)

    def test_api(self):
        with patch("market.sample", side_effect=TimeoutError) as mock:
            with self.assertRaises(ConnectionError):
                market.quote()
            self.assertEqual(mock.call_count, 2)

    def test_validation(self):
        validate(main.read(main.ROOT / "config.json"))
        for p in [0, -1, float("inf"), float("nan")]:
            with self.assertRaises(ValueError):
                market.positive(p)

    def test_email(self):
        m = main.message(self.c, self.q, ["<teste>"])
        self.assertIn("&lt;teste&gt;", m.get_body(("html",)).get_content())
        self.assertIn("Brasília", m.get_body(("plain",)).get_content())

    def test_queue(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(main, "STATE", Path(d) / "state.json"),
            patch.object(main, "CLOUD", False),
            patch.dict(os.environ, dict.fromkeys(main.KEYS, "sentinela")),
            patch.object(main, "quote", return_value=self.q),
            patch.object(main, "send") as send,
            redirect_stdout(io.StringIO()) as log,
        ):
            send.side_effect = OSError()
            with self.assertRaises(OSError):
                main.cycle(self.c)
            state = main.read(main.STATE)
            self.assertTrue(state["pending"])
            self.assertNotIn("sent", state)
            send.side_effect = None
            main.cycle(self.c)
            main.cycle(self.c)
            self.assertEqual(send.call_count, 2)
            self.assertFalse(main.read(main.STATE)["pending"])
            self.assertNotIn("sentinela", log.getvalue() + main.STATE.read_text("utf8"))
            main.STATE.write_text("{")
            with self.assertRaises(ValueError):
                main.cycle(self.c)
            self.assertEqual(main.STATE.read_text(), "{")

    def test_event(self):
        from rules import local

        self.c["events"] = {"CPI": local(self.q["t"] + 120).isoformat()}
        self.assertIn("Agenda", self.step(41000)[0])
        self.assertIn("+1.00%", self.step(41410, 3660)[0])
        self.assertFalse(self.step(41410))

    def test_failure_warning(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(main, "STATE", Path(d) / "s.json"),
            patch.object(main, "CLOUD", False),
            patch.object(main, "quote", side_effect=ConnectionError),
            patch.dict(os.environ, dict.fromkeys(main.KEYS, "teste")),
            patch.object(main, "send") as send,
        ):
            self.c["failure_minutes"] = 0
            for _ in range(2):
                with self.assertRaises(ConnectionError):
                    main.cycle(self.c)
            send.assert_called_once()

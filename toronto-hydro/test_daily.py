"""Tests run on an isolated ledger. The optional integration test reads a real IESO month."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import pandas as pd
import daily


class TestDaily(unittest.TestCase):
    def test_date(self):
        for ts, expected in [("2026-12-13T04:59Z","2026-12-13"), ("2026-12-13T05:00Z","2026-12-14"),
                             ("2026-03-08T16:00Z","2026-03-09"), ("2026-11-01T17:00Z","2026-11-02")]:
            self.assertEqual(daily.tomorrow(datetime.fromisoformat(ts)),expected)

    def test_issue_once(self):
        record = dict(issued="2026-12-12T18:00Z",forecast=[600]*24,model="fixture")
        with TemporaryDirectory() as folder, patch.object(daily, "LEDGER", Path(folder)/"test.json"), \
             patch.object(daily.study, "OUT",Path(folder)), patch.object(daily,"forecast",return_value=record) as fit, \
             patch.object(daily,"now",return_value=datetime(2026,12,12,18,tzinfo=timezone.utc)), \
             patch.object(daily,"releases",side_effect=[OSError(),{"202607":"2026-11-03"}]):
            with self.assertRaises(OSError):
                daily.run()
            daily.run()
            self.assertEqual(json.loads(daily.LEDGER.read_bytes())["forecasts"],{"2026-12-13":record})
            fit.assert_called_once()

    def test_incomplete(self):
        with patch.object(daily.study,"aggregate",return_value=pd.DataFrame({"DATE":["2026-07-14"],"HOUR":[1]})):
            book = {"forecasts":{"2026-07-14":{}},"actuals":{}}
            with self.assertRaises(ValueError):
                daily.reconcile(book,{"202607":"2026-11-03"},"2026-12-01")
            self.assertFalse(book["actuals"])

    @unittest.skipUnless(os.getenv("CHECK_IESO"),"optional archive test")
    def test_actuals(self):
        day = "2026-07-14"
        release = daily.releases()
        book = {"forecasts":{day:{}},"actuals":{}}
        daily.reconcile(book,release,"2026-10-01")
        self.assertFalse(book["actuals"])
        daily.reconcile(book,release,"2026-12-12")
        actual = book["actuals"][day]
        history = pd.read_csv(daily.HISTORY)
        self.assertEqual(actual["mwh"],history[history.time.str.startswith(day)].mwh.tolist())
        self.assertEqual(actual["published"],"2026-11-03")
        with patch.object(daily.study,"aggregate",side_effect=AssertionError):
            daily.reconcile(book,release,"2026-12-12")


if __name__ == "__main__":
    unittest.main()

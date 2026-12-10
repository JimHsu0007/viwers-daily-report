import json
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import daily_report_line_bot as report


class DailyReportTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.snapshot = Path(self.directory.name) / "daily_metrics.json"
        self.fixed_now = datetime(2026, 12, 10, 9, 5, tzinfo=report.TZ_TAIPEI)
        self.enterContext(patch.object(report, "SNAPSHOT_PATH", self.snapshot))
        self.clock = self.enterContext(patch.object(report, "datetime"))
        self.clock.now.return_value = self.fixed_now
        self.enterContext(patch.dict(os.environ, {
            "LINE_CHANNEL_ACCESS_TOKEN": "test-token",
            "LINE_TO_ID": "test-recipient",
            "META_ACCESS_TOKEN": "test-meta",
            "FB_PAGE_ID": "test-page",
            "GA4_PROPERTY_ID": "test-property",
            "GA4_CREDENTIALS_JSON": "{}",
        }, clear=True))
        self.meta = self.enterContext(patch.object(
            report, "meta_followers_report", return_value=(120, 60, "example")))
        self.ga = self.enterContext(patch.object(
            report, "ga4_two_days", return_value=((12, 15, 30), (10, 12, 20))))
        self.push = self.enterContext(patch.object(report, "line_push"))

    def test_success_persists_and_second_run_skips_all_apis(self):
        report.main()
        self.push.assert_called_once()
        self.assertEqual(json.loads(self.snapshot.read_text())["date"], "2026-12-09")
        self.meta.reset_mock()
        self.ga.reset_mock()
        report.main()
        self.push.assert_called_once()
        self.meta.assert_not_called()
        self.ga.assert_not_called()

    def test_previous_day_comparison_is_preserved(self):
        report.save_snapshot("2026-12-08", 100, 50)
        report.main()
        message = self.push.call_args.args[2]
        self.assertIn("20 / +20.0%", message)
        self.assertIn("10 / +20.0%", message)
        self.assertEqual(self.ga.call_args.args[-2:], ("2026-12-09", "2026-12-08"))

    def test_failed_push_does_not_mark_report_as_sent(self):
        report.save_snapshot("2026-12-08", 100, 50)
        self.push.side_effect = RuntimeError("test failure")
        with self.assertRaisesRegex(RuntimeError, "test failure"):
            report.main()
        self.assertEqual(json.loads(self.snapshot.read_text())["date"], "2026-12-08")

    def test_next_day_sends_new_report(self):
        report.save_snapshot("2026-12-09", 100, 50)
        self.clock.now.return_value = datetime(2026, 12, 11, 9, 5, tzinfo=report.TZ_TAIPEI)
        report.main()
        self.push.assert_called_once()
        self.assertEqual(json.loads(self.snapshot.read_text())["date"], "2026-12-10")


if __name__ == "__main__":
    unittest.main()

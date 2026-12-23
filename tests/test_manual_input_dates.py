"""Manual reports accept common date formats without breaking exchange-date validation."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import screener


class ReachedExactSession(Exception):
    pass


class TestManualReportDateNormalization(unittest.TestCase):
    def args(self, value):
        return SimpleNamespace(
            as_of=value, start="2026-10-16", csv=None,
            cache="data/archive", output="output", etf_csv=None,
            sectors=None, allow_stale=False,
        )

    def test_manual_date_formats_are_normalized(self):
        for requested in ("20261123", "2026/11/23", "2026-11-23"):
            with self.subTest(requested=requested):
                args = self.args(requested)
                with patch.object(screener, "cli", return_value=args), \
                     patch.object(screener.ds, "session", return_value=object()), \
                     patch.object(screener, "choose_exact_session", side_effect=ReachedExactSession) as exact:
                    with self.assertRaises(ReachedExactSession):
                        screener.main()
                self.assertEqual(args.as_of, "2026-11-23")
                self.assertEqual(exact.call_args.args[1], "2026-11-23")

    def test_invalid_date_is_rejected(self):
        with patch.object(screener, "cli", return_value=self.args("2026-13-23")):
            with self.assertRaises(ValueError):
                screener.main()


if __name__ == "__main__":
    unittest.main()

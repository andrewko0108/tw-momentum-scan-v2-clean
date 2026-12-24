"""Regression tests for transient HTTP origin errors during market data fetches."""
import unittest
from unittest.mock import MagicMock, Mock, patch

import requests

import data_sources as ds


def reply(status, payload=None):
    response = MagicMock()
    response.status_code = status
    response.__enter__.return_value = response
    response.json.return_value = payload
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(
            f"HTTP {status}", response=response)
    return response


class TestSourceOriginRetry(unittest.TestCase):
    @patch.object(ds.time, "sleep")
    def test_tpex_525_retries_then_recovers(self, sleep):
        s = Mock()
        failure = reply(525)
        payload = {"date": "2026/12/23", "tables": []}
        s.get.side_effect = [failure, reply(200, payload)]
        self.assertEqual(ds.fetch_json_reliably(
            s, "https://www.tpex.org.tw/www/zh-tw/afterTrading/dailyQuotes",
            params={"response": "json", "date": "2026/12/23"}), payload)
        self.assertEqual(s.get.call_count, 2)
        self.assertEqual(s.get.call_args_list[0], s.get.call_args_list[1])
        failure.json.assert_not_called()
        sleep.assert_called_once_with(5)

    @patch.object(ds.time, "sleep")
    def test_persistent_525_remains_a_failure(self, sleep):
        s = Mock()
        failure = reply(525)
        s.get.return_value = failure
        with self.assertRaisesRegex(ds.TemporarySourceError, "525"):
            ds.fetch_json_reliably(s, "https://www.tpex.org.tw/test")
        self.assertEqual(s.get.call_count, 4)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [5, 10, 20])
        failure.json.assert_not_called()

    @patch.object(ds.time, "sleep")
    def test_permanent_http_404_fails_without_retry(self, sleep):
        s = Mock()
        s.get.return_value = reply(404)
        with self.assertRaisesRegex(RuntimeError, "HTTP 404"):
            ds.fetch_json_reliably(s, "https://www.tpex.org.tw/test")
        self.assertEqual(s.get.call_count, 1)
        sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()

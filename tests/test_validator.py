"""Security acceptance tests T01-T10 for the HW14 report.

Run: python3 -m unittest discover -s tests -v
"""

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from validator import filter_valid_locations, validate_location  # noqa: E402
from fetch_weather import describe_error, generate_fallback_data  # noqa: E402

SAMPLE = {
    "city": "臺中市", "lat": 24.1477, "lon": 120.6736, "weather": "晴時多雲",
    "minT": 22, "maxT": 31, "pop": "10%", "ci": "舒適至悶熱",
}


def with_(**changes):
    item = copy.deepcopy(SAMPLE)
    item.update(changes)
    return item


class ValidatorTests(unittest.TestCase):
    def test_T01_sample_accepted(self):
        """T01 R01-R06: a well-formed record is accepted."""
        self.assertEqual(validate_location(SAMPLE), [])

    def test_T02_pop_zero_accepted(self):
        """T02 R03: PoP 0% is the lower bound and is accepted."""
        self.assertEqual(validate_location(with_(pop="0%")), [])

    def test_T03_pop_hundred_accepted(self):
        """T03 R03: PoP 100% is the upper bound and is accepted."""
        self.assertEqual(validate_location(with_(pop="100%")), [])

    def test_T04_pop_over_hundred_rejected(self):
        """T04 R03: PoP 101% is rejected."""
        self.assertIn("R03:pop", validate_location(with_(pop="101%")))

    def test_T05_min_above_max_rejected(self):
        """T05 R04: minT 28 > maxT 22 is rejected."""
        self.assertIn("R04:minT>maxT", validate_location(with_(minT=28, maxT=22)))

    def test_T06_missing_city_rejected(self):
        """T06 R01: a record without a city is rejected."""
        item = copy.deepcopy(SAMPLE)
        del item["city"]
        self.assertEqual(validate_location(item), ["R01:city"])

    def test_T07_string_temperature_rejected(self):
        """T07 R02: minT given as the string "22" is rejected."""
        self.assertIn("R02:minT", validate_location(with_(minT="22")))

    def test_T08_html_in_text_rejected(self):
        """T08 R02: HTML in a text field (stored-XSS payload) is rejected."""
        errors = validate_location(with_(city='<img src=x onerror=alert(1)>'))
        self.assertIn("R02:city:html", errors)

    def test_T09_errors_never_echo_values(self):
        """T09 R05: error codes name rule and field only, never the bad value."""
        payload = "<script>steal()</script>"
        errors = validate_location(with_(weather=payload, pop="999%"))
        self.assertTrue(errors)
        self.assertFalse(any(payload in e or "999" in e for e in errors))

    def test_T10_out_of_taiwan_rejected(self):
        """T10 R06: coordinates outside Taiwan are rejected."""
        self.assertIn("R06:lat", validate_location(with_(lat=48.85)))

    def test_fallback_and_published_data_valid(self):
        """Regression: built-in fallback data and the committed weather.json pass."""
        _, rejected = filter_valid_locations(generate_fallback_data())
        self.assertEqual(rejected, [])
        published = json.loads((ROOT / "public/data/weather.json").read_text(encoding="utf-8"))
        _, rejected = filter_valid_locations(published["locations"])
        self.assertEqual(rejected, [])


class SecretHandlingTests(unittest.TestCase):
    def test_T11_error_summary_hides_api_key(self):
        """T11 (M02): logged error summary never contains the request URL or API key."""
        key = "CWA-SECRET-123456"

        class FakeResponse:
            status_code = 401

        exc = Exception(f"401 Client Error for url: https://x/?Authorization={key}")
        exc.response = FakeResponse()
        summary = describe_error(exc)
        self.assertNotIn(key, summary)
        self.assertNotIn("Authorization", summary)
        self.assertEqual(summary, "Exception (HTTP 401)")


if __name__ == "__main__":
    unittest.main()

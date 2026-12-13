"""Validation rules for records written to public/data/weather.json.

Requirement IDs (see the HW14 security report):
  R01 required fields present
  R02 field types (ints are real ints, strings are non-empty, no HTML metacharacters)
  R03 probability of precipitation is "N%" with 0 <= N <= 100
  R04 minT <= maxT
  R05 error codes name the rule and field only, never the offending value
  R06 coordinates fall inside Taiwan's bounding box
"""

import re

REQUIRED_FIELDS = ("city", "lat", "lon", "weather", "minT", "maxT", "pop")
STRING_FIELDS = ("city", "weather", "ci")
POP_PATTERN = re.compile(r"^(\d{1,3})%$")
HTML_META = re.compile(r"[<>\"'`&]")
LAT_RANGE = (21.0, 27.0)
LON_RANGE = (118.0, 123.0)


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_location(item) -> list:
    """Return a list of error codes; an empty list means the record is valid."""
    if not isinstance(item, dict):
        return ["R02:record"]

    errors = [f"R01:{f}" for f in REQUIRED_FIELDS if f not in item]
    if errors:
        return errors

    for field in STRING_FIELDS:
        if field not in item:
            continue  # ci is optional
        value = item[field]
        if not isinstance(value, str) or not value.strip():
            errors.append(f"R02:{field}")
        elif HTML_META.search(value):
            errors.append(f"R02:{field}:html")

    for field in ("minT", "maxT"):
        if not _is_int(item[field]):
            errors.append(f"R02:{field}")

    for field in ("lat", "lon"):
        if not _is_number(item[field]):
            errors.append(f"R02:{field}")

    pop = item["pop"]
    match = POP_PATTERN.match(pop) if isinstance(pop, str) else None
    if match is None:
        errors.append("R02:pop")
    elif not 0 <= int(match.group(1)) <= 100:
        errors.append("R03:pop")

    if _is_int(item["minT"]) and _is_int(item["maxT"]) and item["minT"] > item["maxT"]:
        errors.append("R04:minT>maxT")

    if _is_number(item["lat"]) and not LAT_RANGE[0] <= item["lat"] <= LAT_RANGE[1]:
        errors.append("R06:lat")
    if _is_number(item["lon"]) and not LON_RANGE[0] <= item["lon"] <= LON_RANGE[1]:
        errors.append("R06:lon")

    return errors


def filter_valid_locations(items):
    """Split records into (valid, rejected) where rejected holds (index, errors)."""
    valid, rejected = [], []
    for idx, item in enumerate(items):
        errors = validate_location(item)
        if errors:
            rejected.append((idx, errors))
        else:
            valid.append(item)
    return valid, rejected

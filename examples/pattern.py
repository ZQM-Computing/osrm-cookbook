#!/usr/bin/env python3
"""Summarize an OSRM route fixture into distance, duration, and leg count.

Offline pattern from the ZQM Computing cookbook series. Uses bundled sample
data only: no credentials, network calls, or upstream tool binaries.
"""
from __future__ import annotations

import json
import math
import re
from typing import Any

SAMPLE: Any = {"routes":[{"distance":1234,"duration":300,"geometry":"abc"}],"waypoints":[{"name":"A"},{"name":"B"}]}


def pattern(data: Any) -> dict:
    """Return a flat, JSON-serializable record from the sample input."""
    route = data["routes"][0]
    legs = max(0, len(data.get("waypoints", [])) - 1)
    return {"distance_m": route["distance"], "duration_s": route["duration"], "legs": legs}


if __name__ == "__main__":
    print(json.dumps(pattern(SAMPLE), indent=2, sort_keys=True))

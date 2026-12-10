"""Active-fire building-risk forecasting (Phase 4 research).

Every input carries the time at which it became available; a forecast issued at time *t*
may only read inputs whose availability time is at or before *t*.
"""

from datetime import UTC, datetime
from pathlib import Path

FIRES = {
    # Discovery times from the WFIGS Interagency Perimeters service (attr_FireDiscoveryDateTime).
    "palisades": {"ignition": datetime(2025, 1, 7, 18, 30, tzinfo=UTC),
                  "unique_id": "2025-CALFD-000738", "role": "development", "area": "la2025"},
    "eaton": {"ignition": datetime(2025, 1, 8, 2, 18, 47, tzinfo=UTC),
              "unique_id": "2025-CALAC-009087", "role": "test", "area": "la2025"},
    # Protocol revision 5: the clean third-fire test (Butte and Tehama counties, July 2024).
    "park": {"ignition": datetime(2024, 7, 24, 21, 52, 43, tzinfo=UTC),
             "unique_id": "2024-CABTU-013761", "role": "test", "area": "park2024"},
}

# Study areas: each has its own raw-input folder and detection cache. The Los Angeles paths
# are the original ones, so revision 1-4 outputs keep their names.
AREAS = {
    "la2025": {"raw": Path("data/active_fire/raw"), "detections": "detections_all.pkl"},
    "park2024": {"raw": Path("data/active_fire/raw/park2024"),
                 "detections": "detections_all_park2024.pkl"},
}


def fires_in(area: str) -> list[str]:
    return [name for name, info in FIRES.items() if info["area"] == area]


def raw_dir(fire: str) -> Path:
    return AREAS[FIRES[fire]["area"]]["raw"]

# Residential DINS structure types (fine-grained STRUCTURETYPE values).
RESIDENTIAL_PREFIXES = ("Single Family Residence", "Multi Family Residence",
                        "Mixed Commercial/Residential", "Mobile Home")
DESTROYED = "Destroyed (>50%)"
EXCLUDED_DAMAGE = ("Inaccessible",)

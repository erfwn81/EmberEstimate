"""Active-fire building-risk forecasting (Phase 4 research).

Every input carries the time at which it became available; a forecast issued at time *t*
may only read inputs whose availability time is at or before *t*.
"""

from datetime import UTC, datetime

FIRES = {
    # Discovery times from the WFIGS Interagency Perimeters service (attr_FireDiscoveryDateTime).
    "palisades": {"ignition": datetime(2025, 1, 7, 18, 30, tzinfo=UTC),
                  "unique_id": "2025-CALFD-000738", "role": "development"},
    "eaton": {"ignition": datetime(2025, 1, 8, 2, 18, 47, tzinfo=UTC),
              "unique_id": "2025-CALAC-009087", "role": "test"},
}

# Residential DINS structure types (fine-grained STRUCTURETYPE values).
RESIDENTIAL_PREFIXES = ("Single Family Residence", "Multi Family Residence",
                        "Mixed Commercial/Residential", "Mobile Home")
DESTROYED = "Destroyed (>50%)"
EXCLUDED_DAMAGE = ("Inaccessible",)

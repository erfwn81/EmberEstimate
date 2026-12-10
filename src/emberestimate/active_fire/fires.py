"""Registry of the California fires used by the multi-fire study (protocol revisions 4 and 7).

Selection rule (fixed before any feature was built, see docs/DECISIONS.md D037):
* Southern California counties plus Kern; discovered on or after 2018-11-01, the first date
  with a usable GOES FDC CONUS archive over California (GOES-16 was drifting to 75.2 W in
  December 2017, so the Thomas, Creek and Lilac fires have no fire-detection record);
* listed in the CAL FIRE DINS statewide share (POSTFIRE_MASTER_DATA_SHARE) with at least 20
  destroyed structures of any type;
* after the residential filter, at least 20 destroyed and 20 not-destroyed records. Counted
  with a statistics query on the DINS share on 2026-12-10, before the heavy inputs were
  downloaded; the seven fires below that bar keep ``role="excluded"`` (Saddleridge 13
  destroyed, Lake 3 not destroyed, Bond 9, Border 32 7, Highland 13, Nixon 13, Franklin 7) and
  ``eligible_fire`` re-checks the rule when a buildings table is built.

Discovery time and origin come from the WFIGS Incident Locations service (field
FireDiscoveryDateTime and the incident point geometry), retrieved 2026-12-10.

Revision 7 adds one held-out test fire outside that region, Camp (Butte County,
2018-11-08), chosen before any of its inputs were downloaded (docs/DECISIONS.md D046).
Its role is "test", like Mountain, whose revision 4 test is complete; revision 7 uses
Mountain as development data (``v7.DEVELOPMENT``), while ``DEVELOPMENT`` below keeps the
revision 4 list so that revision 4 stays reproducible.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

DATA = Path("data/active_fire")
MULTI = DATA / "multi"


@dataclass(frozen=True)
class Fire:
    key: str
    name: str
    dins_incident: str  # DINS INCIDENTNUM
    wfigs_id: str
    discovered: datetime
    origin: tuple[float, float]  # lon, lat
    county: str
    role: str = "development"

    @property
    def year(self) -> int:
        return self.discovered.year

    @property
    def goes(self) -> int:
        """GOES satellite whose FDC CONUS product covers California at this date."""
        if self.discovered < datetime(2019, 2, 12, tzinfo=UTC):
            return 16  # GOES-17 reached 137.2 W in November 2018; operational 2019-02-12
        if self.discovered < datetime(2023, 1, 4, tzinfo=UTC):
            return 17
        return 18

    @property
    def viirs(self) -> bool:
        """The NOAA VIIRS enterprise active-fire archive on AWS starts in February 2024."""
        return self.discovered >= datetime(2024, 2, 1, tzinfo=UTC)

    @property
    def landfire(self) -> str:
        """Latest LANDFIRE FBFM40 release mapping fuels before the fire.

        LF2024 maps disturbances through 2023, LF2023 through 2022; LF2020 and LF2022 are not
        served by the LANDFIRE image services, so 2018-2022 fires use the LF2016 remap.
        """
        if self.year >= 2024:
            return "LF2024"
        if self.year == 2023:
            return "LF2023"
        return "LF2016"

    @property
    def shared_inputs(self) -> bool:
        """Palisades and Eaton reuse the Phase 3/4 inputs already on disk."""
        return self.key in ("palisades", "eaton")


def _t(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


REGISTRY: dict[str, Fire] = {f.key: f for f in [
    Fire("woolsey", "Woolsey", "CALAC 33891", "2018-CAVNC-091023", _t("2018-11-08T22:30:00"),
         (-118.70001, 34.24000), "Los Angeles / Ventura"),
    Fire("sandalwood", "Sandalwood", "CARRU 130233", "2019-CARRU-130233",
         _t("2019-10-10T21:00:04"), (-117.05922, 33.99246), "Riverside"),
    Fire("saddleridge", "Saddleridge", "CALFD 001582", "2019-CALFD-001582",
         _t("2019-10-11T04:03:00"), (-118.47890, 34.32639), "Los Angeles", role="excluded"),
    Fire("tick", "Tick", "CALAC 326166", "2019-CALAC-326166", _t("2019-10-24T20:42:44"),
         (-118.36816, 34.47291), "Los Angeles"),
    Fire("lake", "Lake", "CAANF 003273", "2020-CAANF-003273", _t("2020-08-12T22:40:00"),
         (-118.45201, 34.67861), "Los Angeles", role="excluded"),
    Fire("valley", "Valley", "CACNF 002833", "2020-CACNF-002833", _t("2020-09-05T21:16:00"),
         (-116.69451, 32.76138), "San Diego"),
    Fire("bobcat", "Bobcat", "CAANF 003687", "2020-CAANF-003687", _t("2020-09-06T19:21:00"),
         (-117.95911, 34.24812), "Los Angeles"),
    Fire("bond", "Bond", "CAORC 136890", "2020-CAORC-136890", _t("2020-12-03T06:15:00"),
         (-117.63657, 33.74470), "Orange", role="excluded"),
    Fire("coastal", "Coastal", "CAORC 060975", "2022-CAORC-060975", _t("2022-05-11T21:51:00"),
         (-117.73640, 33.52806), "Orange"),
    Fire("border32", "Border 32", "CAMVU 018864", "2022-CAMVU-018864",
         _t("2022-08-31T21:18:45"), (-116.70647, 32.61278), "San Diego", role="excluded"),
    Fire("fairview", "Fairview", "CARRU 129712", "2022-CARRU-129712",
         _t("2022-09-05T22:40:40"), (-116.89327, 33.71677), "Riverside"),
    Fire("highland", "Highland", "CARRU 160976", "2023-CARRU-160976",
         _t("2023-10-30T19:39:52"), (-116.82308, 33.43821), "Riverside", role="excluded"),
    Fire("borel", "Borel", "CASQF 001362", "2024-CASQF-001362", _t("2024-07-24T19:59:00"),
         (-118.68371, 35.51514), "Kern"),
    Fire("nixon", "Nixon", "CARRU 115141", "2024-CARRU-115141", _t("2024-07-29T19:30:48"),
         (-116.77980, 33.48496), "Riverside", role="excluded"),
    Fire("bridge", "Bridge", "CAANF 243334", "2024-CAANF-243334", _t("2024-09-08T21:12:00"),
         (-117.75801, 34.23050), "Los Angeles / San Bernardino"),
    Fire("airport", "Airport", "CAORC 127883", "2024-CAORC-127883", _t("2024-09-09T20:00:00"),
         (-117.56529, 33.66806), "Orange / Riverside"),
    # Revision 4 held-out test fire: built, never inspected, scored once (eaton-style lock).
    Fire("mountain", "Mountain", "CAVNC 094825", "2024-CAVNC-094825", _t("2024-11-06T17:00:00"),
         (-118.97112, 34.31528), "Ventura", role="test"),
    Fire("franklin", "Franklin", "CALAC 434928", "2024-CALAC-434928",
         _t("2024-12-10T06:50:53"), (-118.69643, 34.06343), "Los Angeles", role="excluded"),
    Fire("palisades", "Palisades", "CALFD 000738", "2025-CALFD-000738",
         _t("2025-01-07T18:30:00"), (-118.55112, 34.06778), "Los Angeles"),
    # Eaton was the revision 3 held-out fire; that test is complete (reports/active_fire/
    # eaton_test.json), so revision 4 treats it as development data.
    Fire("eaton", "Eaton", "CALAC 009087", "2025-CALAC-009087", _t("2025-01-08T02:18:47"),
         (-118.10545, 34.19163), "Los Angeles"),
    # Revision 7 held-out test fire (Northern California): built, never inspected, scored once.
    # Outside UTM zone 11, which the pipeline uses throughout (0.15% scale, ~3 degrees grid
    # convergence at Paradise; winds are rotated to true north before use).
    Fire("camp", "Camp", "CABTU 016737", "2018-CABTU-016737", _t("2018-11-08T14:29:00"),
         (-121.44001, 39.82001), "Butte", role="test"),
]}

DEVELOPMENT = [k for k, f in REGISTRY.items() if f.role == "development"]
EXCLUDED = [k for k, f in REGISTRY.items() if f.role == "excluded"]
TEST = [k for k, f in REGISTRY.items() if f.role == "test"]
MIN_CLASS = 20  # destroyed and not-destroyed residential records needed to keep a fire


def fire_dir(key: str) -> Path:
    return MULTI / key


def inputs(key: str) -> dict[str, Path]:
    """Raw input locations; Palisades and Eaton point at the shared Phase 3/4 files."""
    if REGISTRY[key].shared_inputs:
        raw = DATA / "raw"
        return {"dins": Path("data/phase3") / key / "dins_all.geojson",
                "footprints": raw / f"footprints_usa_{key}.json",
                "dem": raw / f"dem10m_{key}.tif", "fuel": raw / f"landfire_fbfm40_{key}.tif",
                "goes": raw / "goes18_fdcc", "viirs": raw / "viirs_efire", "hrrr": raw / "hrrr"}
    raw = fire_dir(key) / "raw"
    return {"dins": raw / "dins.geojson", "footprints": raw / "footprints_usa.json",
            "dem": raw / "dem10m.tif", "fuel": raw / "fbfm40.tif", "goes": raw / "goes",
            "viirs": raw / "viirs", "hrrr": raw / "hrrr"}

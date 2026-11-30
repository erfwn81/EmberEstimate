"""Helpers for the plain-language EmberEstimate Explorer app (app_explorer.py).

Everything here reads local, git-ignored data: DINS-labelled records, Maxar imagery
(CC BY-NC 4.0) and NAIP imagery. Nothing may be shared or deployed.
"""

import base64
import io
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

LOCAL_TIME = timezone(timedelta(hours=-8), "PST")  # Los Angeles in January (no DST)
OUT = Path("outputs/explorer")
FIRES = {
    "Palisades": {"key": "palisades", "dataset": "data/phase3/emberestimate-palisades-v0.3",
                  "blocks": "data/phase3/palisades/blocks",
                  "started": "Tuesday 7 January 2025, about 10:30 AM",
                  "where": "Pacific Palisades and the Santa Monica Mountains"},
    "Eaton": {"key": "eaton", "dataset": "data/phase3/emberestimate-eaton-v0.1",
              "blocks": "data/phase3/eaton/blocks",
              "started": "Tuesday 7 January 2025, about 6:18 PM",
              "where": "Altadena and the foothills above Pasadena"},
}
DESTROYED = "Destroyed (>50%)"
DAMAGED = ("Affected (1-9%)", "Minor (10-25%)", "Major (26-50%)")


# --------------------------------------------------------------------------- words
def plain_outcome(dins_label: str | None) -> str:
    """Inspector (DINS) label in everyday words."""
    if dins_label == DESTROYED:
        return "Destroyed"
    if dins_label in DAMAGED:
        return "Damaged"
    if dins_label == "No Damage":
        return "No damage"
    return "Not inspected"


def model_words(p_destroyed: float) -> tuple[str, float]:
    """The damage model's verdict and how sure it is (0.5 to 1)."""
    destroyed = p_destroyed >= 0.5
    return ("Destroyed" if destroyed else "Not destroyed",
            float(p_destroyed if destroyed else 1 - p_destroyed))


def sureness_words(confidence: float) -> str:
    if confidence >= 0.95:
        return "very sure"
    if confidence >= 0.8:
        return "fairly sure"
    if confidence >= 0.65:
        return "somewhat unsure"
    return "unsure"


def agreement(model_destroyed: bool, outcome: str) -> str:
    """'right', 'wrong' or 'partial' (the model only knows destroyed vs not)."""
    if outcome == "Not inspected":
        return "unknown"
    if outcome == "Damaged":
        return "partial" if not model_destroyed else "wrong"
    return "right" if model_destroyed == (outcome == "Destroyed") else "wrong"


def seen_words(fire: str, split: str) -> tuple[str, bool]:
    """Was this house part of the model's training? Returns (sentence, fair_test)."""
    if fire == "Eaton":
        return "Never seen by the model (the model learned only from Palisades).", True
    if split == "train":
        return "Used to train the model, so it is not a fair test of the model.", False
    if split == "val":
        return "Used to tune the model, so it is not a fully fair test.", False
    if split == "buffer":
        return ("Not used for training, but right next to training houses, so it is left out "
                "of the fair test."), False
    return "Never seen by the model during training (a fair test).", True


def local_time(value) -> str:
    """'Tue 7 Jan, 11:00 AM' in Los Angeles time."""
    if value is None:
        return "unknown"
    stamp = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    local = stamp.astimezone(LOCAL_TIME)
    return local.strftime("%a %-d %b, %-I:%M %p")


# --------------------------------------------------------------------------- imagery
class TileIndex:
    """Fast windowed reads across the Phase 3 block GeoTIFFs (EPSG:32611)."""

    def __init__(self, *directories: Path):
        import rasterio

        self.tiles = []
        for priority, directory in enumerate(directories):
            for path in sorted(Path(directory).glob("*.tif")):
                with rasterio.open(path) as source:
                    self.tiles.append((priority, path, tuple(source.bounds)))

    def bounds(self):
        boxes = np.array([b for _, _, b in self.tiles])
        return (boxes[:, 0].min(), boxes[:, 1].min(), boxes[:, 2].max(), boxes[:, 3].max())

    def window(self, bounds, resolution: float) -> np.ndarray:
        """RGB uint8 image of ``bounds`` at ``resolution`` m; earlier directories win,
        later ones only fill pixels that are still empty (black)."""
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.windows import from_bounds

        x0, y0, x1, y1 = bounds
        width = max(1, int(round((x1 - x0) / resolution)))
        height = max(1, int(round((y1 - y0) / resolution)))
        canvas = np.zeros((height, width, 3), np.uint8)
        for _, path, (tx0, ty0, tx1, ty1) in sorted(self.tiles, key=lambda t: t[0]):
            ix0, iy0, ix1, iy1 = max(x0, tx0), max(y0, ty0), min(x1, tx1), min(y1, ty1)
            if ix0 >= ix1 or iy0 >= iy1:
                continue
            c0 = int(round((ix0 - x0) / resolution))
            c1 = int(round((ix1 - x0) / resolution))
            r0 = int(round((y1 - iy1) / resolution))
            r1 = int(round((y1 - iy0) / resolution))
            if c1 <= c0 or r1 <= r0:
                continue
            with rasterio.open(path) as source:
                data = source.read(window=from_bounds(ix0, iy0, ix1, iy1, source.transform),
                                   out_shape=(3, r1 - r0, c1 - c0),
                                   resampling=Resampling.average)
            patch = np.moveaxis(data, 0, -1)
            target = canvas[r0:r1, c0:c1]
            empty = target.max(axis=2) == 0
            filled = patch.max(axis=2) > 0
            target[empty & filled] = patch[empty & filled]
        return canvas


def to_data_url(image: np.ndarray, kind: str = "JPEG", quality: int = 85) -> str:
    from PIL import Image

    buffer = io.BytesIO()
    picture = Image.fromarray(image)
    if kind == "JPEG":
        picture.convert("RGB").save(buffer, "JPEG", quality=quality)
        mime = "image/jpeg"
    else:
        picture.save(buffer, "PNG")
        mime = "image/png"
    return f"data:{mime};base64," + base64.b64encode(buffer.getvalue()).decode()


def outline(image: np.ndarray, rings_px, colour=(255, 230, 0), width: int = 2) -> np.ndarray:
    """Draw polygon outlines (lists of (col, row) pixels) on a copy of an RGB image."""
    from PIL import Image, ImageDraw

    picture = Image.fromarray(image.copy())
    draw = ImageDraw.Draw(picture)
    for ring in rings_px:
        if len(ring) >= 2:
            draw.line([tuple(map(float, p)) for p in ring] + [tuple(map(float, ring[0]))],
                      fill=colour, width=width)
    return np.asarray(picture)


def footprint_rings_px(footprint_wkt: str, bounds, resolution: float):
    """Footprint polygon(s) in pixel coordinates of a window."""
    from shapely import wkt

    geometry = wkt.loads(footprint_wkt)
    polygons = getattr(geometry, "geoms", [geometry])
    x0, _, _, y1 = bounds
    return [[((x - x0) / resolution, (y1 - y) / resolution) for x, y in polygon.exterior.coords]
            for polygon in polygons]


def mask_edges(mask: np.ndarray) -> np.ndarray:
    inner = np.zeros_like(mask)
    inner[1:-1, 1:-1] = (mask[1:-1, 1:-1] & mask[:-2, 1:-1] & mask[2:, 1:-1]
                         & mask[1:-1, :-2] & mask[1:-1, 2:])
    return mask & ~inner


def crop_images(crop_path: Path, show_outline: bool = True, size: int = 448):
    """Before/after 68 m crops (NAIP pre, Maxar post), upscaled, footprint outlined."""
    from PIL import Image

    with np.load(crop_path) as data:
        before = np.moveaxis(data["pre_raw"] if "pre_raw" in data else data["pre"], 0, -1)
        after = np.moveaxis(data["post"], 0, -1)
        mask = data["mask"][0].astype(bool)
    images = []
    for image in (before, after):
        image = image.copy()
        if show_outline:
            image[mask_edges(mask)] = (255, 230, 0)
        images.append(np.asarray(Image.fromarray(image).resize((size, size), Image.NEAREST
                                                               if show_outline else
                                                               Image.BICUBIC)))
    return images


def before_after_html(before_url: str, after_url: str, size: int = 448,
                      before_label: str = "BEFORE", after_label: str = "AFTER") -> str:
    """Self-contained draggable before/after comparison (no external scripts)."""
    return f"""
<div style="font-family:sans-serif;width:{size}px">
 <div id="ba" style="position:relative;width:{size}px;height:{size}px;border-radius:10px;
      overflow:hidden;box-shadow:0 2px 10px rgba(0,0,0,.35);cursor:ew-resize">
  <img src="{after_url}" style="position:absolute;left:0;top:0;width:{size}px;height:{size}px">
  <img id="bf" src="{before_url}" style="position:absolute;left:0;top:0;width:{size}px;
       height:{size}px;clip-path:inset(0 50% 0 0)">
  <div id="ln" style="position:absolute;top:0;left:50%;width:3px;height:100%;
       background:#fff;box-shadow:0 0 6px #000"></div>
  <span style="position:absolute;left:8px;top:8px;background:rgba(0,0,0,.6);color:#fff;
        padding:2px 8px;border-radius:6px;font-size:13px">{before_label}</span>
  <span style="position:absolute;right:8px;top:8px;background:rgba(0,0,0,.6);color:#fff;
        padding:2px 8px;border-radius:6px;font-size:13px">{after_label}</span>
 </div>
 <input id="sl" type="range" min="0" max="100" value="50" style="width:{size}px;margin-top:8px">
 <div style="font-size:12px;color:#888">Drag the slider (or the photo) to compare.</div>
</div>
<script>
 const sl=document.getElementById('sl'), bf=document.getElementById('bf'),
       ln=document.getElementById('ln'), box=document.getElementById('ba');
 function set(v){{bf.style.clipPath='inset(0 '+(100-v)+'% 0 0)';ln.style.left=v+'%';sl.value=v;}}
 sl.addEventListener('input',e=>set(e.target.value));
 let drag=false;
 box.addEventListener('mousedown',()=>drag=true);
 window.addEventListener('mouseup',()=>drag=false);
 box.addEventListener('mousemove',e=>{{if(!drag)return;const r=box.getBoundingClientRect();
   set(Math.max(0,Math.min(100,100*(e.clientX-r.left)/r.width)));}});
</script>"""


# --------------------------------------------------------------------------- fire overlay
def fire_overlay(base: np.ndarray, bounds, resolution: float, detections) -> np.ndarray:
    """Composite the known fire area (GOES footprints, VIIRS pixels) onto a basemap."""
    from PIL import Image, ImageDraw

    x0, _, _, y1 = bounds
    layer = Image.new("RGBA", (base.shape[1], base.shape[0]), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    def px(x, y):
        return ((x - x0) / resolution, (y1 - y) / resolution)

    goes = detections[detections["source"] == "goes18"]
    for footprint in {tuple(map(tuple, f)) for f in goes["footprint"]}:
        draw.polygon([px(x, y) for x, y in footprint], fill=(255, 120, 0, 70),
                     outline=(255, 150, 0, 200))
    viirs = detections[detections["source"] != "goes18"]
    for x, y, radius in zip(viirs["x"], viirs["y"], viirs["radius_m"], strict=True):
        cx, cy = px(x, y)
        r = max(radius / resolution, 2)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 40, 0, 70),
                     outline=(255, 60, 0, 160))
    picture = Image.fromarray(base).convert("RGBA")
    return np.asarray(Image.alpha_composite(picture, layer).convert("RGB"))


def dim(image: np.ndarray, factor: float = 0.75) -> np.ndarray:
    return (image.astype(np.float32) * factor).clip(0, 255).astype(np.uint8)


# --------------------------------------------------------------------------- scores
def report_card(houses) -> dict:
    """Plain-language accuracy of the damage model on fairly tested, good-quality houses."""
    fair = houses[houses["fair_test"] & houses["tier"].isin(["tier_A", "tier_B"])
                  & houses["outcome"].isin(["Destroyed", "Damaged", "No damage"])]
    destroyed = fair["outcome"] == "Destroyed"
    said = fair["model_destroyed"]
    return {
        "houses": int(len(fair)),
        "accuracy": float((said == destroyed).mean()) if len(fair) else float("nan"),
        "destroyed": int(destroyed.sum()),
        "destroyed_caught": float(said[destroyed].mean()) if destroyed.any() else float("nan"),
        "said_destroyed": int(said.sum()),
        "said_destroyed_correct": float(destroyed[said].mean()) if said.any() else float("nan"),
        "damaged": int((fair["outcome"] == "Damaged").sum()),
        "damaged_called_destroyed": float(said[fair["outcome"] == "Damaged"].mean())
        if (fair["outcome"] == "Damaged").any() else float("nan"),
    }


def prettify(image: np.ndarray, stretch: bool = True, gap=(38, 40, 46)) -> np.ndarray:
    """Gentle contrast stretch of valid pixels; areas without imagery become neutral grey."""
    out = image.astype(np.float32)
    valid = image.max(axis=2) > 0
    if stretch and valid.any():
        low, high = np.percentile(out[valid], [1, 99.5])
        out = (out - low) / max(high - low, 1) * 255
    out = out.clip(0, 255).astype(np.uint8)
    out[~valid] = gap
    return out


SENSORS = {"wv03": "Maxar WorldView-3 satellite", "ge01": "Maxar GeoEye-1 satellite",
           "wv02": "Maxar WorldView-2 satellite", "naip": "USDA NAIP aerial photo"}


def photo_source(source: str | None, date: str | None) -> str:
    """'Maxar WorldView-3 satellite, 15 Jan 2025' from e.g. 'maxar_wv03_20250115_...'."""
    text = (source or "").lower()
    sensor = next((name for key, name in SENSORS.items() if key in text), "unknown camera")
    when = date
    if when:
        try:
            when = datetime.fromisoformat(str(when)[:10]).strftime("%-d %b %Y")
        except ValueError:
            pass
    return f"{sensor}, {when}" if when else sensor


FLAG_WORDS = {
    "low_confidence": "The model was unsure about this one.",
    "missing_or_fallback_footprint": "The building outline came from a backup map, so it may "
                                     "be slightly off.",
    "accessory_or_small_structure": "Small or accessory building (shed, garage): the model "
                                    "was not tested on these.",
    "large_shift": "The before and after photos needed a large alignment correction.",
    "coarse_unmeasurable_georeference_fallback": "Photo alignment could not be measured well "
                                                 "here.",
}


def flag_sentences(flags: str, tier: str) -> list[str]:
    sentences = [FLAG_WORDS.get(f.strip(), f.strip()) for f in (flags or "").split(",")
                 if f.strip()]
    if tier == "review":
        sentences.append("These photos did not pass the automatic quality check, so this house "
                         "was not used to score the model.")
    return sentences


BUILDINGS = {
    "residential_single_family": "Single-family home",
    "residential_multi_family": "Apartment / multi-family building",
    "residential_mobile": "Mobile home",
    "commercial": "Commercial building",
    "mixed_commercial_residential": "Shops with homes above",
    "public_institutional": "School, church or public building",
    "infrastructure": "Infrastructure",
    "accessory": "Shed, garage or other small building",
    "other": "Other building",
}


def building_words(structure_type: str | None) -> str:
    text = (structure_type or "").strip()
    return BUILDINGS.get(text, text.replace("_", " ").capitalize() or "Building")

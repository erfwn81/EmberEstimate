import maplibregl, {
  type ExpressionSpecification,
  type GeoJSONSource,
  type MapMouseEvent,
  type StyleSpecification,
} from "maplibre-gl";
import { type ReactNode, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";

import { COLORS } from "../colors";
import type { Replay } from "../types";

// Free, keyless vector basemap (OpenFreeMap "Positron"). If it cannot be reached (offline), the
// map falls back to a plain background and the fire and homes still draw.
const STYLE_URL = "https://tiles.openfreemap.org/styles/positron";
const BLANK_STYLE: StyleSpecification = {
  version: 8,
  sources: {},
  layers: [{ id: "background", type: "background", paint: { "background-color": "#f5f5f4" } }],
};
let baseStyle: Promise<StyleSpecification | string> | null = null;
function loadBaseStyle() {
  baseStyle ??= fetch(STYLE_URL, { signal: AbortSignal.timeout(8000) })
    .then((response) => (response.ok ? STYLE_URL : BLANK_STYLE))
    .catch(() => BLANK_STYLE);
  return baseStyle;
}

const STATE: ExpressionSpecification = ["coalesce", ["feature-state", "s"], 0];
/** Value per home status (see lib/hour STATUS): low 0, warned 1, reached 2, watch 3, lost 4, saved 5. */
const byStatus = (values: { low: number | string; warned: number | string; reached: number | string;
                            watch: number | string; lost: number | string; saved: number | string }): ExpressionSpecification =>
  ["match", STATE, 1, values.warned, 2, values.reached, 3, values.watch, 4, values.lost, 5, values.saved,
   values.low] as ExpressionSpecification;
const zoomed = (z10: ExpressionSpecification, z14: ExpressionSpecification, z17: ExpressionSpecification) =>
  ["interpolate", ["linear"], ["zoom"], 10, z10, 14, z14, 17, z17] as ExpressionSpecification;
const sized = (base: number) =>
  byStatus({ low: base, watch: base * 1.15, warned: base * 1.5, reached: base * 0.8, lost: base * 0.9, saved: base * 0.9 });

export type ColorMode = "live" | "final";
export type Basemap = "map" | "satellite";

/** Paint for the homes layer. "live": risk ahead of the fire, outcomes revealed once the fire
 *  reaches a home. "final": every home coloured by the damage found afterwards. */
function homePaint(mode: ColorMode, satellite: boolean): Record<string, unknown> {
  const stroke = "#ffffff";
  if (mode === "live") {
    return {
      "circle-color": byStatus({ low: COLORS.ahead, watch: COLORS.watch, warned: COLORS.warned,
                                 reached: COLORS.reached, lost: COLORS.destroyed, saved: COLORS.survived }),
      "circle-opacity": byStatus({ low: satellite ? 0.8 : 0.55, watch: 0.9, warned: 0.97,
                                   reached: 0.45, lost: 0.8, saved: 0.8 }),
      "circle-radius": zoomed(sized(1.7), sized(3.3), sized(6.2)),
      "circle-stroke-width": byStatus({ low: satellite ? 0.4 : 0, watch: 0.4, warned: 0.9,
                                        reached: 0, lost: satellite ? 0.6 : 0, saved: satellite ? 0.6 : 0 }),
      "circle-stroke-color": stroke,
    };
  }
  const inspected = ["==", ["get", "i"], 1];
  // On aerial photos every home gets a thin white outline so dark dots stay visible.
  const thin = satellite ? 0.7 : 0;
  const ring = byStatus({ low: thin, watch: thin, warned: 1.7, reached: thin, lost: thin, saved: thin });
  return {
    "circle-color": ["case", ["!", inspected], COLORS.uninspected,
                     ["==", ["get", "d"], 1], COLORS.destroyed, COLORS.survived],
    "circle-opacity": ["case", inspected, 0.85, 0.7],
    "circle-radius": zoomed(byStatus({ low: 1.8, watch: 1.8, warned: 2.6, reached: 1.8, lost: 1.8, saved: 1.8 }),
                            byStatus({ low: 3.4, watch: 3.4, warned: 4.6, reached: 3.4, lost: 3.4, saved: 3.4 }),
                            byStatus({ low: 6, watch: 6, warned: 8, reached: 6, lost: 6, saved: 6 })),
    "circle-stroke-width": ring,
    "circle-stroke-color": byStatus({ low: stroke, watch: stroke, warned: COLORS.warned, reached: stroke,
                                      lost: stroke, saved: stroke }),
  };
}

// Public-domain USGS orthoimagery, keyless (The National Map).
const SATELLITE_TILES = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}";

export interface Focus {
  lon: number;
  lat: number;
  zoom: number;
  /** Changes on every request so repeated clicks on the same zone still fly there. */
  nonce: number;
}

interface Props {
  replay: Replay;
  hour: number;
  status: Uint8Array;
  mode: ColorMode;
  basemap: Basemap;
  focus: Focus | null;
  active: boolean;
  selected: number | null;
  onSelect: (index: number | null) => void;
  popup: ReactNode;
}

/** Fit the map to the fire's homes; false (nothing done) while the map has no size. */
function fitToFire(map: maplibregl.Map, bounds: [number, number, number, number]): boolean {
  const canvas = map.getContainer();
  if (canvas.clientWidth === 0 || canvas.clientHeight === 0) return false;
  map.fitBounds(bounds, { padding: fitPadding(canvas.clientWidth, canvas.clientHeight), duration: 0 });
  return true;
}

function fitPadding(width: number, height: number) {
  // Leave room for the floating stats card (left) and the timeline (bottom).
  return width >= 960
    ? { top: 48, right: 64, bottom: 150, left: 380 }
    : { top: Math.min(140, height * 0.2), right: 24, bottom: 170, left: 24 };
}

export function MapView({ replay, hour, status, mode, basemap, focus, active, selected, onSelect, popup }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const popupRef = useRef<maplibregl.Popup | null>(null);
  const applied = useRef<Uint8Array | null>(null);
  // A map built inside a hidden tab has no size, so fitting the fire there zooms out to the
  // whole region. Remember that the fit is still owed and do it once the tab is shown.
  const fitPending = useRef(false);
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;
  const [ready, setReady] = useState(false);
  const popupNode = useMemo(() => document.createElement("div"), []);

  useEffect(() => {
    let cancelled = false;
    let map: maplibregl.Map | null = null;
    loadBaseStyle().then((style) => {
      const element = container.current;
      if (cancelled || !element) return;
      const created = new maplibregl.Map({
        container: element,
        style,
        bounds: replay.bounds,
        fitBoundsOptions: { padding: fitPadding(element.clientWidth, element.clientHeight) },
        dragRotate: false,
        pitchWithRotate: false,
        attributionControl: { compact: true },
        maxZoom: 18,
      });
      map = created;
      created.touchZoomRotate.disableRotation();
      if (element.clientWidth >= 640) {
        created.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
      }

      created.on("load", () => {
        // Fire layers sit under the place and road names; homes go on top of everything.
        const firstLabel = created.getStyle().layers.find((layer) => layer.type === "symbol")?.id;
        created.addSource("satellite", {
          type: "raster", tiles: [SATELLITE_TILES], tileSize: 256, maxzoom: 16,
          attribution: "Imagery: USGS The National Map",
        });
        created.addLayer({ id: "satellite", type: "raster", source: "satellite",
                           layout: { visibility: "none" }, paint: { "raster-opacity": 0.92 } }, firstLabel);
        created.addSource("goes", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
        created.addSource("viirs", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
        created.addSource("homes", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
        created.addLayer({ id: "goes-fill", type: "fill", source: "goes",
                           paint: { "fill-color": COLORS.goesFill, "fill-opacity": 0.18 } }, firstLabel);
        created.addLayer({ id: "goes-line", type: "line", source: "goes",
                           paint: { "line-color": COLORS.goesLine, "line-width": 0.6, "line-opacity": 0.45 } },
                         firstLabel);
        created.addLayer({ id: "viirs", type: "circle", source: "viirs",
                           paint: { "circle-color": COLORS.viirs, "circle-stroke-color": "#ffffff" } }, firstLabel);
        created.addLayer({ id: "homes", type: "circle", source: "homes" });
        setReady(true);
      });

      created.on("click", (event: MapMouseEvent) => {
        const box: [[number, number], [number, number]] = [
          [event.point.x - 6, event.point.y - 6], [event.point.x + 6, event.point.y + 6]];
        const hit = created.queryRenderedFeatures(box, { layers: ["homes"] })[0];
        onSelectRef.current(hit ? Number(hit.id) : null);
      });
      created.on("mouseenter", "homes", () => (created.getCanvas().style.cursor = "pointer"));
      created.on("mouseleave", "homes", () => (created.getCanvas().style.cursor = ""));
      mapRef.current = created;
    });

    return () => {
      cancelled = true;
      popupRef.current?.remove();
      popupRef.current = null;
      map?.remove();
      mapRef.current = null;
      applied.current = null;
      setReady(false);
    };
    // The map is created once; data changes are pushed by the effects below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // New fire or population: replace the sources and frame the area.
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    const { lon, lat, destroyed, inspected } = replay.buildings;
    (map.getSource("homes") as GeoJSONSource).setData({
      type: "FeatureCollection",
      features: lon.map((x, j) => ({
        type: "Feature", id: j,
        geometry: { type: "Point", coordinates: [x, lat[j]] },
        properties: { d: destroyed[j], i: inspected[j] },
      })),
    });
    (map.getSource("goes") as GeoJSONSource).setData({
      type: "FeatureCollection",
      features: replay.detections.goes.map((g) => ({
        type: "Feature", geometry: { type: "Polygon", coordinates: [g.ring] }, properties: { t: g.t },
      })),
    });
    const v = replay.detections.viirs;
    (map.getSource("viirs") as GeoJSONSource).setData({
      type: "FeatureCollection",
      features: v.t.map((t, k) => ({
        type: "Feature", geometry: { type: "Point", coordinates: [v.lon[k], v.lat[k]] }, properties: { t },
      })),
    });
    map.removeFeatureState({ source: "homes" });
    applied.current = null;
    fitPending.current = !fitToFire(map, replay.bounds);
  }, [ready, replay]);

  // Per-hour home status: only touch the homes whose status changed.
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    const previous = applied.current;
    for (let j = 0; j < status.length; j++) {
      if (!previous || previous[j] !== status[j]) map.setFeatureState({ source: "homes", id: j }, { s: status[j] });
    }
    applied.current = status;
  }, [ready, status]);

  // Satellite detections known by this hour; the newest hour is drawn stronger.
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    const known: ExpressionSpecification = ["<=", ["get", "t"], hour];
    map.setFilter("goes-fill", known);
    map.setFilter("goes-line", known);
    map.setFilter("viirs", known);
    map.setPaintProperty("goes-fill", "fill-opacity", ["case", [">=", ["get", "t"], hour - 1], 0.42, 0.16]);
    const recent: ExpressionSpecification = [">=", ["get", "t"], hour - 3];
    map.setPaintProperty("viirs", "circle-opacity", ["case", recent, 0.85, 0.18]);
    map.setPaintProperty("viirs", "circle-radius", ["case", recent, 2.4, 1.5]);
    map.setPaintProperty("viirs", "circle-stroke-width", ["case", recent, 0.5, 0]);
  }, [ready, hour]);

  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    const satellite = basemap === "satellite";
    map.setLayoutProperty("satellite", "visibility", satellite ? "visible" : "none");
    for (const [property, value] of Object.entries(homePaint(mode, satellite))) {
      map.setPaintProperty("homes", property, value);
    }
  }, [ready, mode, basemap]);

  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map || !focus) return;
    map.flyTo({ center: [focus.lon, focus.lat], zoom: focus.zoom, duration: 900, essential: true });
  }, [ready, focus]);

  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    if (selected == null) {
      popupRef.current?.remove();
      return;
    }
    const at: [number, number] = [replay.buildings.lon[selected], replay.buildings.lat[selected]];
    if (!popupRef.current) {
      popupRef.current = new maplibregl.Popup({ closeOnClick: false, maxWidth: "260px", offset: 10 });
      popupRef.current.on("close", () => onSelectRef.current(null));
    }
    popupRef.current.setLngLat(at).setDOMContent(popupNode);
    if (!popupRef.current.isOpen()) popupRef.current.addTo(map);
  }, [ready, selected, replay, popupNode]);

  useEffect(() => {
    const map = mapRef.current;
    if (!active || !map) return;
    map.resize();
    if (fitPending.current) fitPending.current = !fitToFire(map, replay.bounds);
  }, [active, ready, replay]);

  return (
    <>
      <div ref={container} className="absolute inset-0" aria-label="Map of homes and the fire" role="region" />
      {createPortal(popup, popupNode)}
    </>
  );
}

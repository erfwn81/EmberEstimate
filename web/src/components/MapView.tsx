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

const BASE_STYLE: StyleSpecification = {
  version: 8,
  sources: {
    basemap: {
      type: "raster",
      tiles: ["a", "b", "c", "d"].map((s) => `https://${s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}@2x.png`),
      tileSize: 256,
      maxzoom: 19,
      attribution:
        '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors © <a href="https://carto.com/attributions">CARTO</a>',
    },
  },
  layers: [
    { id: "background", type: "background", paint: { "background-color": "#f5f5f4" } },
    { id: "basemap", type: "raster", source: "basemap", paint: { "raster-saturation": -0.35 } },
  ],
};

const STATE: ExpressionSpecification = ["coalesce", ["feature-state", "s"], 0];
const byState = (warned: number | string, reached: number | string,
                 ahead: number | string): ExpressionSpecification =>
  ["match", STATE, 1, warned, 2, reached, ahead] as ExpressionSpecification;
const radius = (scale: [number, number, number]): ExpressionSpecification => [
  "interpolate", ["linear"], ["zoom"],
  10, byState(scale[0] * 1.5, scale[0] * 0.7, scale[0]),
  14, byState(scale[1] * 1.5, scale[1] * 0.7, scale[1]),
  17, byState(scale[2] * 1.4, scale[2] * 0.7, scale[2]),
];

/** Paint for the homes layer: "now" (warning list) or hindsight (what happened). */
function homePaint(hindsight: boolean): Record<string, unknown> {
  if (!hindsight) {
    return {
      "circle-color": byState(COLORS.warned, COLORS.reached, COLORS.ahead),
      "circle-opacity": byState(0.95, 0.3, 0.55),
      "circle-radius": radius([1.6, 3.2, 6]),
      "circle-stroke-width": byState(0.8, 0, 0),
      "circle-stroke-color": "#ffffff",
    };
  }
  const inspected = ["==", ["get", "i"], 1];
  return {
    "circle-color": ["case", ["!", inspected], COLORS.uninspected,
                     ["==", ["get", "d"], 1], COLORS.destroyed, COLORS.survived],
    "circle-opacity": ["case", inspected, 0.85, 0.7],
    "circle-radius": ["interpolate", ["linear"], ["zoom"],
                      10, byState(2.6, 1.8, 1.8), 14, byState(4.6, 3.4, 3.4), 17, byState(8, 6, 6)],
    "circle-stroke-width": byState(1.6, 0, 0),
    "circle-stroke-color": COLORS.warned,
  };
}

interface Props {
  replay: Replay;
  hour: number;
  status: Uint8Array;
  hindsight: boolean;
  active: boolean;
  selected: number | null;
  onSelect: (index: number | null) => void;
  popup: ReactNode;
}

function fitPadding(width: number, height: number) {
  // Leave room for the floating stats card (left) and the timeline (bottom).
  return width >= 900
    ? { top: 48, right: 64, bottom: 150, left: 380 }
    : { top: Math.min(140, height * 0.2), right: 24, bottom: 170, left: 24 };
}

export function MapView({ replay, hour, status, hindsight, active, selected, onSelect, popup }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const popupRef = useRef<maplibregl.Popup | null>(null);
  const applied = useRef<Uint8Array | null>(null);
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;
  const [ready, setReady] = useState(false);
  const popupNode = useMemo(() => document.createElement("div"), []);

  useEffect(() => {
    const map = new maplibregl.Map({
      container: container.current!,
      style: BASE_STYLE,
      bounds: replay.bounds,
      fitBoundsOptions: { padding: fitPadding(container.current!.clientWidth, container.current!.clientHeight) },
      dragRotate: false,
      pitchWithRotate: false,
      attributionControl: { compact: true },
      maxZoom: 18,
    });
    map.touchZoomRotate.disableRotation();
    if (container.current!.clientWidth >= 640) {
      map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    }

    map.on("load", () => {
      map.addSource("goes", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      map.addSource("viirs", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      map.addSource("homes", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      map.addLayer({ id: "goes-fill", type: "fill", source: "goes",
                     paint: { "fill-color": COLORS.goesFill, "fill-opacity": 0.18 } });
      map.addLayer({ id: "goes-line", type: "line", source: "goes",
                     paint: { "line-color": COLORS.goesLine, "line-width": 0.6, "line-opacity": 0.45 } });
      map.addLayer({ id: "viirs", type: "circle", source: "viirs",
                     paint: { "circle-color": COLORS.viirs, "circle-radius": 2.4, "circle-opacity": 0.8,
                              "circle-stroke-color": "#ffffff", "circle-stroke-width": 0.5 } });
      map.addLayer({ id: "homes", type: "circle", source: "homes" });
      setReady(true);
    });

    map.on("click", (event: MapMouseEvent) => {
      const box: [[number, number], [number, number]] = [
        [event.point.x - 6, event.point.y - 6], [event.point.x + 6, event.point.y + 6]];
      const hit = map.queryRenderedFeatures(box, { layers: ["homes"] })[0];
      onSelectRef.current(hit ? Number(hit.id) : null);
    });
    map.on("mouseenter", "homes", () => (map.getCanvas().style.cursor = "pointer"));
    map.on("mouseleave", "homes", () => (map.getCanvas().style.cursor = ""));

    mapRef.current = map;
    return () => {
      popupRef.current?.remove();
      map.remove();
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
    const canvas = map.getContainer();
    map.fitBounds(replay.bounds, { padding: fitPadding(canvas.clientWidth, canvas.clientHeight), duration: 0 });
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
  }, [ready, hour]);

  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    for (const [property, value] of Object.entries(homePaint(hindsight))) {
      map.setPaintProperty("homes", property, value);
    }
  }, [ready, hindsight]);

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
    if (active) mapRef.current?.resize();
  }, [active]);

  return (
    <>
      <div ref={container} className="absolute inset-0" aria-label="Map of homes and the fire" role="region" />
      {createPortal(popup, popupNode)}
    </>
  );
}

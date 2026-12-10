import maplibregl, { type ExpressionSpecification, type GeoJSONSource, type MapMouseEvent } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";

import { COLORS, COMPARE } from "../colors";
import type { Replay } from "../types";
import { loadBaseStyle } from "./MapView";

export type CompareMode = "truth" | "prediction" | "agreement";

// Per-home state lives in a feature property, not feature-state, because the draw order
// (circle-sort-key, a layout property) cannot read feature-state.
const STATE: ExpressionSpecification = ["coalesce", ["get", "s"], 0];

/** Draw order per mode: the outcomes that matter most are drawn on top. */
function sortKey(mode: CompareMode): ExpressionSpecification {
  if (mode === "truth") return ["match", ["get", "dm"], 4, 3, [1, 2, 3], 2, 0, 1, 0] as ExpressionSpecification;
  if (mode === "prediction") return ["match", STATE, 1, 2, 0, 1, 0] as ExpressionSpecification;
  return ["match", STATE, 3, 4, 5, 3, 4, 2, 6, 1, 0] as ExpressionSpecification;
}

function homePaint(mode: CompareMode): Record<string, unknown> {
  const zoomed = (small: number, mid: number, big: number, reachedScale = 1): ExpressionSpecification => [
    "interpolate", ["linear"], ["zoom"],
    10, ["match", STATE, 2, small * reachedScale, small],
    14, ["match", STATE, 2, mid * reachedScale, mid],
    17, ["match", STATE, 2, big * reachedScale, big],
  ] as ExpressionSpecification;
  if (mode === "truth") {
    const damage: ExpressionSpecification = ["get", "dm"];
    return {
      "circle-color": ["match", damage, 4, COMPARE.destroyed, [1, 2, 3], COMPARE.damaged, 0, COMPARE.survived,
                       COMPARE.uninspected] as ExpressionSpecification,
      "circle-opacity": ["match", damage, 9, 0.6, 0.9] as ExpressionSpecification,
      "circle-radius": ["interpolate", ["linear"], ["zoom"], 10, 2.2, 14, 4, 17, 7.5],
      "circle-stroke-width": 0,
    };
  }
  if (mode === "prediction") {
    return {
      "circle-color": ["match", STATE, 1, COMPARE.destroyed, 2, COMPARE.reached, COMPARE.survived] as ExpressionSpecification,
      "circle-opacity": ["match", STATE, 2, 0.35, 0.9] as ExpressionSpecification,
      "circle-radius": zoomed(2.2, 4, 7.5, 0.7),
      "circle-stroke-width": 0,
    };
  }
  return {
    "circle-color": ["match", STATE, 3, COMPARE.hit, 4, COMPARE.falseAlarm, 5, COMPARE.missed, 6, COMPARE.calm,
                     COMPARE.reached] as ExpressionSpecification,
    "circle-opacity": ["match", STATE, 2, 0.3, 6, 0.75, 0.95] as ExpressionSpecification,
    "circle-radius": zoomed(2.4, 4.4, 8, 0.65),
    "circle-stroke-width": ["match", STATE, [4, 5], 0.6, 0] as ExpressionSpecification,
    "circle-stroke-color": "#ffffff",
  };
}

interface Props {
  replay: Replay;
  damage: number[];
  mode: CompareMode;
  /** Per-home state for the prediction / agreement modes. */
  status: Uint8Array | null;
  hour: number;
  selected: number | null;
  popupHtml: string | null;
  onSelect: (index: number | null) => void;
  onMap: (map: maplibregl.Map | null) => void;
  label: string;
}

export function CompareMap({ replay, damage, mode, status, hour, selected, popupHtml, onSelect, onMap, label }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const popupRef = useRef<maplibregl.Popup | null>(null);
  const applied = useRef<Uint8Array | null>(null);
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;
  const onMapRef = useRef(onMap);
  onMapRef.current = onMap;
  const [ready, setReady] = useState(false);
  const homes = useRef<GeoJSON.FeatureCollection<GeoJSON.Point> | null>(null);
  const [version, setVersion] = useState(0);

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
        fitBoundsOptions: { padding: 24 },
        dragRotate: false,
        pitchWithRotate: false,
        attributionControl: { compact: true },
        maxZoom: 18,
      });
      map = created;
      created.touchZoomRotate.disableRotation();
      created.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
      // "style.load" fires once the style is parsed; "load" also waits for every basemap
      // tile source, and an unreachable one (e.g. the shaded-relief layer) would block it.
      let added = false;
      created.on("style.load", () => {
        if (added) return;
        added = true;
        const firstLabel = created.getStyle().layers.find((layer) => layer.type === "symbol")?.id;
        created.addSource("goes", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
        created.addSource("homes", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
        created.addLayer({ id: "goes-fill", type: "fill", source: "goes",
                           paint: { "fill-color": COLORS.goesFill, "fill-opacity": 0.16 } }, firstLabel);
        created.addLayer({ id: "goes-line", type: "line", source: "goes",
                           paint: { "line-color": COLORS.goesLine, "line-width": 0.5, "line-opacity": 0.4 } }, firstLabel);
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
      onMapRef.current(created);
    });
    return () => {
      cancelled = true;
      popupRef.current?.remove();
      popupRef.current = null;
      onMapRef.current(null);
      map?.remove();
      mapRef.current = null;
      applied.current = null;
      homes.current = null;
      setReady(false);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Homes and fire pixels for a new fire or population.
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    const { lon, lat } = replay.buildings;
    homes.current = {
      type: "FeatureCollection",
      features: lon.map((x, j) => ({
        type: "Feature", id: j, geometry: { type: "Point", coordinates: [x, lat[j]] }, properties: { dm: damage[j], s: 0 },
      })),
    };
    applied.current = null;
    setVersion((v) => v + 1);
    (map.getSource("goes") as GeoJSONSource).setData({
      type: "FeatureCollection",
      features: replay.detections.goes.map((g) => ({
        type: "Feature", geometry: { type: "Polygon", coordinates: [g.ring] }, properties: { t: g.t },
      })),
    });
    map.fitBounds(replay.bounds, { padding: 24, duration: 0 });
  }, [ready, replay, damage]);

  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    for (const [property, value] of Object.entries(homePaint(mode))) map.setPaintProperty("homes", property, value);
    map.setLayoutProperty("homes", "circle-sort-key", sortKey(mode));
    const showFire = mode !== "truth";
    map.setLayoutProperty("goes-fill", "visibility", showFire ? "visible" : "none");
    map.setLayoutProperty("goes-line", "visibility", showFire ? "visible" : "none");
  }, [ready, mode]);

  // Push the per-home state into the source whenever it changes (or the homes were rebuilt).
  useEffect(() => {
    const map = mapRef.current;
    const collection = homes.current;
    if (!ready || !map || !collection) return;
    if (status && status.length === collection.features.length && applied.current !== status) {
      const previous = applied.current;
      for (let j = 0; j < status.length; j++) {
        if (!previous || previous[j] !== status[j]) (collection.features[j].properties as { s: number }).s = status[j];
      }
      applied.current = status;
    }
    (map.getSource("homes") as GeoJSONSource).setData(collection);
  }, [ready, status, version]);

  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    const known: ExpressionSpecification = ["<=", ["get", "t"], hour];
    map.setFilter("goes-fill", known);
    map.setFilter("goes-line", known);
  }, [ready, hour]);

  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    if (selected == null || !popupHtml) {
      popupRef.current?.remove();
      return;
    }
    if (!popupRef.current) {
      popupRef.current = new maplibregl.Popup({ closeOnClick: false, maxWidth: "240px", offset: 10 });
      popupRef.current.on("close", () => onSelectRef.current(null));
    }
    popupRef.current.setLngLat([replay.buildings.lon[selected], replay.buildings.lat[selected]]).setHTML(popupHtml);
    if (!popupRef.current.isOpen()) popupRef.current.addTo(map);
  }, [ready, selected, popupHtml, replay]);

  return <div ref={container} className="absolute inset-0" aria-label={label} role="region" />;
}

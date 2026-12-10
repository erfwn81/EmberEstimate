import maplibregl, { type StyleSpecification } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";

import { SPLIT_COLORS } from "../colors";
import type { BlockCell } from "../types";

const STYLE_URL = "https://tiles.openfreemap.org/styles/positron";
const BLANK: StyleSpecification = {
  version: 8,
  sources: {},
  layers: [{ id: "background", type: "background", paint: { "background-color": "#f5f5f4" } }],
};

interface Props {
  blocks: BlockCell[];
  /** Cross-validation round (1-5): the block group held out and predicted in that round. */
  round: number;
}

/** 937.5 m blocks of the Palisades fire, coloured by their role in one cross-validation round. */
export function FoldMap({ blocks, round }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let map: maplibregl.Map | null = null;
    fetch(STYLE_URL, { signal: AbortSignal.timeout(8000) })
      .then((r) => (r.ok ? STYLE_URL : BLANK))
      .catch(() => BLANK)
      .then((style) => {
        if (cancelled || !container.current) return;
        const xs = blocks.flatMap((b) => b.ring.map((p) => p[0]));
        const ys = blocks.flatMap((b) => b.ring.map((p) => p[1]));
        map = new maplibregl.Map({
          container: container.current,
          style,
          bounds: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)],
          fitBoundsOptions: { padding: 24 },
          attributionControl: { compact: true },
          dragRotate: false,
          cooperativeGestures: true,
          preserveDrawingBuffer: true, // keeps the canvas content for Print / Save as PDF
        });
        map.on("load", () => {
          const m = map as maplibregl.Map;
          const firstLabel = m.getStyle().layers.find((l) => l.type === "symbol")?.id;
          m.addSource("blocks", {
            type: "geojson",
            data: {
              type: "FeatureCollection",
              features: blocks.map((b) => ({
                type: "Feature",
                properties: { fold: b.fold, homes: b.homes, destroyed: b.destroyed },
                geometry: { type: "Polygon", coordinates: [b.ring] },
              })),
            },
          });
          m.addLayer({ id: "blocks-fill", type: "fill", source: "blocks", paint: { "fill-opacity": 0.55 } }, firstLabel);
          // A 2 px surface gap between neighbouring blocks keeps each block readable.
          m.addLayer({ id: "blocks-line", type: "line", source: "blocks", paint: { "line-color": "#ffffff", "line-width": 2 } }, firstLabel);
          setReady(true);
        });
        const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 8 });
        map.on("mousemove", "blocks-fill", (event) => {
          const f = event.features?.[0];
          if (!f) return;
          const p = f.properties as { fold: number; homes: number; destroyed: number };
          popup
            .setLngLat(event.lngLat)
            .setHTML(
              `<div style="font-size:12px;line-height:1.35"><b>Block group ${p.fold}</b><br/>${p.homes} homes, ${p.destroyed} destroyed</div>`,
            )
            .addTo(map as maplibregl.Map);
        });
        map.on("mouseleave", "blocks-fill", () => popup.remove());
        mapRef.current = map;
      });
    return () => {
      cancelled = true;
      map?.remove();
      mapRef.current = null;
      setReady(false);
    };
  }, [blocks]);

  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    map.setPaintProperty("blocks-fill", "fill-color", [
      "case", ["==", ["get", "fold"], round], SPLIT_COLORS.heldOut, SPLIT_COLORS.train,
    ]);
    map.setPaintProperty("blocks-fill", "fill-opacity", ["case", ["==", ["get", "fold"], round], 0.75, 0.4]);
  }, [ready, round]);

  return <div ref={container} className="h-full w-full" role="img" aria-label={`Map of the cross-validation blocks, round ${round}`} />;
}

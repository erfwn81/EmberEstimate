import { useEffect, useMemo, useRef, useState } from "react";

import { MODEL_COLORS, MODEL_SHORT } from "../colors";
import { fmtAuc } from "../lib/format";
import type { ModelSummary } from "../types";

const LOCAL = new Intl.DateTimeFormat("en-US", { timeZone: "America/Los_Angeles", hour: "numeric" });
const LOCAL_FULL = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/Los_Angeles", weekday: "short", hour: "numeric", minute: "2-digit",
});

interface Props {
  models: Record<string, ModelSummary>;
  order: string[];
}

const H = 240;

/** Per-hour AUC lines with a coin-flip reference, crosshair tooltip and end labels. */
export function AucChart({ models, order }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);
  const boxRef = useRef<HTMLDivElement>(null);
  const [hover, setHover] = useState<number | null>(null);
  // Draw at the real pixel width so text stays 11-12 px at any size.
  const [W, setW] = useState(720);
  useEffect(() => {
    const element = boxRef.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => setW(Math.max(280, Math.round(entry.contentRect.width))));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  const endLabels = W >= 520;
  const M = { top: 16, right: endLabels ? 112 : 12, bottom: 30, left: 36 };
  const keys = order.filter((k) => models[k]?.per_hour.length);
  const times = useMemo(() => (keys.length ? models[keys[0]].per_hour.map((p) => p.utc) : []), [models, keys]);

  if (times.length < 2) {
    return (
      <div ref={boxRef}>
        <p className="py-8 text-center text-sm text-stone-500">Not enough scored hours to draw a chart.</p>
      </div>
    );
  }

  const values = keys.flatMap((k) => models[k].per_hour.map((p) => p.auc).filter((v): v is number => v != null));
  const yMin = Math.min(0.5, Math.floor(Math.min(...values) * 20) / 20);
  // Top of the axis: the next round tenth above the best hour (at most 1, "perfect").
  const yMax = Math.min(1, Math.ceil((Math.max(...values) + 0.04) * 10) / 10);
  const x = (i: number) => M.left + (i / (times.length - 1)) * (W - M.left - M.right);
  const y = (v: number) => M.top + (1 - (v - yMin) / (yMax - yMin)) * (H - M.top - M.bottom);
  const ticks = [];
  // Gridlines on round tenths only; yMin can sit on a 0.05 step below them.
  for (let k = Math.ceil(yMin * 10 - 1e-9); k <= Math.round(yMax * 10); k++) ticks.push(k / 10);
  const xTicks = times.map((t, i) => ({ i, label: LOCAL.format(new Date(t)) }))
    .filter((_, i, all) => i % Math.ceil(all.length / Math.max(3, Math.floor(W / 90))) === 0);

  // Gaps (hours without a score) break the line instead of bridging it.
  const path = (key: string) => {
    let d = "";
    let pen = "M";
    models[key].per_hour.forEach((p, i) => {
      if (p.auc == null) {
        pen = "M";
        return;
      }
      d += `${pen}${x(i).toFixed(1)},${y(p.auc).toFixed(1)}`;
      pen = "L";
    });
    return d;
  };

  // End labels, nudged apart so they never overlap.
  const ends = keys
    .map((k) => {
      const last = [...models[k].per_hour].reverse().find((p) => p.auc != null)?.auc ?? null;
      return { k, y: last == null ? 0 : y(last) };
    })
    .sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) ends[i].y = Math.max(ends[i].y, ends[i - 1].y + 14);

  const onMove = (event: React.PointerEvent) => {
    const box = svgRef.current!.getBoundingClientRect();
    const px = ((event.clientX - box.left) / box.width) * W;
    const i = Math.round(((px - M.left) / (W - M.left - M.right)) * (times.length - 1));
    setHover(i >= 0 && i < times.length ? i : null);
  };

  return (
    <div ref={boxRef} className="relative">
      <ul className="mb-2 flex flex-wrap gap-x-4 gap-y-1 text-[12px] text-stone-600" aria-label="Legend">
        {keys.map((k) => (
          <li key={k} className="flex items-center gap-1.5">
            <span className="h-0.5 w-4 rounded-full" style={{ background: MODEL_COLORS[k] }} />
            {MODEL_SHORT[k]}
          </li>
        ))}
      </ul>
      <svg ref={svgRef} width={W} height={H} viewBox={`0 0 ${W} ${H}`} className="block touch-none select-none"
           onPointerMove={onMove} onPointerLeave={() => setHover(null)} role="img"
           aria-label="Ranking score (AUC) for each hour of the fire, by model">
        {ticks.map((v) => (
          <g key={v}>
            <line x1={M.left} x2={W - M.right} y1={y(v)} y2={y(v)} stroke="#e7e5e4" strokeWidth={1} />
            <text x={M.left - 8} y={y(v)} dy="0.32em" textAnchor="end" className="fill-stone-400 text-[11px] tabular">
              {v.toFixed(1)}
            </text>
          </g>
        ))}
        <line x1={M.left} x2={W - M.right} y1={y(0.5)} y2={y(0.5)} stroke="#a8a29e" strokeDasharray="4 4" />
        <text x={M.left + 6} y={y(0.5) - 6} className="fill-stone-500 text-[11px]">Coin flip</text>
        {xTicks.map(({ i, label }) => (
          <text key={i} x={x(i)} y={H - 8} textAnchor="middle" className="fill-stone-400 text-[11px]">{label}</text>
        ))}
        {keys.map((k) => (
          <path key={k} d={path(k)} fill="none" stroke={MODEL_COLORS[k]} strokeWidth={2}
                strokeLinejoin="round" strokeLinecap="round" />
        ))}
        {endLabels && ends.map(({ k, y: ly }) => (
          <g key={k}>
            <circle cx={W - M.right + 10} cy={ly} r={4} fill={MODEL_COLORS[k]} />
            <text x={W - M.right + 18} y={ly} dy="0.32em" className="fill-stone-700 text-[12px]">{MODEL_SHORT[k]}</text>
          </g>
        ))}
        {hover != null && (
          <g pointerEvents="none">
            <line x1={x(hover)} x2={x(hover)} y1={M.top} y2={H - M.bottom} stroke="#78716c" strokeWidth={1} />
            {keys.map((k) => {
              const v = models[k].per_hour[hover]?.auc;
              return v == null ? null : (
                <circle key={k} cx={x(hover)} cy={y(v)} r={4.5} fill={MODEL_COLORS[k]} stroke="#fff" strokeWidth={2} />
              );
            })}
          </g>
        )}
      </svg>
      {hover != null && (
        <div
          className="pointer-events-none absolute top-2 z-10 min-w-[180px] rounded-xl border border-stone-200 bg-white px-3 py-2 text-[12px] shadow-card"
          style={{
            left: `${(x(hover) / W) * 100}%`,
            transform: x(hover) > W * 0.6 ? "translateX(calc(-100% - 12px))" : "translateX(12px)",
          }}
        >
          <div className="mb-1 font-medium text-stone-900">{LOCAL_FULL.format(new Date(times[hover]))}</div>
          {keys.map((k) => (
            <div key={k} className="flex items-center justify-between gap-4 text-stone-600">
              <span className="flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full" style={{ background: MODEL_COLORS[k] }} />
                {MODEL_SHORT[k]}
              </span>
              <span className="tabular font-medium text-stone-900">{fmtAuc(models[k].per_hour[hover]?.auc)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

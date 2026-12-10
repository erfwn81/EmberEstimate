import type maplibregl from "maplibre-gl";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { api } from "../api";
import { COMPARE } from "../colors";
import { AGREEMENT, compareView, damageCodes, NOT_INSPECTED } from "../lib/compare";
import { fmtElapsed, fmtInt, fmtPct } from "../lib/format";
import type { FireMeta, Meta, PopulationKey, RankingKey, Replay } from "../types";
import { Card, Notice, Segmented, Spinner } from "./Controls";
import { CompareMap, type CompareMode } from "./CompareMap";
import { LockIcon } from "./Icons";
import { Timeline } from "./Timeline";

interface Props {
  meta: Meta;
  fire: string;
  active: boolean;
}

const SHARES = [
  { value: "10", label: "Top 10%" },
  { value: "25", label: "Top 25%" },
  { value: "50", label: "Top 50%" },
];

const DAMAGE_TEXT: Record<number, string> = {
  0: "No damage",
  1: "Affected (1–10% damage)",
  2: "Minor damage (10–25%)",
  3: "Major damage (25–50%)",
  4: "Destroyed (more than 50%)",
  [NOT_INSPECTED]: "Not inspected",
};

export function CompareView({ meta, fire, active }: Props) {
  const fireMeta = meta.fires.find((f) => f.key === fire) as FireMeta;
  const [population, setPopulation] = useState<PopulationKey>("dins");
  const [ranking, setRanking] = useState<RankingKey>("model");
  const [share, setShare] = useState("25");
  const [rightMode, setRightMode] = useState<"prediction" | "agreement">("prediction");
  const [hour, setHour] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState("1");
  const [replay, setReplay] = useState<Replay | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const loadedFire = useRef<string | null>(null);
  const maps = useRef<(maplibregl.Map | null)[]>([null, null]);

  const populationOk = (key: PopulationKey) => fireMeta.populations.some((p) => p.key === key && p.available);
  const effectivePopulation: PopulationKey = populationOk(population)
    ? population
    : (fireMeta.populations.find((p) => p.available)?.key ?? population);

  useEffect(() => {
    if (!fireMeta.available) return;
    let cancelled = false;
    setError(null);
    api.replay(fire, effectivePopulation).then(
      (next) => {
        if (cancelled) return;
        if (loadedFire.current !== next.fire) {
          setHour(0);
          setPlaying(false);
        } else {
          setHour((h) => Math.min(h, next.hours.length - 1));
        }
        loadedFire.current = next.fire;
        setReplay(next);
        setSelected(null);
      },
      (reason: Error) => !cancelled && setError(reason.message),
    );
    return () => {
      cancelled = true;
    };
  }, [fire, effectivePopulation, fireMeta.available]);

  const ready = replay && replay.fire === fire && replay.population === effectivePopulation ? replay : null;
  const lastHour = ready ? ready.hours.length - 1 : 0;

  useEffect(() => {
    if (!playing || !active || !ready) return;
    const timer = window.setInterval(() => {
      setHour((h) => {
        if (h >= lastHour) {
          setPlaying(false);
          return h;
        }
        return h + 1;
      });
    }, 900 / Number(speed));
    return () => window.clearInterval(timer);
  }, [playing, active, ready, lastHour, speed]);

  useEffect(() => {
    if (!active) setPlaying(false);
  }, [active]);

  const togglePlay = useCallback(() => {
    setPlaying((p) => {
      if (!p && hour >= lastHour) setHour(0);
      return !p;
    });
  }, [hour, lastHour]);

  // Keep both maps on the same view: moving one moves the other.
  const syncing = useRef(false);
  const register = useCallback(
    (index: number) => (map: maplibregl.Map | null) => {
      maps.current[index] = map;
      if (!map) return;
      const first = maps.current[1 - index];
      if (first) map.jumpTo({ center: first.getCenter(), zoom: first.getZoom() });
      map.on("move", () => {
        if (syncing.current) return;
        const other = maps.current[1 - index];
        if (!other) return;
        syncing.current = true;
        other.jumpTo({ center: map.getCenter(), zoom: map.getZoom() });
        syncing.current = false;
      });
    },
    [],
  );
  const registerLeft = useMemo(() => register(0), [register]);
  const registerRight = useMemo(() => register(1), [register]);

  const damage = useMemo(() => (ready ? damageCodes(ready) : []), [ready]);
  const regional = effectivePopulation === "regional";
  const view = useMemo(
    () => (ready ? compareView(ready, hour, ranking, Number(share), regional) : null),
    [ready, hour, ranking, share, regional],
  );

  if (!fireMeta.available) {
    return (
      <Notice icon={<LockIcon />} title={`${fireMeta.name} is not built on this computer`}>
        Run the forecasting pipeline (scripts/active_fire) to build this fire.
      </Notice>
    );
  }
  if (error) return <Notice title="Could not load this fire">{error}</Notice>;
  if (!ready || !view) return <Spinner label={`Loading the ${fireMeta.name} fire…`} />;

  const now = ready.hours[hour];
  const c = view.counts;
  const modelName = ranking === "model" ? "our model" : "the distance-only ranking";
  const leftPopup = selected == null ? null : popupTruth(damage[selected], ready.buildings.inspected[selected] === 1);
  const rightPopup =
    selected == null ? null : popupModel(ready, selected, hour, ranking, Number(share), view.agreement[selected], modelName);

  return (
    <div className="flex h-full flex-col overflow-y-auto lg:overflow-hidden">
      {/* Controls */}
      <div className="shrink-0 border-b border-stone-200 bg-white px-3 py-3 sm:px-5">
        <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
          <div className="min-w-[220px] flex-1">
            <div className="text-[12px] font-semibold uppercase tracking-wide text-ember-700">
              {ready.name} fire · {fireMeta.where}
            </div>
            <div className="text-[13px] text-stone-600">
              Forecast made <b className="font-semibold text-stone-900">{fmtElapsed(fireMeta.discovered_utc, now.utc)}</b> after
              the fire was reported ({now.time}, {now.day})
            </div>
          </div>
          <Option label="Homes">
            <Segmented
              size="sm"
              label="Homes"
              value={effectivePopulation}
              onChange={setPopulation}
              options={fireMeta.populations.map((p) => ({
                value: p.key,
                label: p.key === "dins" ? "Inspected" : "All in the area",
                disabled: !p.available,
                title: p.label,
              }))}
            />
          </Option>
          <Option label="Model warns">
            <Segmented size="sm" label="Model warns" value={share} onChange={setShare} options={SHARES} />
          </Option>
          <Option label="Ranking">
            <Segmented
              size="sm"
              label="Ranking"
              value={ranking}
              onChange={setRanking}
              options={[
                { value: "model", label: "Our model", title: ready.model_label ?? meta.rankings.model },
                { value: "distance", label: "Distance only", title: meta.rankings.distance },
              ]}
            />
          </Option>
        </div>
        <div className="mt-3 max-w-4xl">
          <Timeline
            hours={ready.hours}
            hour={hour}
            onHour={setHour}
            playing={playing}
            onTogglePlay={togglePlay}
            speed={speed}
            onSpeed={setSpeed}
            reachedByHour={ready.reachedByHour}
          />
        </div>
      </div>

      {/* The two maps */}
      <div className="grid min-h-0 flex-1 grid-cols-1 gap-3 p-3 lg:grid-cols-2">
        <MapPanel
          kicker="Recorded after the fire"
          title="What the inspectors found"
          subtitle="CAL FIRE damage inspection (DINS). This is the real outcome."
          legend={<TruthLegend regional={regional} />}
        >
          <CompareMap
            replay={ready}
            damage={damage}
            mode="truth"
            status={null}
            hour={hour}
            selected={selected}
            popupHtml={leftPopup}
            onSelect={setSelected}
            onMap={registerLeft}
            label="Map of the damage inspectors recorded"
          />
        </MapPanel>
        <MapPanel
          kicker={`Forecast at ${now.time}, ${now.day}`}
          title="What our model predicted"
          subtitle={`Made with only the satellite fire detections and wind forecasts available at ${now.time}.`}
          legend={<ModelLegend mode={rightMode} share={share} />}
          action={
            <Segmented
              size="sm"
              label="Right map shows"
              value={rightMode}
              onChange={setRightMode}
              options={[
                { value: "prediction", label: "Prediction", title: "What the model said" },
                { value: "agreement", label: "Right or wrong", title: "Compare each home with what inspectors found" },
              ]}
            />
          }
        >
          <CompareMap
            replay={ready}
            damage={damage}
            mode={rightMode as CompareMode}
            status={rightMode === "prediction" ? view.prediction : view.agreement}
            hour={hour}
            selected={selected}
            popupHtml={rightPopup}
            onSelect={setSelected}
            onMap={registerRight}
            label="Map of what the model predicted"
          />
        </MapPanel>
      </div>

      {/* Scorecard */}
      <div className="shrink-0 border-t border-stone-200 bg-white px-3 py-3 sm:px-5">
        <Scorecard counts={c} share={Number(share)} regional={regional} time={now.time} modelName={modelName} />
      </div>
    </div>
  );
}

function Option({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-[12px] font-medium text-stone-500">{label}</span>
      {children}
    </div>
  );
}

function MapPanel({ kicker, title, subtitle, legend, action, children }: {
  kicker: string; title: string; subtitle: string; legend: React.ReactNode; action?: React.ReactNode; children: React.ReactNode;
}) {
  return (
    <Card className="flex min-h-[380px] flex-col overflow-hidden lg:min-h-0">
      <div className="border-b border-stone-100 px-4 py-3">
        <div className="text-[11px] font-semibold uppercase tracking-wide text-stone-400">{kicker}</div>
        <h2 className="text-[16px] font-semibold leading-tight text-stone-900">{title}</h2>
        <div className="mt-0.5 truncate text-[12.5px] text-stone-500" title={subtitle}>{subtitle}</div>
      </div>
      <div className="relative min-h-0 flex-1">
        {children}
        {action && <div className="absolute left-3 top-3 z-10 rounded-full bg-white/95 shadow-sm ring-1 ring-stone-200">{action}</div>}
      </div>
      <div className="border-t border-stone-100 px-4 py-2">{legend}</div>
    </Card>
  );
}

function Swatch({ color, faded }: { color: string; faded?: boolean }) {
  return <span className="inline-block h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: color, opacity: faded ? 0.5 : 1 }} />;
}

function LegendItem({ color, faded, children }: { color: string; faded?: boolean; children: React.ReactNode }) {
  return (
    <li className="flex items-center gap-1.5">
      <Swatch color={color} faded={faded} />
      {children}
    </li>
  );
}

function TruthLegend({ regional }: { regional: boolean }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-[12.5px] text-stone-600">
      <LegendItem color={COMPARE.destroyed}>Destroyed</LegendItem>
      <LegendItem color={COMPARE.damaged}>Damaged but standing</LegendItem>
      <LegendItem color={COMPARE.survived}>No damage</LegendItem>
      {regional && <LegendItem color={COMPARE.uninspected}>Not inspected (counted as not destroyed)</LegendItem>}
    </ul>
  );
}

function ModelLegend({ mode, share }: { mode: string; share: string }) {
  if (mode === "agreement") {
    return (
      <ul className="flex flex-wrap gap-x-4 gap-y-1 text-[12.5px] text-stone-600">
        <LegendItem color={COMPARE.hit}>Warned, and it was destroyed</LegendItem>
        <LegendItem color={COMPARE.missed}>Not warned, but destroyed (missed)</LegendItem>
        <LegendItem color={COMPARE.falseAlarm}>Warned, but it survived (false alarm)</LegendItem>
        <LegendItem color={COMPARE.calm}>Not warned, and it survived</LegendItem>
        <LegendItem color={COMPARE.reached} faded>Fire already there</LegendItem>
      </ul>
    );
  }
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-[12.5px] text-stone-600">
      <LegendItem color={COMPARE.destroyed}>Predicted destroyed (top {share}% risk)</LegendItem>
      <LegendItem color={COMPARE.survived}>Predicted to survive</LegendItem>
      <LegendItem color={COMPARE.reached} faded>Fire already there at this hour (no forecast)</LegendItem>
      <li className="flex items-center gap-1.5">
        <span className="h-2.5 w-3 rounded-[3px] border" style={{ background: "#fdba74", borderColor: "#ea580c" }} />
        Fire seen from space so far
      </li>
    </ul>
  );
}

function Scorecard({ counts, share, regional, time, modelName }: {
  counts: ReturnType<typeof compareView>["counts"]; share: number; regional: boolean; time: string; modelName: string;
}) {
  const precision = counts.warned ? counts.hit / counts.warned : null;
  const recall = counts.destroyedAhead ? counts.hit / counts.destroyedAhead : null;
  const agree = counts.scored ? (counts.hit + counts.calm) / counts.scored : null;
  const baseRate = counts.scored ? counts.destroyedAhead / counts.scored : null;
  return (
    <div className="flex flex-col gap-3 xl:flex-row xl:items-center">
      <div className="grid flex-none grid-cols-2 gap-2 sm:grid-cols-4">
        <Box color={COMPARE.hit} value={counts.hit} label="Warned · destroyed" note="correct warning" />
        <Box color={COMPARE.missed} value={counts.missed} label="Not warned · destroyed" note="missed" />
        <Box color={COMPARE.falseAlarm} value={counts.falseAlarm} label="Warned · survived" note="false alarm" />
        <Box color={COMPARE.calm} value={counts.calm} label="Not warned · survived" note="correctly calm" />
      </div>
      <div className="min-w-0 flex-1 text-[13px] leading-relaxed text-stone-600">
        Counting the <b className="font-semibold text-stone-900">{fmtInt(counts.scored)}</b>{" "}
        {regional ? "homes" : "inspected homes"} still ahead of the fire at {time}
        {regional ? " (homes not inspected count as not destroyed)" : ""}. {capital(modelName)} warned about{" "}
        <b className="font-semibold text-stone-900">{fmtInt(counts.warned)}</b> (its top {share}%):{" "}
        <b className="font-semibold text-stone-900">{fmtPct(precision)}</b> of them were destroyed, against{" "}
        {fmtPct(baseRate)} of all these homes. Of the{" "}
        <b className="font-semibold text-stone-900">{fmtInt(counts.destroyedAhead)}</b> of these homes that were destroyed, it had
        warned about <b className="font-semibold text-stone-900">{fmtPct(recall)}</b>; a random list of the same size would catch
        about {share}%.
        Overall, the prediction matched the inspectors for <b className="font-semibold text-stone-900">{fmtPct(agree)}</b> of homes.
      </div>
    </div>
  );
}

function Box({ color, value, label, note }: { color: string; value: number; label: string; note: string }) {
  return (
    <div className="rounded-xl bg-stone-50 px-3 py-2 ring-1 ring-stone-100">
      <div className="flex items-center gap-1.5 text-[11.5px] font-medium text-stone-500">
        <Swatch color={color} />
        {label}
      </div>
      <div className="tabular text-xl font-semibold leading-tight text-stone-900">{fmtInt(value)}</div>
      <div className="text-[11px] text-stone-400">{note}</div>
    </div>
  );
}

const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

function popupTruth(code: number, inspected: boolean): string {
  const text = DAMAGE_TEXT[code] ?? "Unknown";
  const note = inspected ? "" : `<div class="mt-0.5 text-[12px] text-stone-500">Counted as not destroyed</div>`;
  return `<div class="text-stone-700"><div class="text-[11px] font-semibold uppercase tracking-wide text-stone-400">What the inspectors found</div>`
    + `<div class="mt-1 text-[15px] font-semibold text-stone-900">${text}</div>${note}</div>`;
}

function popupModel(replay: Replay, index: number, hour: number, ranking: RankingKey, share: number, agreement: number,
                    modelName: string): string {
  const percentile = replay.rankings[ranking][hour * replay.n + index];
  const reached = replay.reachedAt[index] <= hour || percentile === 0;
  const time = replay.hours[hour].time;
  let head: string;
  let detail: string;
  if (reached) {
    head = "Fire already there";
    detail = `This home was inside the fire area seen from space by ${time}, so no forecast was needed.`;
  } else {
    const warned = percentile >= 101 - share;
    head = warned ? "Predicted destroyed" : "Predicted to survive";
    detail = `Riskier than ${Math.max(0, percentile - 1)}% of the homes still ahead (warning list: top ${share}%).`;
  }
  const verdicts: Record<number, string> = {
    [AGREEMENT.hit]: "Correct: it was destroyed.",
    [AGREEMENT.calm]: "Correct: it survived.",
    [AGREEMENT.missed]: "Missed: it was destroyed.",
    [AGREEMENT.falseAlarm]: "False alarm: it survived.",
  };
  const verdict = !reached && verdicts[agreement]
    ? `<div class="mt-2 border-t border-stone-100 pt-2 text-[13px] font-medium text-stone-900">${verdicts[agreement]}</div>`
    : "";
  return `<div class="text-stone-700"><div class="text-[11px] font-semibold uppercase tracking-wide text-stone-400">${capital(modelName)} at ${time}</div>`
    + `<div class="mt-1 text-[15px] font-semibold text-stone-900">${head}</div><div class="mt-0.5 text-[13px]">${detail}</div>`
    + `${verdict}</div>`;
}

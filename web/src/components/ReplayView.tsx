import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { api } from "../api";
import { pickRanking, rankingShort } from "../lib/decode";
import { fmtElapsed, fmtInt, fmtPct } from "../lib/format";
import { hourView } from "../lib/hour";
import type { FireMeta, Meta, PopulationKey, RankingKey, Replay } from "../types";
import { Card, Notice, Segmented, Spinner, Switch } from "./Controls";
import { HomePopup } from "./HomePopup";
import { FirePicker } from "./FirePicker";
import { ChevronDown, LockIcon } from "./Icons";
import { Legend } from "./Legend";
import { MapView } from "./MapView";
import { Timeline } from "./Timeline";

interface Props {
  meta: Meta;
  fire: string;
  onFire: (fire: string) => void;
  active: boolean;
}

const STEP_MS = 900;

export function ReplayView({ meta, fire, onFire, active }: Props) {
  const fireMeta = meta.fires.find((f) => f.key === fire) as FireMeta;
  const [population, setPopulation] = useState<PopulationKey>("dins");
  const [rankingChoice, setRanking] = useState<RankingKey | null>(null);
  const [hindsight, setHindsight] = useState(false);
  const [hour, setHour] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState("1");
  const [replay, setReplay] = useState<Replay | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [expanded, setExpanded] = useState(() => window.innerWidth >= 640);
  const loadedFire = useRef<string | null>(null);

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
          setRanking(null); // each fire opens on its own default ranking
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
  const ranking: RankingKey = ready ? pickRanking(ready, rankingChoice) : "model";
  const lastHour = ready ? ready.hours.length - 1 : 0;

  // Playback: one forecast hour every STEP_MS / speed.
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
    }, STEP_MS / Number(speed));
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

  // Space plays/pauses, arrow keys step, unless a control has focus.
  useEffect(() => {
    if (!active) return;
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      if (target.closest("input, select, textarea, button")) return;
      if (event.key === " ") {
        event.preventDefault();
        togglePlay();
      } else if (event.key === "ArrowRight") setHour((h) => Math.min(lastHour, h + 1));
      else if (event.key === "ArrowLeft") setHour((h) => Math.max(0, h - 1));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [active, togglePlay, lastHour]);

  const view = useMemo(() => (ready ? hourView(ready, hour, ranking) : null), [ready, hour, ranking]);

  if (!fireMeta.available) {
    return (
      <Notice icon={<LockIcon />} title={`${fireMeta.name} is not built on this computer`}>
        {fireMeta.role === "test"
          ? `${fireMeta.name} is the held-out test fire. It is scored once, on the main research computer, so its replay appears here only after that run's outputs are copied over.`
          : "Run the forecasting pipeline (scripts/active_fire) to build this fire's replay."}
      </Notice>
    );
  }
  if (error) return <Notice title="Could not load the replay">{error}</Notice>;
  if (!ready || !view) return <Spinner label={`Loading the ${fireMeta.name} replay…`} />;

  const now = ready.hours[hour];
  const lift =
    view.warnedDestroyedRate != null && view.aheadDestroyedRate ? view.warnedDestroyedRate / view.aheadDestroyedRate : null;

  return (
    <div className="absolute inset-0">
      <MapView
        replay={ready}
        hour={hour}
        status={view.status}
        hindsight={hindsight}
        active={active}
        selected={selected}
        onSelect={setSelected}
        popup={selected != null && <HomePopup replay={ready} index={selected} hour={hour} ranking={ranking} hindsight={hindsight} />}
      />

      {/* Summary card */}
      <div className="pointer-events-none absolute inset-x-3 top-3 sm:inset-x-auto sm:left-5 sm:top-5 sm:w-[340px]">
        <Card className="thin-scroll pointer-events-auto max-h-[calc(100dvh-17rem)] overflow-y-auto min-[960px]:max-h-[calc(100dvh-6rem)]">
          <div className="p-4 sm:p-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="text-[12px] font-semibold uppercase tracking-wide text-ember-700">{ready.name} fire</div>
                <div className="mt-0.5 text-[13px] text-stone-500">
                  {fmtElapsed(fireMeta.discovered_utc, now.utc)} after it was reported
                </div>
              </div>
              <button
                type="button"
                onClick={() => setExpanded((e) => !e)}
                aria-expanded={expanded}
                aria-label={expanded ? "Hide options" : "Show options"}
                className="-mr-1 rounded-lg p-1 text-stone-400 hover:bg-stone-100 hover:text-stone-700"
              >
                <ChevronDown width={18} height={18} className={`transition-transform ${expanded ? "rotate-180" : ""}`} />
              </button>
            </div>

            <div className="mt-4 grid grid-cols-3 gap-2">
              <Stat value={fmtInt(view.reached)} label="reached by the fire" />
              <Stat value={fmtInt(view.ahead)} label="still ahead" />
              <Stat value={fmtInt(view.warned)} label="on the warning list" accent />
            </div>
          </div>

          {expanded && (
            <>
              <div className="space-y-4 border-t border-stone-100 p-4 sm:p-5">
                <div className="sm:hidden">
                  <Field label="Fire">
                    <FirePicker fires={meta.fires} fire={fire} onFire={onFire} className="w-full" />
                  </Field>
                </div>
                <Field label="Rank homes by">
                  <Segmented
                    block
                    columns={ready.availableRankings.length > 3 ? 2 : undefined}
                    size="sm"
                    label="Rank homes by"
                    value={ranking}
                    onChange={setRanking}
                    options={ready.availableRankings.map((key) => ({
                      value: key,
                      label: rankingShort(ready, key, "Warning model"),
                      title: ready.ranking_labels?.[key] ?? (key === "model" ? ready.model_label : undefined) ?? meta.rankings[key],
                    }))}
                  />
                  {ready.ranking_note && (
                    <p className="mt-2 rounded-md bg-amber-50 px-2.5 py-1.5 text-[12px] leading-relaxed text-amber-900">
                      {ready.ranking_note}
                    </p>
                  )}
                </Field>
                <Field label="Homes">
                  <Segmented
                    block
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
                </Field>
                <Switch
                  checked={hindsight}
                  onChange={setHindsight}
                  label="Show what happened"
                  description={
                    hindsight ? (
                      view.warnedDestroyedRate == null ? (
                        "No inspected homes on the warning list this hour."
                      ) : (
                        <>
                          <b className="font-semibold text-stone-900">{fmtPct(view.warnedDestroyedRate)}</b> of the homes on the
                          warning list were later destroyed, against{" "}
                          <b className="font-semibold text-stone-900">{fmtPct(view.aheadDestroyedRate)}</b> of all homes still
                          ahead
                          {lift != null && lift >= 1.05 ? ` (${lift.toFixed(1)}× as often)` : ""}.
                        </>
                      )
                    ) : (
                      "Colour homes by the damage CAL FIRE found afterwards."
                    )
                  }
                />
              </div>
              <div className="border-t border-stone-100 p-4 sm:p-5">
                <Legend hindsight={hindsight} regional={effectivePopulation === "regional"} />
              </div>
            </>
          )}
        </Card>
      </div>

      {/* Timeline */}
      <div className="pointer-events-none absolute inset-x-3 bottom-10 flex justify-center sm:inset-x-5 sm:bottom-6 min-[960px]:left-[380px]">
        <Card className="pointer-events-auto w-full max-w-3xl px-4 py-3 sm:px-5">
          <Timeline
            hours={ready.hours}
            hour={hour}
            onHour={(h) => setHour(h)}
            playing={playing}
            onTogglePlay={togglePlay}
            speed={speed}
            onSpeed={setSpeed}
            reachedByHour={ready.reachedByHour}
          />
        </Card>
      </div>
    </div>
  );
}

function Stat({ value, label, accent }: { value: string; label: string; accent?: boolean }) {
  return (
    <div className={`rounded-xl px-2.5 py-2 ${accent ? "bg-warn-100/70" : "bg-stone-100/80"}`}>
      <div className={`tabular text-lg font-semibold leading-tight ${accent ? "text-warn-700" : "text-stone-900"}`}>{value}</div>
      <div className="mt-0.5 text-[11.5px] leading-tight text-stone-500">{label}</div>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="mb-1.5 text-[12px] font-medium text-stone-500">{label}</div>
      {children}
    </div>
  );
}

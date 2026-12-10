import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { api } from "../api";
import { fmtElapsed, fmtInt } from "../lib/format";
import { type TrackRecord, arrivals, hourView, trackRecord, warningZones } from "../lib/hour";
import type { FireMeta, Meta, PopulationKey, RankingKey, Replay } from "../types";
import { Card, Notice, Segmented, Spinner } from "./Controls";
import { HomePopup } from "./HomePopup";
import { ChevronDown, LockIcon } from "./Icons";
import { Legend } from "./Legend";
import { type Basemap, type ColorMode, type Focus, MapView } from "./MapView";
import { Timeline } from "./Timeline";
import { TrackRecordPanel } from "./TrackRecordPanel";
import { ZonesPanel } from "./ZonesPanel";

interface Props {
  meta: Meta;
  fire: string;
  onFire: (fire: string) => void;
  active: boolean;
}

type Panel = "overview" | "zones" | "record";

const STEP_MS = 900;

/** Short button labels for each ranking. */
const RANKING_SHORT: Record<RankingKey, (replay: Replay) => string> = {
  model: (replay) => (replay.rankings.previous ? "New model" : "Model"),
  previous: () => "Previous",
  distance: () => "Distance",
};

export function ReplayView({ meta, fire, onFire, active }: Props) {
  const fireMeta = meta.fires.find((f) => f.key === fire) as FireMeta;
  const [population, setPopulation] = useState<PopulationKey>("dins");
  const [ranking, setRanking] = useState<RankingKey>("model");
  const [mode, setMode] = useState<ColorMode>("live");
  const [basemap, setBasemap] = useState<Basemap>("map");
  const [panel, setPanel] = useState<Panel>("overview");
  const [hour, setHour] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState("1");
  const [replay, setReplay] = useState<Replay | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [focus, setFocus] = useState<Focus | null>(null);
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

  // A fire without the newer model has no "previous" ranking: fall back to the model.
  const activeRanking: RankingKey = ready && !ready.rankingKeys.includes(ranking) ? "model" : ranking;
  const view = useMemo(
    () => (ready ? hourView(ready, hour, activeRanking) : null),
    [ready, hour, activeRanking],
  );
  const arrival = useMemo(
    () => (ready ? Object.fromEntries(ready.rankingKeys.map((k) => [k, arrivals(ready, k)])) : null),
    [ready],
  );
  const record = useMemo(
    () =>
      ready && arrival
        ? (Object.fromEntries(ready.rankingKeys.map((k) => [k, trackRecord(ready, arrival[k], hour)])) as Partial<
            Record<RankingKey, TrackRecord>
          >)
        : null,
    [ready, arrival, hour],
  );
  const zones = useMemo(
    () => (ready && view && panel === "zones" ? warningZones(ready, view.status, hour) : []),
    [ready, view, hour, panel],
  );

  if (!fireMeta.available) {
    return (
      <Notice icon={<LockIcon />} title={`${fireMeta.name} is not built on this computer`}>
        {fireMeta.role === "test"
          ? `${fireMeta.name} is a held-out test fire. It is scored once, on the main research computer, so its replay appears here only after that run's outputs are copied over.`
          : "Run the forecasting pipeline (scripts/active_fire) to build this fire's replay."}
      </Notice>
    );
  }
  if (error) return <Notice title="Could not load the replay">{error}</Notice>;
  if (!ready || !view || !record) return <Spinner label={`Loading the ${fireMeta.name} replay…`} />;

  const now = ready.hours[hour];
  const secondLook = ready.source === "second_look";
  const regional = effectivePopulation === "regional";

  return (
    <div className="absolute inset-0">
      <MapView
        replay={ready}
        hour={hour}
        status={view.status}
        mode={mode}
        basemap={basemap}
        focus={focus}
        active={active}
        selected={selected}
        onSelect={setSelected}
        popup={
          selected != null && (
            <HomePopup replay={ready} index={selected} hour={hour} ranking={activeRanking} mode={mode} photos={meta.photos && ready.photos !== false} />
          )
        }
      />

      {/* Summary card */}
      <div className="pointer-events-none absolute inset-x-3 top-3 sm:inset-x-auto sm:left-5 sm:top-5 sm:w-[352px]">
        <Card className="thin-scroll pointer-events-auto max-h-[calc(100dvh-17rem)] overflow-y-auto min-[960px]:max-h-[calc(100dvh-6rem)]">
          <div className="p-4 sm:p-5">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <span className="text-[12px] font-semibold uppercase tracking-wide text-ember-700">{ready.name} fire</span>
                  <span
                    className={`rounded-full px-1.5 py-px text-[10.5px] font-semibold uppercase tracking-wide ${
                      secondLook
                        ? "bg-amber-100 text-amber-800"
                        : fireMeta.role === "test"
                          ? "bg-sky-100 text-sky-800"
                          : "bg-stone-100 text-stone-600"
                    }`}
                  >
                    {secondLook ? "Second look" : fireMeta.role === "test" ? "Test fire" : "Training fire"}
                  </span>
                </div>
                <div className="mt-1 text-[15px] font-semibold leading-snug text-stone-900">
                  {now.day}, {now.time}
                </div>
                <div className="text-[12.5px] text-stone-500">{fmtElapsed(fireMeta.discovered_utc, now.utc)} after it was reported</div>
                {secondLook && (
                  <p className="mt-2 rounded-lg bg-amber-50 px-2.5 py-1.5 text-[12px] leading-snug text-amber-900">
                    Exploratory. Eaton was already used once for the registered test, so these
                    scores (new model, trained on all of Palisades) are a second look, not a test.
                  </p>
                )}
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

            <div className="mt-3.5 grid grid-cols-3 gap-2">
              <Stat
                value={fmtInt(view.reached)}
                label="reached"
                sub={view.reached ? `${fmtInt(view.reachedLost)} destroyed` : undefined}
              />
              <Stat value={fmtInt(view.ahead)} label="still ahead" />
              <Stat value={fmtInt(view.warned)} label="warning list" accent />
            </div>
          </div>

          {expanded && (
            <div className="border-t border-stone-100">
              <div className="px-4 pt-3 sm:px-5">
                <Segmented
                  block
                  size="sm"
                  label="Panel"
                  value={panel}
                  onChange={setPanel}
                  options={[
                    { value: "overview", label: "Layers" },
                    { value: "zones", label: "Warn now" },
                    { value: "record", label: "Track record" },
                  ]}
                />
              </div>

              {panel === "overview" && (
                <div className="space-y-4 p-4 sm:p-5">
                  <div className="sm:hidden">
                    <Field label="Fire">
                      <Segmented
                        block
                        size="sm"
                        label="Fire"
                        value={fire}
                        onChange={onFire}
                        options={meta.fires.map((f) => ({ value: f.key, label: f.name, disabled: !f.available }))}
                      />
                    </Field>
                  </div>
                  <Field label="Colour homes by">
                    <Segmented
                      block
                      size="sm"
                      label="Colour homes by"
                      value={mode}
                      onChange={setMode}
                      options={[
                        { value: "live", label: "Live forecast", title: "Risk for homes ahead; damage appears as the fire reaches each home" },
                        { value: "final", label: "Final damage", title: "Every home coloured by the damage found afterwards (hindsight)" },
                      ]}
                    />
                    <p className="mt-1.5 text-[12px] leading-snug text-stone-500">
                      {mode === "live"
                        ? "Damage appears only when the fire reaches a home, as it would have during the fire."
                        : "Hindsight: every home shows the damage CAL FIRE found afterwards, from the first hour."}
                    </p>
                  </Field>
                  <Field label="Warning list made by">
                    <Segmented
                      block
                      size="sm"
                      label="Warning list made by"
                      value={activeRanking}
                      onChange={setRanking}
                      options={ready.rankingKeys.map((k) => ({
                        value: k,
                        label: RANKING_SHORT[k](ready),
                        title: ready.ranking_labels[k] ?? meta.rankings[k],
                      }))}
                    />
                  </Field>
                  <div className="grid grid-cols-2 gap-3">
                    <Field label="Background">
                      <Segmented
                        block
                        size="sm"
                        label="Background"
                        value={basemap}
                        onChange={setBasemap}
                        options={[
                          { value: "map", label: "Map" },
                          { value: "satellite", label: "Aerial", title: "USGS aerial imagery (capture date varies by area)" },
                        ]}
                      />
                    </Field>
                  </div>
                  <Field label="Homes">
                    <Segmented
                      block
                      size="sm"
                      label="Homes"
                      value={effectivePopulation}
                      onChange={setPopulation}
                      options={fireMeta.populations.map((p) => ({
                        value: p.key,
                        label: p.key === "dins" ? "Inspected by CAL FIRE" : "All in the area",
                        disabled: !p.available,
                        title: p.label,
                      }))}
                    />
                  </Field>
                  <div className="border-t border-stone-100 pt-4">
                    <Legend mode={mode} regional={regional} />
                  </div>
                </div>
              )}

              {panel === "zones" && (
                <ZonesPanel
                  zones={zones}
                  warned={view.warned}
                  onZone={(z) => setFocus({ lon: z.lon, lat: z.lat, zoom: 15, nonce: Date.now() })}
                  onReset={() => setFocus({ lon: (ready.bounds[0] + ready.bounds[2]) / 2, lat: (ready.bounds[1] + ready.bounds[3]) / 2, zoom: 12, nonce: Date.now() })}
                />
              )}

              {panel === "record" && (
                <TrackRecordPanel
                  record={record}
                  ranking={activeRanking}
                  replay={ready}
                  warnedRate={view.warnedDestroyedRate}
                  aheadRate={view.aheadDestroyedRate}
                  hourLabel={now.time}
                />
              )}
            </div>
          )}
        </Card>
      </div>

      {/* Timeline */}
      <div className="pointer-events-none absolute inset-x-3 bottom-10 flex justify-center sm:inset-x-5 sm:bottom-6 min-[960px]:left-[392px]">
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

function Stat({ value, label, sub, accent }: { value: string; label: string; sub?: string; accent?: boolean }) {
  return (
    <div className={`rounded-xl px-2.5 py-2 ${accent ? "bg-warn-100/70" : "bg-stone-100/80"}`}>
      <div className={`tabular text-lg font-semibold leading-tight ${accent ? "text-warn-700" : "text-stone-900"}`}>{value}</div>
      <div className="mt-0.5 text-[11.5px] leading-tight text-stone-500">{label}</div>
      {sub && <div className="mt-0.5 text-[10.5px] leading-tight text-stone-400">{sub}</div>}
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


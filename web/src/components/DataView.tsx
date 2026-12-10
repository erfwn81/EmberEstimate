import { useEffect, useState } from "react";

import { api } from "../api";
import { MODEL_COLORS, SPLIT_COLORS } from "../colors";
import { fmtAuc, fmtInt, fmtPct } from "../lib/format";
import type { DataSummary, FeatureRow, FireData, GalleryItem, PopulationKey } from "../types";
import { Card, CsvButton, Notice, Segmented, Spinner } from "./Controls";
import { FoldMap } from "./FoldMap";

const SECTIONS = [
  { id: "fires", label: "Fires" },
  { id: "split", label: "Train / test split" },
  { id: "labels", label: "Damage labels" },
  { id: "features", label: "Model inputs" },
  { id: "hours", label: "Forecast hours" },
  { id: "rows", label: "Example rows" },
  { id: "photos", label: "Photos" },
  { id: "sources", label: "Sources" },
];

export function DataView() {
  const [summary, setSummary] = useState<DataSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.data().then(setSummary, (reason: Error) => setError(reason.message));
  }, []);

  if (error) return <Notice title="Could not load the data tables">{error}</Notice>;
  if (!summary) return <Spinner label="Loading the data tables…" />;

  return (
    <div className="thin-scroll h-full overflow-y-auto">
      <div className="mx-auto max-w-6xl px-4 pb-16 pt-6 sm:px-6 sm:pt-8">
        <header>
          <h1 className="text-2xl font-semibold tracking-tight text-stone-900">The data behind the forecasts</h1>
          <p className="mt-2 max-w-3xl text-[15px] leading-relaxed text-stone-600">
            Every number here comes from public sources. Homes are the rows; the damage CAL FIRE recorded afterwards is the answer
            the model tries to predict; satellite fire detections and weather forecasts are only used if they were available at the
            hour of the forecast.
          </p>
          {summary.demo && (
            <div className="mt-3 inline-block rounded-lg bg-amber-100 px-3 py-1.5 text-[13px] text-amber-900">
              Demo data: the numbers on this page are made up.
            </div>
          )}
        </header>

        <nav aria-label="Sections" className="sticky top-0 z-10 -mx-4 mt-5 overflow-x-auto bg-stone-50/90 px-4 py-2 backdrop-blur sm:-mx-6 sm:px-6">
          <div className="flex gap-1.5">
            {SECTIONS.map((s) => (
              <a
                key={s.id}
                href={`#data-${s.id}`}
                onClick={(event) => {
                  event.preventDefault();
                  document.getElementById(`data-${s.id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
                }}
                className="whitespace-nowrap rounded-full border border-stone-200 bg-white px-3 py-1 text-[12.5px] font-medium text-stone-600 hover:border-stone-300 hover:text-stone-900"
              >
                {s.label}
              </a>
            ))}
          </div>
        </nav>

        <Section
          id="fires"
          title={summary.fires.park ? "Three fires, three roles" : "Two fires, two roles"}
          intro={
            "The models are built and tuned on Palisades only. Eaton is kept aside as the test fire: it was scored once for the registered test with the models frozen, and the new model's Eaton numbers are labelled as an exploratory second look." +
            (summary.fires.park
              ? " Park (Butte County, July 2024) is a clean third test: models trained on both Los Angeles fires were frozen and run on it once."
              : "")
          }
        >
          <div className={`grid gap-4 md:grid-cols-2 ${summary.fires.park ? "xl:grid-cols-3" : ""}`}>
            {Object.entries(summary.fires).map(([key, fire]) => (
              <FireCard key={key} fire={fire} />
            ))}
          </div>
        </Section>

        <Section
          id="split"
          title="How the data are divided"
          intro="Nearby homes burn together, so a random split would let the model peek at a home's neighbours. Instead the Palisades area is cut into 937.5 m blocks; every block goes to one of five groups. In each round the model trains on four groups and predicts the fifth, so every home gets a prediction from a model that never saw its block."
          actions={
            summary.split && (
              <CsvButton
                filename="palisades_split_folds.csv"
                table={() => ({
                  header: ["group", "blocks", "homes", "destroyed", "share_destroyed"],
                  rows: summary.split!.folds.map((f) => [`Palisades ${f.fold}`, f.blocks, f.homes, f.destroyed, (f.destroyed / Math.max(1, f.homes)).toFixed(4)]),
                })}
              />
            )
          }
        >
          {summary.split ? (
            <SplitPanel split={summary.split} eaton={summary.fires.eaton} hours={summary.fires.palisades?.populations.dins?.hours ?? 0} />
          ) : (
            <Empty>Run Stage 3 to see the split.</Empty>
          )}
        </Section>

        <Section
          id="labels"
          title="Damage labels"
          intro="CAL FIRE inspectors recorded a damage class for each structure after the fire. Destroyed (more than 50% damage) is the positive class; every other class counts as not destroyed. Only residential structures are used."
          actions={
            <CsvButton
              filename="damage_labels.csv"
              table={() => ({
                header: ["fire", "damage_class", "label", "homes"],
                rows: Object.values(summary.fires).flatMap((fire) =>
                  Object.entries(fire.populations.dins?.damage ?? {}).map(([name, count]) => [
                    fire.name, name, name.startsWith("Destroyed") ? 1 : 0, count,
                  ]),
                ),
              })}
            />
          }
        >
          <div className="grid gap-4 md:grid-cols-2">
            {Object.entries(summary.fires).map(([key, fire]) => (
              <DamageTable key={key} fire={fire} />
            ))}
          </div>
        </Section>

        <Section
          id="features"
          title="What the model looks at"
          intro="Fifteen features describe each home before the fire; nine describe the fire and weather at the hour of the forecast. The new model adds twelve more, marked New: greenery from 2024 aerial photos, how much of the neighbourhood the fire has already reached, and the fire's shape relative to the wind. The bar shows how well each feature on its own separates destroyed from surviving homes on Palisades (0.5 = no better than chance)."
          actions={
            <CsvButton
              filename="model_inputs.csv"
              table={() => ({
                header: ["feature", "group", "unit", "meaning", "new_in_revision_4", "median_destroyed", "median_survived", "single_feature_auc", "missing_share"],
                rows: summary.features.map((f) => [f.name, f.group, f.unit, f.description, f.new ? 1 : 0, f.median_destroyed, f.median_survived, f.auc?.toFixed(4), f.missing.toFixed(4)]),
              })}
            />
          }
        >
          <FeatureTable rows={summary.features} />
        </Section>

        <Section
          id="hours"
          title="Forecast hours (Palisades)"
          intro="A new forecast is issued every hour for the homes the fire has not reached yet. An hour is scored only when at least 50 of those homes were later destroyed and at least 50 survived."
          actions={
            <CsvButton
              filename="palisades_forecast_hours.csv"
              table={() => ({
                header: ["forecast_utc", "local_time", "homes_ahead", "later_destroyed", "scored", "auc_new_model", "auc_previous_model", "auc_distance"],
                rows: summary.hours.map((h) => [h.hour.utc, `${h.hour.day} ${h.hour.time}`, h.ahead, h.destroyed, h.eligible ? 1 : 0, h.auc_new?.toFixed(4), h.auc_model?.toFixed(4), h.auc_distance?.toFixed(4)]),
              })}
            />
          }
        >
          <HourTable rows={summary.hours} />
        </Section>

        <Section
          id="rows"
          title="What one row looks like"
          intro="A random sample of the rows the model is trained on: one home at one forecast hour. Destroyed is the answer it must predict; it is never an input."
          actions={
            summary.sample.rows.length > 0 && (
              <CsvButton
                filename="example_rows.csv"
                table={() => ({
                  header: ["forecast_hour", ...summary.sample.columns, summary.sample.score_model === "R4_lgbm" ? "new_model_score" : "model_score", "destroyed"],
                  rows: summary.sample.rows.map((r) => [r.hour, ...r.values, r.score, r.destroyed]),
                })}
              />
            )
          }
        >
          <SampleTable sample={summary.sample} />
        </Section>

        <Section
          id="photos"
          title="Before and after photos"
          intro="Public aerial photos of a few inspected homes: USDA NAIP from May 2024 and NOAA emergency-response imagery from 28 January 2025. Click any home on the Replay map to see its own pair. The new model reads only the greenery around each home from the same 2024 flight (its near-infrared band, at 2.5 m); the after photos show the outcome, so no model ever sees them."
        >
          <Gallery items={summary.gallery} demo={summary.demo} />
        </Section>

        <Section
          id="sources"
          title="Sources"
          intro="All inputs are public and need no account."
          actions={
            <CsvButton
              filename="sources.csv"
              table={() => ({
                header: ["source", "provider", "what", "resolution", "time", "use", "license"],
                rows: summary.sources.map((r) => [r.name, r.provider, r.what, r.resolution, r.time, r.use, r.license]),
              })}
            />
          }
        >
          <SourcesTable rows={summary.sources} />
        </Section>
      </div>
    </div>
  );
}

function Section({ id, title, intro, actions, children }: { id: string; title: string; intro: string; actions?: React.ReactNode; children: React.ReactNode }) {
  return (
    <section id={`data-${id}`} className="scroll-mt-16 pt-10">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold tracking-tight text-stone-900">{title}</h2>
          <p className="mt-1.5 max-w-3xl text-[14px] leading-relaxed text-stone-600">{intro}</p>
        </div>
        {actions && <div className="mt-0.5 flex shrink-0 gap-2">{actions}</div>}
      </div>
      <div className="mt-4">{children}</div>
    </section>
  );
}

function Empty({ children }: { children: React.ReactNode }) {
  return <Card className="p-5 text-sm text-stone-500">{children}</Card>;
}

function FireCard({ fire }: { fire: FireData }) {
  const [population, setPopulation] = useState<PopulationKey>("dins");
  const data = fire.populations[population] ?? fire.populations.dins;
  if (!data) {
    return (
      <Card className="p-5">
        <div className="text-sm font-semibold text-stone-900">{fire.name}</div>
        <div className="mt-1 text-sm text-stone-500">Not built on this computer yet.</div>
      </Card>
    );
  }
  const test = fire.role === "test";
  const share = data.destroyed / Math.max(1, data.destroyed + data.not_destroyed);
  return (
    <Card className="p-5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-base font-semibold text-stone-900">{fire.name} fire</span>
            <span
              className={`rounded-full px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${
                test ? "bg-orange-100 text-orange-800" : "bg-blue-100 text-blue-800"
              }`}
            >
              {test ? "Test" : "Training"}
            </span>
          </div>
          <div className="mt-0.5 text-[13px] text-stone-500">{fire.where}</div>
        </div>
        {fire.populations.regional && (
          <Segmented
            size="sm"
            label="Homes"
            value={population}
            onChange={setPopulation}
            options={[
              { value: "dins", label: "Inspected" },
              { value: "regional", label: "All" },
            ]}
          />
        )}
      </div>
      <dl className="mt-4 grid grid-cols-3 gap-2">
        <Metric label={population === "dins" ? "homes inspected" : "homes in the area"} value={fmtInt(data.homes)} />
        <Metric label="destroyed" value={fmtInt(data.destroyed)} sub={fmtPct(share)} />
        <Metric label="forecast hours" value={String(data.hours)} sub={`${data.first_hour.time} → ${data.last_hour.day.split(" ")[0]} ${data.last_hour.time}`} />
      </dl>
      <div className="mt-4">
        <div className="flex h-2.5 overflow-hidden rounded-full bg-stone-100" aria-hidden>
          <div className="h-full bg-stone-900" style={{ width: `${share * 100}%` }} />
          <div className="h-full bg-[#0aa86a]" style={{ width: `${(1 - share) * 100}%`, marginLeft: 2 }} />
        </div>
        <div className="mt-1.5 flex justify-between text-[12px] text-stone-500">
          <span>{fmtInt(data.destroyed)} destroyed</span>
          <span>{fmtInt(data.not_destroyed)} not destroyed{population === "regional" ? ` · ${fmtInt(data.homes - data.inspected)} not inspected` : ""}</span>
        </div>
      </div>
      <p className="mt-3 text-[12.5px] leading-snug text-stone-500">
        At the first forecast ({data.first_hour.time}), {fmtInt(data.at_risk_first_hour)} homes were still ahead of the fire;{" "}
        {fmtInt(data.at_risk_first_hour_destroyed)} of them were later destroyed. {fmtInt(data.rows)} home-hour rows in total.
      </p>
    </Card>
  );
}

function Metric({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-xl bg-stone-100/80 px-3 py-2">
      <dd className="tabular text-lg font-semibold leading-tight text-stone-900">{value}</dd>
      <dt className="text-[11.5px] leading-tight text-stone-500">{label}</dt>
      {sub && <dd className="mt-0.5 text-[11px] leading-tight text-stone-400">{sub}</dd>}
    </div>
  );
}

function SplitPanel({ split, eaton, hours }: { split: NonNullable<DataSummary["split"]>; eaton: FireData | undefined; hours: number }) {
  const [round, setRound] = useState(1);
  const [playing, setPlaying] = useState(false);
  useEffect(() => {
    if (!playing) return;
    const timer = window.setInterval(() => setRound((r) => (r % 5) + 1), 1400);
    return () => window.clearInterval(timer);
  }, [playing]);
  const totals = split.folds.reduce((a, f) => ({ homes: a.homes + f.homes, destroyed: a.destroyed + f.destroyed, blocks: a.blocks + f.blocks }), { homes: 0, destroyed: 0, blocks: 0 });
  const held = split.folds.find((f) => f.fold === round);
  const eatonData = eaton?.populations.dins;
  return (
    <div className="grid gap-4 lg:grid-cols-[1.25fr_1fr]">
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-stone-100 px-4 py-3">
          <div className="text-[13px] text-stone-600">
            Round <b className="font-semibold text-stone-900">{round}</b> of 5: predict block group {round} with a model trained on the other four
          </div>
          <div className="flex items-center gap-2">
            <Segmented
              size="sm"
              label="Round"
              value={String(round)}
              onChange={(v) => {
                setPlaying(false);
                setRound(Number(v));
              }}
              options={[1, 2, 3, 4, 5].map((n) => ({ value: String(n), label: String(n) }))}
            />
            <button
              type="button"
              onClick={() => setPlaying((p) => !p)}
              className="rounded-full border border-stone-200 px-3 py-1 text-[12.5px] font-medium text-stone-600 hover:text-stone-900"
            >
              {playing ? "Pause" : "Play"}
            </button>
          </div>
        </div>
        <div className="relative h-[340px] sm:h-[400px]">
          <FoldMap blocks={split.blocks} round={round} />
          <div className="pointer-events-none absolute bottom-3 left-3 rounded-lg bg-white/95 px-3 py-2 text-[12px] shadow-sm ring-1 ring-stone-200">
            <div className="flex items-center gap-2">
              <span className="h-3 w-3 rounded-sm" style={{ background: SPLIT_COLORS.train, opacity: 0.7 }} /> Training blocks
            </div>
            <div className="mt-1 flex items-center gap-2">
              <span className="h-3 w-3 rounded-sm" style={{ background: SPLIT_COLORS.heldOut }} /> Held out this round
            </div>
          </div>
        </div>
      </Card>

      <Card className="overflow-hidden">
        <table className="w-full text-[13px]">
          <thead className="bg-stone-50 text-left text-[11.5px] uppercase tracking-wide text-stone-500">
            <tr>
              <th className="px-4 py-2 font-semibold">Group</th>
              <th className="px-2 py-2 text-right font-semibold">Blocks</th>
              <th className="px-2 py-2 text-right font-semibold">Homes</th>
              <th className="px-2 py-2 text-right font-semibold">Destroyed</th>
              <th className="px-4 py-2 text-right font-semibold">Share</th>
            </tr>
          </thead>
          <tbody className="tabular divide-y divide-stone-100">
            {split.folds.map((f) => (
              <tr
                key={f.fold}
                onClick={() => {
                  setPlaying(false);
                  setRound(f.fold);
                }}
                className={`cursor-pointer ${f.fold === round ? "bg-orange-50" : "hover:bg-stone-50"}`}
              >
                <td className="px-4 py-2 font-medium text-stone-900">
                  <span className="mr-2 inline-block h-2.5 w-2.5 rounded-sm align-middle" style={{ background: f.fold === round ? SPLIT_COLORS.heldOut : SPLIT_COLORS.train }} />
                  Palisades {f.fold}
                </td>
                <td className="px-2 py-2 text-right">{f.blocks}</td>
                <td className="px-2 py-2 text-right">{fmtInt(f.homes)}</td>
                <td className="px-2 py-2 text-right">{fmtInt(f.destroyed)}</td>
                <td className="px-4 py-2 text-right">{fmtPct(f.destroyed / Math.max(1, f.homes))}</td>
              </tr>
            ))}
            <tr className="bg-stone-50/60 font-semibold">
              <td className="px-4 py-2 text-stone-900">Palisades total</td>
              <td className="px-2 py-2 text-right">{totals.blocks}</td>
              <td className="px-2 py-2 text-right">{fmtInt(totals.homes)}</td>
              <td className="px-2 py-2 text-right">{fmtInt(totals.destroyed)}</td>
              <td className="px-4 py-2 text-right">{fmtPct(totals.destroyed / Math.max(1, totals.homes))}</td>
            </tr>
            {eatonData && (
              <tr>
                <td className="px-4 py-2 font-medium text-stone-900">
                  <span className="mr-2 inline-block h-2.5 w-2.5 rounded-full align-middle ring-2 ring-orange-400" />
                  Eaton (test)
                </td>
                <td className="px-2 py-2 text-right">{eatonData.blocks}</td>
                <td className="px-2 py-2 text-right">{fmtInt(eatonData.homes)}</td>
                <td className="px-2 py-2 text-right">{fmtInt(eatonData.destroyed)}</td>
                <td className="px-4 py-2 text-right">{fmtPct(eatonData.destroyed / Math.max(1, eatonData.homes))}</td>
              </tr>
            )}
          </tbody>
        </table>
        <div className="space-y-2 border-t border-stone-100 px-4 py-3 text-[12.5px] leading-snug text-stone-600">
          <p>
            <b className="font-semibold text-stone-900">This round:</b> train on {fmtInt(totals.homes - (held?.homes ?? 0))} homes in four groups, predict the{" "}
            {fmtInt(held?.homes ?? 0)} homes of group {round}.
          </p>
          <p>
            Homes are counted once; each home appears in up to {hours} hourly rows while it is still ahead of the fire. Blocks never
            change group between hours, so a home's own rows never sit on both sides of a split.
          </p>
          <p>
            <b className="font-semibold text-stone-900">Eaton</b> is a different fire 40 km east. Its registered test was scored once,
            after the protocol and models were frozen (commits 29738d6 and d5ac273); the new model's Eaton scores are an exploratory
            second look.
          </p>
        </div>
      </Card>
    </div>
  );
}

const DAMAGE_ORDER = ["Destroyed (>50%)", "Major (26-50%)", "Minor (10-25%)", "Affected (1-9%)", "No Damage"];

function DamageTable({ fire }: { fire: FireData }) {
  const data = fire.populations.dins;
  if (!data) return <Empty>{fire.name}: not built on this computer yet.</Empty>;
  const total = Object.values(data.damage).reduce((a, b) => a + b, 0);
  const rows = DAMAGE_ORDER.filter((k) => k in data.damage).map((k) => [k, data.damage[k]] as const);
  return (
    <Card className="overflow-hidden">
      <div className="border-b border-stone-100 px-4 py-2.5 text-[13px] font-semibold text-stone-900">{fire.name}: inspected homes</div>
      <table className="w-full text-[13px]">
        <thead className="text-left text-[11.5px] uppercase tracking-wide text-stone-500">
          <tr>
            <th className="px-4 py-2 font-semibold">CAL FIRE class</th>
            <th className="px-2 py-2 font-semibold">Label</th>
            <th className="px-2 py-2 text-right font-semibold">Homes</th>
            <th className="w-[34%] px-4 py-2 font-semibold">Share</th>
          </tr>
        </thead>
        <tbody className="tabular divide-y divide-stone-100">
          {rows.map(([name, count]) => {
            const destroyed = name.startsWith("Destroyed");
            return (
              <tr key={name}>
                <td className="px-4 py-2 text-stone-800">{name}</td>
                <td className="px-2 py-2">
                  <span className={`rounded px-1.5 py-0.5 text-[11.5px] font-semibold ${destroyed ? "bg-stone-900 text-white" : "bg-emerald-50 text-emerald-800"}`}>
                    {destroyed ? "1 destroyed" : "0 not destroyed"}
                  </span>
                </td>
                <td className="px-2 py-2 text-right">{fmtInt(count)}</td>
                <td className="px-4 py-2">
                  <div className="flex items-center gap-2">
                    <div className="h-2 flex-1 overflow-hidden rounded-full bg-stone-100">
                      <div className="h-full rounded-full bg-stone-500" style={{ width: `${(count / total) * 100}%` }} />
                    </div>
                    <span className="w-10 text-right text-[12px] text-stone-500">{fmtPct(count / total)}</span>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </Card>
  );
}

const GROUP_STYLE: Record<string, string> = {
  Building: "bg-stone-100 text-stone-700",
  Terrain: "bg-amber-50 text-amber-800",
  Vegetation: "bg-emerald-50 text-emerald-800",
  Greenery: "bg-lime-50 text-lime-800",
  "Fire now": "bg-orange-50 text-orange-800",
  Weather: "bg-sky-50 text-sky-800",
  Neighbours: "bg-violet-50 text-violet-800",
  "Fire shape": "bg-rose-50 text-rose-800",
};

type FeatureFilter = "all" | "previous" | "new";

function FeatureTable({ rows: all }: { rows: FeatureRow[] }) {
  const [filter, setFilter] = useState<FeatureFilter>("all");
  if (!all.length) return <Empty>Run Stage 3 to see the feature table.</Empty>;
  const added = all.filter((r) => r.new).length;
  const rows = all.filter((r) => filter === "all" || (filter === "new" ? r.new : !r.new));
  return (
    <Card className="overflow-hidden">
      {added > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-100 px-4 py-2.5">
          <Segmented
            size="sm"
            label="Which features"
            value={filter}
            onChange={setFilter}
            options={[
              { value: "all", label: `All ${all.length}` },
              { value: "previous", label: `Previous model (${all.length - added})` },
              { value: "new", label: `New (${added})` },
            ]}
          />
          <span className="text-[12px] text-stone-500">The new model uses all {all.length}.</span>
        </div>
      )}
      <div className="thin-scroll overflow-x-auto">
        <table className="w-full min-w-[820px] print:min-w-0 text-[13px]">
          <thead className="bg-stone-50 text-left text-[11.5px] uppercase tracking-wide text-stone-500">
            <tr>
              <th className="px-4 py-2 font-semibold">Feature</th>
              <th className="px-2 py-2 font-semibold">Group</th>
              <th className="px-2 py-2 font-semibold">Meaning</th>
              <th className="px-2 py-2 text-right font-semibold">Median, destroyed</th>
              <th className="px-2 py-2 text-right font-semibold">Median, survived</th>
              <th className="w-[200px] px-4 py-2 font-semibold">Separates on its own (AUC)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-stone-100">
            {rows.map((row) => (
              <tr key={row.name} className="align-top">
                <td className="px-4 py-2 font-mono text-[12px] text-stone-800">
                  {row.name}
                  {row.new && (
                    <span className="ml-1.5 rounded bg-warn-50 px-1 py-px align-[1px] font-sans text-[10.5px] font-semibold text-warn-700">New</span>
                  )}
                </td>
                <td className="px-2 py-2">
                  <span className={`whitespace-nowrap rounded px-1.5 py-0.5 text-[11.5px] font-medium ${GROUP_STYLE[row.group] ?? ""}`}>{row.group}</span>
                </td>
                <td className="px-2 py-2 text-stone-600">
                  {row.description} <span className="text-stone-400">({row.unit})</span>
                  {row.missing > 0.005 && <span className="ml-1 text-[11.5px] text-stone-400">· {fmtPct(row.missing)} missing</span>}
                </td>
                <td className="tabular px-2 py-2 text-right text-stone-800">{row.median_destroyed ?? "–"}</td>
                <td className="tabular px-2 py-2 text-right text-stone-800">{row.median_survived ?? "–"}</td>
                <td className="px-4 py-2">
                  <AucBar auc={row.auc} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex flex-wrap gap-x-4 gap-y-1 border-t border-stone-100 px-4 py-2.5 text-[12px] text-stone-500">
        <span className="flex items-center gap-1.5"><span className="h-2 w-3 rounded-sm bg-[#ec4647]" /> higher values in destroyed homes</span>
        <span className="flex items-center gap-1.5"><span className="h-2 w-3 rounded-sm bg-[#257de0]" /> lower values in destroyed homes</span>
        <span>Computed on Palisades rows of the scored hours. A feature can be weak alone and still help in combination.</span>
      </div>
    </Card>
  );
}

function AucBar({ auc }: { auc: number | null }) {
  if (auc == null) return <span className="text-stone-400">–</span>;
  const delta = auc - 0.5; // -0.5 .. 0.5
  const width = Math.min(50, Math.abs(delta) * 100);
  return (
    <div className="flex items-center gap-2">
      <div className="relative h-2 flex-1 rounded-full bg-stone-100" aria-hidden>
        <span className="absolute inset-y-[-2px] left-1/2 w-px bg-stone-400" />
        <span
          className="absolute inset-y-0 rounded-full"
          style={{
            background: delta >= 0 ? "#ec4647" : "#257de0",
            left: delta >= 0 ? "50%" : `${50 - width}%`,
            width: `${width}%`,
          }}
        />
      </div>
      <span className="tabular w-9 text-right text-[12px] text-stone-700">{auc.toFixed(2)}</span>
    </div>
  );
}

function HourTable({ rows }: { rows: DataSummary["hours"] }) {
  if (!rows.length) return <Empty>Run Stage 3 to see the hourly table.</Empty>;
  const hasNew = rows.some((r) => r.auc_new != null);
  return (
    <Card className="overflow-hidden">
      <div className="thin-scroll max-h-[440px] overflow-auto">
        <table className="w-full min-w-[640px] print:min-w-0 text-[13px]">
          <thead className="sticky top-0 bg-stone-50 text-left text-[11.5px] uppercase tracking-wide text-stone-500">
            <tr>
              <th className="px-4 py-2 font-semibold">Forecast (LA time)</th>
              <th className="px-2 py-2 text-right font-semibold">Homes ahead</th>
              <th className="px-2 py-2 text-right font-semibold">Later destroyed</th>
              <th className="px-2 py-2 font-semibold">Scored?</th>
              {hasNew && (
                <th className="px-2 py-2 text-right font-semibold">
                  <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: MODEL_COLORS.R4_lgbm }} />New model</span>
                </th>
              )}
              <th className="px-2 py-2 text-right font-semibold">
                <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: MODEL_COLORS.SD_hgb }} />{hasNew ? "Previous" : "Model AUC"}</span>
              </th>
              <th className="px-4 py-2 text-right font-semibold">
                <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: MODEL_COLORS.distance_rank }} />Distance AUC</span>
              </th>
            </tr>
          </thead>
          <tbody className="tabular divide-y divide-stone-100">
            {rows.map((row) => (
              <tr key={row.hour.utc} className={row.eligible ? "" : "text-stone-400"}>
                <td className="px-4 py-1.5">
                  {row.hour.day} · {row.hour.time}
                </td>
                <td className="px-2 py-1.5 text-right">{fmtInt(row.ahead)}</td>
                <td className="px-2 py-1.5 text-right">{fmtInt(row.destroyed)}</td>
                <td className="px-2 py-1.5">
                  {row.eligible ? (
                    <span className="rounded bg-emerald-50 px-1.5 py-0.5 text-[11.5px] font-medium text-emerald-800">yes</span>
                  ) : (
                    <span className="text-[11.5px]">too few to score</span>
                  )}
                </td>
                {hasNew && <td className="px-2 py-1.5 text-right font-medium text-stone-900">{fmtAuc(row.auc_new)}</td>}
                <td className="px-2 py-1.5 text-right">{fmtAuc(row.auc_model)}</td>
                <td className="px-4 py-1.5 text-right">{fmtAuc(row.auc_distance)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

function SampleTable({ sample }: { sample: DataSummary["sample"] }) {
  if (!sample.rows.length) return <Empty>Run Stage 3 to see example rows.</Empty>;
  return (
    <Card className="overflow-hidden">
      <div className="thin-scroll overflow-x-auto">
        <table className="text-[12px]">
          <thead className="bg-stone-50 text-left text-[11px] text-stone-500">
            <tr>
              <th className="sticky left-0 z-[1] bg-stone-50 px-3 py-2 font-semibold">Forecast hour</th>
              {sample.columns.map((c) => (
                <th key={c} className="whitespace-nowrap px-2 py-2 text-right font-mono font-medium">
                  {c}
                </th>
              ))}
              <th className="whitespace-nowrap px-2 py-2 text-right font-semibold">{sample.score_model === "R4_lgbm" ? "New model score" : "Model score"}</th>
              <th className="whitespace-nowrap px-3 py-2 font-semibold">Destroyed (answer)</th>
            </tr>
          </thead>
          <tbody className="tabular divide-y divide-stone-100">
            {sample.rows.map((row, i) => (
              <tr key={i}>
                <td className="sticky left-0 z-[1] whitespace-nowrap bg-white px-3 py-1.5 text-stone-700">{row.hour}</td>
                {row.values.map((v, j) => (
                  <td key={j} className="whitespace-nowrap px-2 py-1.5 text-right text-stone-700">
                    {v ?? "–"}
                  </td>
                ))}
                <td className="px-2 py-1.5 text-right font-semibold text-stone-900">{row.score ?? "–"}</td>
                <td className="px-3 py-1.5">
                  <span className={`rounded px-1.5 py-0.5 text-[11px] font-semibold ${row.destroyed ? "bg-stone-900 text-white" : "bg-emerald-50 text-emerald-800"}`}>
                    {row.destroyed ? "1" : "0"}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="border-t border-stone-100 px-4 py-2.5 text-[12px] text-stone-500">
        The score is the out-of-fold output of the {sample.score_model === "R4_lgbm" ? "new" : ""} warning model (higher = riskier).
        The app ranks homes by it rather than reading it as a probability.
      </div>
    </Card>
  );
}

function Gallery({ items, demo }: { items: GalleryItem[]; demo: boolean }) {
  if (demo || !items.length) return <Empty>Photos appear here with the real data (the demo has no real homes).</Empty>;
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {items.map((item) => (
        <Card key={`${item.fire}-${item.index}`} className="overflow-hidden">
          <div className="grid grid-cols-2 gap-px bg-stone-200">
            <GalleryPhoto src={`/api/photo/${item.fire}/${item.population}/${item.index}/before`} label="Before · May 2024" />
            <GalleryPhoto src={`/api/photo/${item.fire}/${item.population}/${item.index}/after`} label="After · 28 Jan 2025" />
          </div>
          <div className="flex items-center justify-between px-3 py-2 text-[12.5px]">
            <span className="text-stone-600">{item.name} · inspected home</span>
            <span className={`rounded px-1.5 py-0.5 text-[11.5px] font-semibold ${item.destroyed ? "bg-stone-900 text-white" : "bg-emerald-50 text-emerald-800"}`}>
              {item.destroyed ? "Destroyed" : "Not destroyed"}
            </span>
          </div>
        </Card>
      ))}
    </div>
  );
}

function GalleryPhoto({ src, label }: { src: string; label: string }) {
  const [state, setState] = useState<"loading" | "ok" | "missing">("loading");
  return (
    <figure className="relative aspect-square bg-stone-100">
      {state !== "missing" && (
        <img
          src={src}
          alt={label}
          loading="lazy"
          onLoad={() => setState("ok")}
          onError={() => setState("missing")}
          className={`h-full w-full object-cover ${state === "ok" ? "" : "opacity-0"}`}
        />
      )}
      {state === "loading" && <span className="absolute inset-0 animate-pulse bg-stone-200/70" />}
      {state === "missing" && <span className="absolute inset-0 flex items-center justify-center text-[11px] text-stone-400">No photo</span>}
      <figcaption className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/60 to-transparent px-2 pb-1 pt-4 text-[11px] font-medium text-white">
        {label}
      </figcaption>
      {state === "ok" && (
        <span className="pointer-events-none absolute left-1/2 top-1/2 h-6 w-6 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white/90 shadow" />
      )}
    </figure>
  );
}

function SourcesTable({ rows }: { rows: DataSummary["sources"] }) {
  return (
    <Card className="overflow-hidden">
      <div className="thin-scroll overflow-x-auto">
        <table className="w-full min-w-[860px] print:min-w-0 text-[13px]">
          <thead className="bg-stone-50 text-left text-[11.5px] uppercase tracking-wide text-stone-500">
            <tr>
              <th className="px-4 py-2 font-semibold">Source</th>
              <th className="px-2 py-2 font-semibold">What</th>
              <th className="px-2 py-2 font-semibold">Detail</th>
              <th className="px-2 py-2 font-semibold">When</th>
              <th className="px-2 py-2 font-semibold">Used for</th>
              <th className="px-4 py-2 font-semibold">Terms</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-stone-100 align-top">
            {rows.map((row) => (
              <tr key={row.name}>
                <td className="px-4 py-2">
                  <div className="font-medium text-stone-900">{row.name}</div>
                  <div className="text-[12px] text-stone-500">{row.provider}</div>
                </td>
                <td className="px-2 py-2 text-stone-600">{row.what}</td>
                <td className="px-2 py-2 text-stone-600">{row.resolution}</td>
                <td className="px-2 py-2 text-stone-600">{row.time}</td>
                <td className="px-2 py-2 text-stone-600">{row.use}</td>
                <td className="px-4 py-2 text-[12px] text-stone-500">{row.license}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

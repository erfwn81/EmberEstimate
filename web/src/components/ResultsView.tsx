import { useEffect, useState } from "react";

import { api } from "../api";
import { MODEL_COLORS, MODEL_DETAIL, MODEL_SHORT } from "../colors";
import { fmtAuc, fmtInt, fmtPct } from "../lib/format";
import type { PopulationKey, PopulationResult, Results } from "../types";
import { AucChart } from "./AucChart";
import { Card, Segmented, Spinner } from "./Controls";
import { LockIcon } from "./Icons";
import { MultiFireResults } from "./MultiFireResults";
import { Revision7Results } from "./Revision7Results";

const ORDER = ["SD_hgb", "S_hgb", "distance_rank"];
const POPULATIONS = [
  { value: "dins" as const, label: "Inspected homes" },
  { value: "regional" as const, label: "All homes in the area" },
];

export function ResultsView() {
  const [results, setResults] = useState<Results | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [population, setPopulation] = useState<PopulationKey>("dins");

  useEffect(() => {
    api.results().then((r) => {
      setResults(r);
      // The multi-fire study's primary population is all homes in the area.
      if (r.multifire || r.revision7) setPopulation("regional");
    }, (reason: Error) => setError(reason.message));
  }, []);

  if (error) return <p className="p-8 text-center text-sm text-stone-600">Could not load results: {error}</p>;
  if (!results) return <Spinner label="Loading results…" />;

  const palisades = results.palisades[population];
  const eaton = results.eaton?.[population] ?? null;

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-5xl px-4 pb-16 pt-8 sm:px-6 sm:pt-12">
        {results.demo && (
          <div className="mb-6 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-[13px] text-amber-900">
            These numbers come from made-up demo data, not from the research results.
          </div>
        )}

        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div className="max-w-2xl">
            <h1 className="text-2xl font-semibold tracking-tight text-stone-900 sm:text-[28px]">How good were the warnings?</h1>
            <p className="mt-2 text-[15px] leading-relaxed text-stone-600">
              Every hour, each method ranked the homes still ahead of the fire from most to least at risk. Here that
              ranking is checked against the damage CAL FIRE inspectors recorded afterwards.
            </p>
          </div>
          <Segmented value={population} onChange={setPopulation} options={POPULATIONS} label="Homes" size="sm" />
        </div>

        {results.revision7 && <Revision7Results r7={results.revision7} population={population} />}

        {results.multifire && (
          <MultiFireResults multi={results.multifire} population={population} lastRound={Boolean(results.revision7)} />
        )}

        {results.multifire && (
          <div className="mt-14 border-t border-stone-200 pt-8">
            <h2 className="text-lg font-semibold text-stone-900">The first study: Palisades and Eaton only</h2>
            <p className="mt-1 max-w-2xl text-[13.5px] text-stone-600">
              Before more fires were added, the warning model was trained on Palisades alone and tested once on Eaton.
              Those results are kept here unchanged.
            </p>
          </div>
        )}

        <Section title="Palisades fire" tag="Development fire" subtitle={summaryLine(palisades)}>
          {palisades ? <FireResult result={palisades} /> : <Missing what="Palisades results" />}
        </Section>

        <Section title="Eaton fire" tag="Held-out test fire" subtitle={eaton ? summaryLine(eaton) : undefined}>
          {eaton ? (
            <>
              {results.eaton?.primary && <PrimaryBanner primary={results.eaton.primary} />}
              <FireResult result={eaton} />
            </>
          ) : (
            <Card className="flex items-start gap-4 p-5">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-stone-100 text-stone-500">
                <LockIcon width={18} height={18} />
              </span>
              <div className="text-sm leading-relaxed text-stone-600">
                <div className="font-medium text-stone-900">Not scored on this computer</div>
                Eaton is kept aside to test the method honestly. It is scored once, on the main research computer,
                under the protocol registered before testing. Its results appear here after they are copied over.
              </div>
            </Card>
          )}
        </Section>

        <Section title="How to read these numbers">
          <div className="grid gap-4 sm:grid-cols-2">
            <Card className="p-5 text-sm leading-relaxed text-stone-600">
              <div className="font-medium text-stone-900">Ranking score (AUC)</div>
              Pick one destroyed home and one home that survived. The AUC is the chance the method ranked the destroyed
              one as riskier. <b className="font-medium text-stone-800">0.5</b> is a coin flip;{" "}
              <b className="font-medium text-stone-800">1.0</b> is perfect.
            </Card>
            <Card className="p-5 text-sm leading-relaxed text-stone-600">
              <div className="font-medium text-stone-900">Caught by the top 10%</div>
              If crews could check only the riskiest 10% of homes on the list, this is the share of the homes later
              destroyed that they would have covered. Higher is better; a random list catches about 10%.
            </Card>
          </div>
          {results.replication && (
            <p className="mt-4 text-[13px] text-stone-500">
              Sanity check: our static model reproduces the published Palisades result (AUC{" "}
              {fmtAuc(results.replication.ours)} against {fmtAuc(results.replication.published)} published).
            </p>
          )}
        </Section>
      </div>
    </div>
  );
}

function summaryLine(result: PopulationResult | null): string | undefined {
  if (!result) return undefined;
  const homes = result.buildings != null ? `${fmtInt(result.buildings)} homes` : "Homes";
  return `${homes} · averaged over ${result.hours_scored} forecast hours`;
}

function Section({ title, tag, subtitle, children }: { title: string; tag?: string; subtitle?: string; children: React.ReactNode }) {
  return (
    <section className="mt-12">
      <div className="mb-4 flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <h2 className="text-lg font-semibold text-stone-900">{title}</h2>
        {tag && <span className="rounded-full bg-stone-100 px-2 py-0.5 text-[11px] font-medium text-stone-600">{tag}</span>}
        {subtitle && <span className="text-[13px] text-stone-500">{subtitle}</span>}
      </div>
      {children}
    </section>
  );
}

function FireResult({ result }: { result: PopulationResult }) {
  const [table, setTable] = useState(false);
  const keys = ORDER.filter((k) => result.models[k]);
  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-3">
        {keys.map((k) => (
          <ModelCard key={k} column={k} result={result} highlight={k === "SD_hgb"} />
        ))}
      </div>
      <Card className="p-5">
        <div className="mb-3 flex items-center justify-between gap-3">
          <div>
            <div className="text-sm font-medium text-stone-900">Hour by hour</div>
            <div className="text-[13px] text-stone-500">Ranking score (AUC) at each forecast hour, Los Angeles time</div>
          </div>
          <button type="button" onClick={() => setTable((t) => !t)}
                  className="rounded-full px-3 py-1 text-[13px] font-medium text-stone-600 hover:bg-stone-100">
            {table ? "Show chart" : "Show table"}
          </button>
        </div>
        {table ? <HourTable result={result} keys={keys} /> : <AucChart models={result.models} order={keys} />}
      </Card>
    </div>
  );
}

function ModelCard({ column, result, highlight }: { column: string; result: PopulationResult; highlight: boolean }) {
  const model = result.models[column];
  const auc = model.auc ?? 0.5;
  const share = Math.max(0, Math.min(1, (auc - 0.5) / 0.5));
  return (
    <Card className={`p-5 ${highlight ? "ring-2 ring-warn-500/30" : ""}`}>
      <div className="flex items-center gap-2 text-[13px] font-medium text-stone-700">
        <span className="h-2.5 w-2.5 rounded-full" style={{ background: MODEL_COLORS[column] }} />
        {MODEL_SHORT[column]}
      </div>
      <div className="mt-0.5 text-[12px] text-stone-500">{MODEL_DETAIL[column] ?? model.label}</div>
      <div className="mt-4 flex items-baseline gap-2">
        <span className="tabular text-4xl font-semibold tracking-tight text-stone-900">{fmtAuc(model.auc)}</span>
        <span className="text-[13px] text-stone-500">ranking score</span>
      </div>
      <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-stone-100" aria-hidden="true">
        <div className="h-full rounded-full" style={{ width: `${share * 100}%`, background: MODEL_COLORS[column] }} />
      </div>
      <div className="mt-1 flex justify-between text-[11px] text-stone-400">
        <span>coin flip</span>
        <span>perfect</span>
      </div>
      <div className="mt-4 border-t border-stone-100 pt-3 text-[13px] text-stone-600">
        Top 10% caught <b className="font-semibold text-stone-900">{fmtPct(model.recall10)}</b> of destroyed homes
      </div>
    </Card>
  );
}

function HourTable({ result, keys }: { result: PopulationResult; keys: string[] }) {
  const fmt = new Intl.DateTimeFormat("en-US", { timeZone: "America/Los_Angeles", weekday: "short", hour: "numeric" });
  const rows = result.models[keys[0]].per_hour;
  return (
    <div className="max-h-80 overflow-auto">
      <table className="w-full text-left text-[13px]">
        <thead className="sticky top-0 bg-white text-stone-500">
          <tr>
            <th className="py-2 pr-4 font-medium">Hour</th>
            {keys.map((k) => <th key={k} className="py-2 pr-4 text-right font-medium">{MODEL_SHORT[k]}</th>)}
          </tr>
        </thead>
        <tbody className="tabular text-stone-800">
          {rows.map((row, i) => (
            <tr key={row.utc} className="border-t border-stone-100">
              <td className="py-1.5 pr-4 text-stone-600">{fmt.format(new Date(row.utc))}</td>
              {keys.map((k) => <td key={k} className="py-1.5 pr-4 text-right">{fmtAuc(result.models[k].per_hour[i]?.auc)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function PrimaryBanner({ primary }: { primary: NonNullable<NonNullable<Results["eaton"]>["primary"]> }) {
  const diff = primary.difference;
  const ci = primary.ci95;
  return (
    <Card className="mb-4 p-5">
      <div className="text-sm font-medium text-stone-900">Registered test: does live fire data help?</div>
      <div className="mt-1 text-sm text-stone-600">
        Logistic model with fire and wind data minus the same model with buildings only, inspected homes not yet
        reached. Difference in ranking score:{" "}
        <b className="tabular font-semibold text-stone-900">{diff == null ? "–" : `${diff >= 0 ? "+" : ""}${diff.toFixed(3)}`}</b>
        {ci && <span className="tabular"> (95% interval {ci[0].toFixed(3)} to {ci[1].toFixed(3)})</span>}.{" "}
        {primary.supported == null ? null : primary.supported ? (
          <span className="font-medium text-emerald-700">The registered hypothesis is supported.</span>
        ) : (
          <span className="font-medium text-stone-900">The registered hypothesis is not supported.</span>
        )}
      </div>
    </Card>
  );
}

function Missing({ what }: { what: string }) {
  return (
    <Card className="p-5 text-sm text-stone-600">
      {what} are not on this computer yet. Run the forecasting pipeline (scripts/active_fire) to create them.
    </Card>
  );
}

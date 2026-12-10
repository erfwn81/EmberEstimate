import { useEffect, useState } from "react";

import { api } from "../api";
import { MODEL_COLORS, MODEL_DETAIL, MODEL_SHORT } from "../colors";
import { fmtAuc, fmtDiff, fmtInt, fmtPct } from "../lib/format";
import type { Difference, ParkPopulation, PopulationKey, PopulationResult, R4Result, Results } from "../types";
import { AucChart } from "./AucChart";
import { Card, CsvButton, Segmented, Spinner } from "./Controls";
import { LockIcon } from "./Icons";

const ORDER = ["R4_lgbm", "SD_hgb", "S_hgb", "distance_rank"];
const POPULATIONS = [
  { value: "dins" as const, label: "Inspected homes" },
  { value: "regional" as const, label: "All homes in the area" },
];

export function ResultsView() {
  const [results, setResults] = useState<Results | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [population, setPopulation] = useState<PopulationKey>("dins");

  useEffect(() => {
    api.results().then(setResults, (reason: Error) => setError(reason.message));
  }, []);

  if (error) return <p className="p-8 text-center text-sm text-stone-600">Could not load results: {error}</p>;
  if (!results) return <Spinner label="Loading results…" />;

  const r4 = results.r4?.[population] ?? null;
  // The revision-4 report carries the revision-3 scores too, so it replaces them when present.
  const palisades = r4?.palisades ?? results.palisades[population];
  const eaton = results.eaton?.[population] ?? null;
  const registered = population === "dins";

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

        <AtAGlance
          population={population}
          rows={[
            { label: "Palisades", tag: "development", diff: r4?.primary ?? null, scores: pair(r4?.palisades) },
            { label: "Eaton", tag: "second look", diff: r4?.eaton_primary ?? null, scores: pair(r4?.eaton) },
            {
              label: "Park",
              tag: "clean test",
              diff: results.park?.[population]?.primary ?? null,
              scores: pair(results.park?.[population]?.summary),
            },
          ]}
        />

        <Section title="Palisades fire" tag="Development fire" subtitle={summaryLine(palisades)}>
          {palisades ? (
            <div className="space-y-4">
              {r4?.primary && (
                <Headline
                  diff={r4.primary}
                  vsDistance={r4.vs_distance ?? null}
                  result={palisades}
                  title={registered ? "Registered test: does the new model rank homes better?" : "Secondary check: all homes in the area"}
                  note={
                    registered
                      ? "Registered on 9 Dec 2026, before the new data or model existed: the new model counts as better only if the lower end of the 95% interval is above zero."
                      : "The registered test uses inspected homes; this population is a secondary check."
                  }
                />
              )}
              <FireResult result={palisades} name={`palisades_${population}`} />
              {r4 && <R4Details r4={r4} />}
            </div>
          ) : (
            <Missing what="Palisades results" />
          )}
        </Section>

        <Section title="Eaton fire" tag="Held-out test fire" subtitle={eaton ? summaryLine(eaton) : r4?.eaton ? summaryLine(r4.eaton) : undefined}>
          <div className="space-y-4">
            {eaton && (
              <>
                {results.eaton?.primary && <PrimaryBanner primary={results.eaton.primary} />}
                <FireResult result={eaton} name={`eaton_${population}`} />
              </>
            )}
            {r4?.eaton && (
              <>
                <Card className="border-amber-200 bg-amber-50/60 p-5 text-sm leading-relaxed text-stone-700">
                  <div className="font-medium text-stone-900">Second look with the new model (exploratory)</div>
                  The new model was tuned and trained on all of Palisades, then run once on Eaton. Eaton was already used
                  for the registered revision-3 test, so this is a second look rather than a clean test.
                  {r4.eaton_primary && (
                    <>
                      {" "}New model minus previous model:{" "}
                      <b className="tabular font-semibold text-stone-900">{fmtDiff(r4.eaton_primary.difference)}</b>{" "}
                      <span className="tabular">
                        (95% interval {fmtDiff(r4.eaton_primary.ci95[0])} to {fmtDiff(r4.eaton_primary.ci95[1])})
                      </span>
                      .
                    </>
                  )}
                  {r4.eaton_vs_distance && (
                    <>
                      {" "}New model minus distance:{" "}
                      <b className="tabular font-semibold text-stone-900">{fmtDiff(r4.eaton_vs_distance.difference)}</b>{" "}
                      <span className="tabular">
                        (95% interval {fmtDiff(r4.eaton_vs_distance.ci95[0])} to {fmtDiff(r4.eaton_vs_distance.ci95[1])})
                      </span>
                      .
                    </>
                  )}
                </Card>
                <FireResult result={r4.eaton} name={`eaton_second_look_${population}`} />
              </>
            )}
            {!eaton && !r4?.eaton && (
              <Card className="flex items-start gap-4 p-5">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-stone-100 text-stone-500">
                  <LockIcon width={18} height={18} />
                </span>
                <div className="text-sm leading-relaxed text-stone-600">
                  <div className="font-medium text-stone-900">Not scored on this computer</div>
                  Eaton is kept aside to test the method honestly. Its results appear here after the scoring run.
                </div>
              </Card>
            )}
          </div>
        </Section>

        {results.park && (
          <Section
            title="Park fire (2024)"
            tag="Clean third-fire test"
            subtitle={results.park[population]?.summary ? summaryLine(results.park[population]!.summary) : undefined}
          >
            <ParkSection park={results.park[population] ?? null} registered={registered} />
          </Section>
        )}

        {r4?.reverse && (
          <Section title="The other way round" tag="Exploratory" subtitle="Trained on Eaton, scored on Palisades">
            <p className="mb-4 max-w-2xl text-sm leading-relaxed text-stone-600">
              Swapping the fires checks whether what the model learns carries over between two very different places:
              coastal canyons in the Palisades, foothill suburbs in Altadena.
            </p>
            <ModelCards result={r4.reverse} />
          </Section>
        )}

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
            <Card className="p-5 text-sm leading-relaxed text-stone-600">
              <div className="font-medium text-stone-900">Out-of-fold</div>
              Palisades scores are always made by a model that never saw that neighbourhood: the area is cut into
              937.5 m blocks, and each block is scored by a model trained on the other blocks (see the Data page).
            </Card>
            <Card className="p-5 text-sm leading-relaxed text-stone-600">
              <div className="font-medium text-stone-900">95% interval</div>
              Neighbourhoods are resampled 1,000 times. If the whole interval of a difference sits above zero, the
              improvement is unlikely to be luck.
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

/** The registered comparison as a headline: new vs previous model with the interval drawn. */
function Headline({ diff, vsDistance, result, title, note }: {
  diff: Difference; vsDistance: Difference | null; result: PopulationResult; title: string; note: string;
}) {
  const fresh = result.models.R4_lgbm?.auc ?? null;
  const previous = result.models.SD_hgb?.auc ?? null;
  // Interval strip from -0.1 to +0.1 (clamped), zero in the middle.
  const span = 0.1;
  const pos = (v: number) => `${((Math.max(-span, Math.min(span, v)) + span) / (2 * span)) * 100}%`;
  return (
    <Card className="p-5 sm:p-6">
      <div className="text-sm font-medium text-stone-900">{title}</div>
      <div className="mt-4 grid gap-6 sm:grid-cols-[auto_1fr] sm:items-center">
        <div className="flex flex-wrap items-end gap-x-5 gap-y-3 sm:gap-6">
          <Stat label="New model" value={fmtAuc(fresh)} color={MODEL_COLORS.R4_lgbm} />
          <Stat label="Previous model" value={fmtAuc(previous)} color={MODEL_COLORS.SD_hgb} />
          <div>
            <div className="text-[12px] text-stone-500">Difference</div>
            <div className="tabular text-3xl font-semibold tracking-tight text-stone-900">{fmtDiff(diff.difference)}</div>
          </div>
        </div>
        <div>
          <div className="relative h-10" aria-label={`95% interval ${fmtDiff(diff.ci95[0])} to ${fmtDiff(diff.ci95[1])}`} role="img">
            <div className="absolute inset-x-0 top-1/2 h-px bg-stone-200" />
            <div className="absolute top-1 bottom-1 w-px bg-stone-400" style={{ left: pos(0) }} />
            <div
              className="absolute top-1/2 h-2 -translate-y-1/2 rounded-full"
              style={{ left: pos(diff.ci95[0]), width: `calc(${pos(diff.ci95[1])} - ${pos(diff.ci95[0])})`, background: MODEL_COLORS.R4_lgbm, opacity: 0.35 }}
            />
            <div
              className="absolute top-1/2 h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white"
              style={{ left: pos(diff.difference), background: MODEL_COLORS.R4_lgbm }}
            />
          </div>
          <div className="flex justify-between text-[11px] text-stone-400">
            <span>previous better</span>
            <span>no difference</span>
            <span>new better</span>
          </div>
        </div>
      </div>
      <p className="mt-4 text-[13px] leading-relaxed text-stone-600">
        95% interval <span className="tabular font-medium text-stone-800">{fmtDiff(diff.ci95[0])} to {fmtDiff(diff.ci95[1])}</span>
        {diff.share_above_zero != null && <>; the new model came out ahead in {fmtPct(diff.share_above_zero)} of resamples</>}.{" "}
        {diff.supported ? (
          <b className="font-semibold text-emerald-700">Supported: the improvement is unlikely to be luck.</b>
        ) : (
          <b className="font-semibold text-stone-900">Not supported: the interval still includes zero.</b>
        )}{" "}
        <span className="text-stone-500">{note}</span>
      </p>
      {vsDistance && (
        <div className="mt-4 flex items-start gap-2.5 border-t border-stone-100 pt-4 text-[13px] leading-relaxed text-stone-600">
          <span className="mt-1.5 h-2 w-2 shrink-0 rounded-full" style={{ background: MODEL_COLORS.distance_rank }} />
          <p>
            Against plain distance to the fire (also registered): new model{" "}
            <b className="tabular font-semibold text-stone-900">{fmtDiff(vsDistance.difference)}</b>{" "}
            <span className="tabular">(95% interval {fmtDiff(vsDistance.ci95[0])} to {fmtDiff(vsDistance.ci95[1])})</span>.{" "}
            {vsDistance.supported ? (
              <b className="font-semibold text-emerald-700">Supported: it clearly beats warning the closest homes first.</b>
            ) : vsDistance.ci95[1] < 0 ? (
              <b className="font-semibold text-rose-700">Clearly worse: warning the closest homes first did better.</b>
            ) : (
              <b className="font-semibold text-stone-900">Not supported: no clear gain over distance alone.</b>
            )}
          </p>
        </div>
      )}
    </Card>
  );
}

function Stat({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div>
      <div className="flex items-center gap-1.5 whitespace-nowrap text-[12px] text-stone-500">
        <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: color }} />
        {label}
      </div>
      <div className="tabular text-3xl font-semibold tracking-tight text-stone-900">{value}</div>
    </div>
  );
}

function ModelCards({ result }: { result: PopulationResult }) {
  const keys = ORDER.filter((k) => result.models[k]);
  const best = keys.includes("R4_lgbm") ? "R4_lgbm" : "SD_hgb";
  return (
    <div className={`grid gap-4 sm:grid-cols-2 ${keys.length >= 4 ? "lg:grid-cols-4" : "lg:grid-cols-3"}`}>
      {keys.map((k) => (
        <ModelCard key={k} column={k} result={result} highlight={k === best} />
      ))}
    </div>
  );
}

function FireResult({ result, name }: { result: PopulationResult; name: string }) {
  const [table, setTable] = useState(false);
  const keys = ORDER.filter((k) => result.models[k]);
  const csv = () => ({
    header: ["forecast_utc", ...keys.map((k) => `auc_${k}`)],
    rows: (result.models[keys[0]]?.per_hour ?? []).map((row, i) => [
      row.utc,
      ...keys.map((k) => result.models[k].per_hour[i]?.auc?.toFixed(4)),
    ]),
  });
  return (
    <div className="space-y-4">
      <ModelCards result={result} />
      <Card className="p-5">
        <div className="mb-3 flex items-center justify-between gap-3">
          <div>
            <div className="text-sm font-medium text-stone-900">Hour by hour</div>
            <div className="text-[13px] text-stone-500">Ranking score (AUC) at each forecast hour, Los Angeles time</div>
          </div>
          <div className="flex items-center gap-2">
            <button type="button" onClick={() => setTable((t) => !t)}
                    className="rounded-full px-3 py-1 text-[13px] font-medium text-stone-600 hover:bg-stone-100">
              {table ? "Show chart" : "Show table"}
            </button>
            <CsvButton filename={`${name}_auc_by_hour.csv`} table={csv} />
          </div>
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
      <div className="mt-0.5 min-h-[32px] text-[12px] leading-snug text-stone-500">{MODEL_DETAIL[column] ?? model.label}</div>
      <div className="mt-3 flex items-baseline gap-2">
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
      {model.auc != null && model.auc < 0.5 && (
        <div className="mt-2 text-[12px] font-medium leading-snug text-rose-700">
          Below a coin flip: it put homes that survived ahead of homes that were lost.
        </div>
      )}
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

/** Where the improvement came from (ablation) and how the new model was tuned. */
function R4Details({ r4 }: { r4: R4Result }) {
  const ablation = r4.ablation;
  const fresh = r4.palisades?.models.R4_lgbm?.auc ?? null;
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {ablation && (
        <Card className="p-5">
          <div className="text-sm font-medium text-stone-900">Where the gain comes from</div>
          <p className="mt-1 text-[13px] leading-snug text-stone-500">
            Same learner and settings as the previous model, adding the new data first, then tuning.
          </p>
          <ol className="mt-4 space-y-3">
            <Step label="Previous model" value={ablation.previous} base={ablation.previous} />
            <Step label="+ all new data, same settings" value={ablation.all} base={ablation.previous} />
            <Step label="+ tuned boosting (new model)" value={fresh} base={ablation.previous} strong />
          </ol>
          <table className="mt-5 w-full text-left text-[13px]">
            <thead className="text-stone-500">
              <tr>
                <th className="pb-2 font-medium">New data group</th>
                <th className="pb-2 text-right font-medium">Score without it</th>
                <th className="pb-2 text-right font-medium">Its effect</th>
              </tr>
            </thead>
            <tbody className="tabular text-stone-800">
              {ablation.rows.map((row) => (
                <tr key={row.family} className="border-t border-stone-100">
                  <td className="py-1.5 pr-3 text-stone-700">{row.label}</td>
                  <td className="py-1.5 text-right">{row.without == null ? "–" : row.without.toFixed(3)}</td>
                  <td className="py-1.5 text-right">{fmtDiff(row.gain)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-2 text-[11.5px] leading-snug text-stone-400">
            Effect = score with all new data minus the score without that group (positive = the group helps).
          </p>
        </Card>
      )}
      {r4.tuned.length > 0 && (
        <Card className="p-5">
          <div className="text-sm font-medium text-stone-900">How the new model was tuned</div>
          <p className="mt-1 text-[13px] leading-snug text-stone-500">
            For each of the 5 rounds, 25 settings were tried using only that round's training blocks (split again
            3 ways), so the held-out blocks never influenced the choice.
          </p>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[440px] print:min-w-0 text-left text-[12.5px]">
              <thead className="text-stone-500">
                <tr>
                  <th className="pb-2 font-medium">Round</th>
                  <th className="pb-2 text-right font-medium" title="Mean per-hour AUC on the inner validation blocks">Inner score</th>
                  <th className="pb-2 text-right font-medium">Leaves</th>
                  <th className="pb-2 text-right font-medium">Rate</th>
                  <th className="pb-2 text-right font-medium">Trees</th>
                  <th className="pb-2 text-right font-medium" title="Minimum homes per leaf">Min leaf</th>
                  <th className="pb-2 text-right font-medium" title="Row and column sampling">Sampling</th>
                </tr>
              </thead>
              <tbody className="tabular text-stone-800">
                {r4.tuned.map((row) => (
                  <tr key={row.fold} className="border-t border-stone-100">
                    <td className="py-1.5">{row.fold}</td>
                    <td className="py-1.5 text-right">{row.inner_score.toFixed(3)}</td>
                    <td className="py-1.5 text-right">{row.num_leaves}</td>
                    <td className="py-1.5 text-right">{row.learning_rate.toFixed(3)}</td>
                    <td className="py-1.5 text-right">{row.n_estimators}</td>
                    <td className="py-1.5 text-right">{row.min_child_samples}</td>
                    <td className="py-1.5 text-right">
                      {fmtPct(row.subsample)} / {fmtPct(row.colsample_bytree)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}

function Step({ label, value, base, strong }: { label: string; value: number | null; base: number | null; strong?: boolean }) {
  const share = value == null ? 0 : Math.max(0, Math.min(1, (value - 0.5) / 0.5));
  return (
    <li>
      <div className="flex items-baseline justify-between text-[13px]">
        <span className={strong ? "font-semibold text-stone-900" : "text-stone-600"}>{label}</span>
        <span className="tabular">
          <b className="font-semibold text-stone-900">{value == null ? "–" : value.toFixed(3)}</b>
          {value != null && base != null && value !== base && (
            <span className="ml-1.5 text-stone-500">{fmtDiff(value - base)}</span>
          )}
        </span>
      </div>
      <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-stone-100" aria-hidden="true">
        <div className="h-full rounded-full" style={{ width: `${share * 100}%`, background: strong ? MODEL_COLORS.R4_lgbm : "#a8a29e" }} />
      </div>
    </li>
  );
}

/** Forest plot: new model minus previous model (mean AUC) with its 95% interval, per fire. */
/** New-model and previous-model mean AUC of one result, for the at-a-glance rows. */
function pair(result: PopulationResult | null | undefined): [number | null, number | null] | undefined {
  if (!result) return undefined;
  return [result.models.R4_lgbm?.auc ?? null, result.models.SD_hgb?.auc ?? null];
}

function AtAGlance({ rows, population }: {
  rows: { label: string; tag: string; diff: Difference | null; scores?: [number | null, number | null] }[];
  population: PopulationKey;
}) {
  const shown = rows.filter((r) => r.diff);
  if (shown.length < 2) return null;
  const extent = Math.max(0.1, ...shown.flatMap((r) => r.diff!.ci95.map((v) => Math.abs(v))));
  const span = Math.ceil(extent * 20) / 20; // round up to 0.05
  const pos = (v: number) => `${((Math.max(-span, Math.min(span, v)) + span) / (2 * span)) * 100}%`;
  const ticks = [-span, -span / 2, 0, span / 2, span];
  return (
    <Card className="mt-8 p-5 sm:p-6">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div className="text-sm font-medium text-stone-900">At a glance: new model minus previous model</div>
        <div className="text-[12px] text-stone-500">
          {population === "dins" ? "Inspected homes" : "All homes in the area"} · mean ranking score (AUC), 95% interval
        </div>
      </div>
      <div className="mt-4 space-y-1">
        {shown.map((row) => {
          const d = row.diff!;
          return (
            <div key={row.label} className="grid grid-cols-[7.5rem_1fr_4.5rem] items-center gap-3 sm:grid-cols-[11rem_1fr_6rem]">
              <div className="min-w-0">
                <div className="text-[13px] font-medium text-stone-900">{row.label}</div>
                <div className="truncate text-[11px] text-stone-500">{row.tag}</div>
              </div>
              <div
                className="relative h-9"
                role="img"
                aria-label={`${row.label}: ${fmtDiff(d.difference)}, 95% interval ${fmtDiff(d.ci95[0])} to ${fmtDiff(d.ci95[1])}`}
                title={`${row.label}: ${fmtDiff(d.difference)} (95% interval ${fmtDiff(d.ci95[0])} to ${fmtDiff(d.ci95[1])})`}
              >
                {ticks.map((t) => (
                  <div key={t} className={`absolute top-0 bottom-0 w-px ${t === 0 ? "bg-stone-400" : "bg-stone-100"}`} style={{ left: pos(t) }} />
                ))}
                <div
                  className="absolute top-1/2 h-1.5 -translate-y-1/2 rounded-full"
                  style={{ left: pos(d.ci95[0]), width: `calc(${pos(d.ci95[1])} - ${pos(d.ci95[0])})`, background: MODEL_COLORS.R4_lgbm, opacity: 0.35 }}
                />
                <div
                  className="absolute top-1/2 h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white"
                  style={{ left: pos(d.difference), background: MODEL_COLORS.R4_lgbm }}
                />
              </div>
              <div className="text-right">
                <div className="tabular text-[13px] font-semibold text-stone-900">{fmtDiff(d.difference)}</div>
                <div className={`text-[11px] ${d.supported ? "font-medium text-emerald-700" : "text-stone-500"}`}>
                  {d.supported ? "clearly better" : d.ci95[1] < 0 ? "clearly worse" : "not clear"}
                </div>
                {row.scores && row.scores[0] != null && row.scores[1] != null && (
                  <div
                    className={`tabular text-[11px] ${row.scores[0] < 0.5 && row.scores[1] < 0.5 ? "font-medium text-rose-700" : "text-stone-400"}`}
                    title={row.scores[0] < 0.5 && row.scores[1] < 0.5 ? "Both scores are below 0.5, a coin flip" : "New model vs previous model"}
                  >
                    {fmtAuc(row.scores[0])} vs {fmtAuc(row.scores[1])}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
      <div className="grid grid-cols-[7.5rem_1fr_4.5rem] gap-3 sm:grid-cols-[11rem_1fr_6rem]">
        <div />
        <div className="relative h-4 text-[11px] text-stone-400">
          {ticks.map((t, i) => (
            <span
              key={t}
              className={`tabular absolute -translate-x-1/2 ${i % 2 === 1 ? "hidden sm:inline" : ""}`}
              style={{ left: pos(t) }}
            >
              {t === 0 ? "0" : `${t > 0 ? "+" : "\u2212"}${Math.abs(t).toFixed(2)}`}
            </span>
          ))}
        </div>
        <div />
      </div>
      <p className="mt-3 text-[12px] leading-relaxed text-stone-500">
        Right of the line: the new model ranked the homes that were later destroyed higher. "Clearly better" means the
        whole interval is above zero. Under each result are the two models' own scores (new vs previous); in red, both
        are below 0.5, worse than a coin flip, so a gain between them is not a useful model. Eaton was already used once
        for an earlier test, so its row is a second look.
      </p>
    </Card>
  );
}

function ParkSection({ park, registered }: { park: ParkPopulation | null; registered: boolean }) {
  if (!park) return <Missing what="Park results for this population" />;
  if (!park.evaluable || !park.summary) {
    return (
      <Card className="p-5 text-sm leading-relaxed text-stone-600">
        <div className="font-medium text-stone-900">Not evaluable</div>
        Fewer than two forecast hours had at least 50 destroyed and 50 surviving homes still ahead of the fire, so
        the registered comparison cannot be computed ({park.eligible_hours} eligible hour
        {park.eligible_hours === 1 ? "" : "s"}).
      </Card>
    );
  }
  const free = park.footprint_free;
  return (
    <div className="space-y-4">
      <p className="max-w-2xl text-sm leading-relaxed text-stone-600">
        A fire neither model had ever seen: Butte County, July 2024. Both models were trained on all of Palisades and
        Eaton, frozen with checksums, and run on Park once. Building footprints traced after the fire and aerial photos
        flown after it were left out before anything was scored.
      </p>
      <ParkTakeaway result={park.summary} registered={registered} />
      {park.primary && (
        <Headline
          diff={park.primary}
          vsDistance={park.vs_distance}
          result={park.summary}
          title={registered ? "Registered test: does the new model rank Park's homes better?" : "Secondary check: all homes in the area"}
          note={
            registered
              ? "Registered on 9-10 Dec 2026 (revision 5 and two amendments), before any Park outcome was read."
              : "The registered test uses inspected homes; this population is a secondary check."
          }
        />
      )}
      {free && (
        <Card className="p-5 text-[13px] leading-relaxed text-stone-600">
          <div className="text-sm font-medium text-stone-900">Robustness check: without building footprints</div>
          <p className="mt-1">
            Most Park homes have no footprint traced before the fire
            {park.imputed_footprint_share != null && <> ({fmtPct(park.imputed_footprint_share)} of them)</>}, so both
            models were also refitted without any footprint-based input. New model{" "}
            <b className="tabular font-semibold text-stone-900">{fmtAuc(park.footprint_free_auc.model)}</b>, previous model{" "}
            <b className="tabular font-semibold text-stone-900">{fmtAuc(park.footprint_free_auc.previous)}</b>: difference{" "}
            <b className="tabular font-semibold text-stone-900">{fmtDiff(free.difference)}</b>{" "}
            <span className="tabular">
              (95% interval {fmtDiff(free.ci95[0])} to {fmtDiff(free.ci95[1])})
            </span>
            .
          </p>
        </Card>
      )}
      <FireResult result={park.summary} name={`park_${registered ? "dins" : "regional"}`} />
    </div>
  );
}

function ParkTakeaway({ result, registered }: { result: PopulationResult; registered: boolean }) {
  const model = result.models.R4_lgbm?.auc;
  const previous = result.models.SD_hgb?.auc;
  const distance = result.models.distance_rank?.auc;
  if (model == null || previous == null) return null;
  const backwards = model < 0.5 && previous < 0.5;
  return (
    <div
      className={`max-w-3xl rounded-xl border px-4 py-3 text-[13.5px] leading-relaxed ${
        backwards ? "border-rose-200 bg-rose-50 text-rose-900" : "border-emerald-200 bg-emerald-50 text-emerald-900"
      }`}
    >
      <b className="font-semibold">What this shows: </b>
      {backwards ? (
        <>
          on Park's {registered ? "inspected" : ""} homes both models ranked worse than a coin flip ({fmtAuc(model)} and{" "}
          {fmtAuc(previous)}): patterns learned on the two Los Angeles fires point the wrong way on this fire
          {distance != null && distance > 0.5 && <>, and plain distance to the fire did better ({fmtAuc(distance)})</>}.
        </>
      ) : (
        <>
          on a fire it had never seen, the new model ranked {registered ? "the inspected" : "all"} homes at{" "}
          {fmtAuc(model)} (previous model {fmtAuc(previous)}
          {distance != null && <>, distance alone {fmtAuc(distance)}</>}).
        </>
      )}
    </div>
  );
}

function PrimaryBanner({ primary }: { primary: NonNullable<NonNullable<Results["eaton"]>["primary"]> }) {
  const diff = primary.difference;
  const ci = primary.ci95;
  return (
    <Card className="p-5">
      <div className="text-sm font-medium text-stone-900">Registered test (revision 3): does live fire data help?</div>
      <div className="mt-1 text-sm text-stone-600">
        Logistic model with fire and wind data minus the same model with buildings only, inspected homes not yet
        reached. Difference in ranking score:{" "}
        <b className="tabular font-semibold text-stone-900">{fmtDiff(diff)}</b>
        {ci && <span className="tabular"> (95% interval {fmtDiff(ci[0])} to {fmtDiff(ci[1])})</span>}.{" "}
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

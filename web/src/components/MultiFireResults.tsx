import { MULTI_COLORS, MULTI_DETAIL, MULTI_SHORT } from "../colors";
import { fmtAuc, fmtInt, fmtPct } from "../lib/format";
import type { Interval, MultiPopulation, MultiResults, PopulationKey } from "../types";
import { Card } from "./Controls";
import { LockIcon } from "./Icons";

const LO = 0.3;
const HI = 1.0;
const pos = (auc: number) => `${((Math.min(HI, Math.max(LO, auc)) - LO) / (HI - LO)) * 100}%`;

function signed(value: number | null | undefined) {
  return value == null ? "–" : `${value >= 0 ? "+" : "−"}${Math.abs(value).toFixed(3)}`;
}

function intervalText(interval: Interval | null | undefined) {
  if (!interval) return null;
  return `95% interval ${signed(interval.ci95[0])} to ${signed(interval.ci95[1])}`;
}

const LAST_ROUND_SHORT: Record<string, string> = {
  ...MULTI_SHORT,
  V4_ensemble: "Last round's model",
  V4_hgb: "Last round's model",
  V4_logistic: "Last round's model",
};

export function MultiFireResults({
  multi,
  population,
  lastRound = false,
}: {
  multi: MultiResults;
  population: PopulationKey;
  /** Revision 7 results exist: this section is last round's model (revision 4). */
  lastRound?: boolean;
}) {
  const result = multi.populations[population];
  const test = multi.test;
  const names = lastRound ? LAST_ROUND_SHORT : MULTI_SHORT;
  return (
    <>
      <section className="mt-10">
        <div className="mb-4 flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <h2 className="text-lg font-semibold text-stone-900">
            {lastRound ? "Last round's model, tested on fires it never saw" : "Tested on fires it never saw"}
          </h2>
          {lastRound ? (
            <span className="rounded-full bg-stone-100 px-2 py-0.5 text-[11px] font-medium text-stone-600">Revision 4</span>
          ) : (
            <span className="rounded-full bg-ember-50 px-2 py-0.5 text-[11px] font-medium text-ember-700">New: many fires</span>
          )}
          {result && (
            <span className="text-[13px] text-stone-500">
              {result.fires} Southern California fires, 2018–2025 · each scored by a model trained on the others
            </span>
          )}
        </div>
        {result ? <Development result={result} names={names} /> : <Card className="p-5 text-sm text-stone-600">Not built yet for these homes.</Card>}
      </section>

      <section className="mt-12">
        <div className="mb-4 flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <h2 className="text-lg font-semibold text-stone-900">Mountain fire</h2>
          <span className="rounded-full bg-stone-100 px-2 py-0.5 text-[11px] font-medium text-stone-600">Held-out test fire</span>
          <span className="text-[13px] text-stone-500">Ventura County, November 2024 · scored once, after every choice was fixed</span>
        </div>
        {test ? <TestResult test={test} population={population} selected={multi.selected} names={names} /> : <Locked />}
      </section>
    </>
  );
}

function Development({ result, names }: { result: MultiPopulation; names: Record<string, string> }) {
  const order = [result.columns[2], "R3_palisades", "distance"];
  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-3">
        {order.map((key) => {
          const model = result.summary[key];
          return (
            <Card key={key} className={`p-5 ${key === order[0] ? "ring-2 ring-warn-500/30" : ""}`}>
              <div className="flex items-center gap-2 text-[13px] font-medium text-stone-700">
                <span className="h-2.5 w-2.5 rounded-full" style={{ background: MULTI_COLORS[key] }} />
                {names[key]}
              </div>
              <div className="mt-0.5 text-[12px] text-stone-500">{MULTI_DETAIL[key] ?? model.label}</div>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="tabular text-4xl font-semibold tracking-tight text-stone-900">{fmtAuc(model.auc)}</span>
                <span className="text-[13px] text-stone-500">average ranking score</span>
              </div>
              {model.ci95 && (
                <div className="tabular mt-1 text-[12px] text-stone-500">
                  95% interval {fmtAuc(model.ci95[0])}–{fmtAuc(model.ci95[1])}
                </div>
              )}
              <div className="mt-4 border-t border-stone-100 pt-3 text-[13px] text-stone-600">
                Top 10% caught <b className="font-semibold text-stone-900">{fmtPct(model.recall10)}</b> of destroyed homes
              </div>
            </Card>
          );
        })}
      </div>

      <Card className="p-5 text-[13.5px] leading-relaxed text-stone-600">
        <div className="font-medium text-stone-900">Is the difference real?</div>
        {names[order[0]]} minus distance only: <b className="tabular font-semibold text-stone-900">
          {signed(result.summary[order[0]].auc != null && result.summary.distance.auc != null
            ? result.summary[order[0]].auc! - result.summary.distance.auc! : null)}
        </b>{result.vs_distance && <span className="tabular"> ({intervalText(result.vs_distance)})</span>}.{" "}
        {names[order[0]]} minus the earlier Palisades-only model: <b className="tabular font-semibold text-stone-900">
          {signed(result.summary[order[0]].auc != null && result.summary.R3_palisades.auc != null
            ? result.summary[order[0]].auc! - result.summary.R3_palisades.auc! : null)}
        </b>{result.vs_earlier && <span className="tabular"> ({intervalText(result.vs_earlier)})</span>}. An interval that stays
        above zero means the improvement holds up when the neighbourhoods are resampled.
      </Card>

      <Card className="p-5">
        <div className="mb-1 text-sm font-medium text-stone-900">Fire by fire</div>
        <div className="mb-3 text-[13px] text-stone-500">
          Ranking score on each fire, from a model that never saw that fire. The one exception is the earlier model on
          Palisades: it was trained on other neighbourhoods of that same fire, which is why it leads there. Dots further right
          are better; the dashed line is a coin flip.
        </div>
        <FireTable result={result} order={order} names={names} />
      </Card>

      {result.palisades.length > 0 && (
        <Card className="p-5">
          <div className="text-sm font-medium text-stone-900">Palisades: did more fires make it better?</div>
          <div className="mb-3 text-[13px] text-stone-500">
            The same Palisades homes and hours, scored five ways (block cross-validation inside Palisades where Palisades data
            are used).
          </div>
          <table className="w-full text-left text-[13px]">
            <thead className="text-stone-500">
              <tr>
                <th className="py-1.5 pr-4 font-medium">Method</th>
                <th className="py-1.5 pr-4 text-right font-medium">Ranking score</th>
                <th className="py-1.5 text-right font-medium">Top 10% caught</th>
              </tr>
            </thead>
            <tbody className="tabular text-stone-800">
              {result.palisades.map((row) => (
                <tr key={row.key} className="border-t border-stone-100">
                  <td className="py-1.5 pr-4 text-stone-700">{row.label.replace(/^New model/, names.V4_ensemble)}</td>
                  <td className="py-1.5 pr-4 text-right font-semibold">{fmtAuc(row.auc)}</td>
                  <td className="py-1.5 text-right">{fmtPct(row.recall10)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}

function FireTable({ result, order, names }: { result: MultiPopulation; order: string[]; names: Record<string, string> }) {
  const rows = [...result.per_fire].sort((a, b) => b.year - a.year || b.buildings - a.buildings);
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[640px] text-left text-[13px]">
        <thead className="text-stone-500">
          <tr>
            <th className="py-1.5 pr-3 font-medium">Fire</th>
            <th className="py-1.5 pr-3 text-right font-medium">Homes</th>
            <th className="py-1.5 pr-3 text-right font-medium">Destroyed</th>
            <th className="py-1.5 pr-3 font-medium">
              <div className="relative h-4 text-[11px] font-normal text-stone-400">
                <span className="absolute -translate-x-1/2" style={{ left: pos(0.5) }}>0.5</span>
                <span className="absolute -translate-x-1/2" style={{ left: pos(0.75) }}>0.75</span>
                <span className="absolute -translate-x-1/2" style={{ left: pos(1) }}>1.0</span>
              </div>
            </th>
            {order.map((k) => (
              <th key={k} className="py-1.5 pl-2 text-right font-medium">{names[k]}</th>
            ))}
          </tr>
        </thead>
        <tbody className="tabular text-stone-800">
          {rows.map((row) => (
            <tr key={row.key} className="border-t border-stone-100">
              <td className="whitespace-nowrap py-1.5 pr-3 text-stone-700">
                {row.name} <span className="text-stone-400">{row.year}</span>
              </td>
              <td className="py-1.5 pr-3 text-right text-stone-600">{fmtInt(row.buildings)}</td>
              <td className="py-1.5 pr-3 text-right text-stone-600">{fmtInt(row.destroyed)}</td>
              <td className="w-[40%] py-1.5 pr-3">
                {row.hours === 0 ? (
                  <span className="text-[12px] text-stone-400">too few homes to score; used for training only</span>
                ) : (
                  <div className="relative h-4">
                    <div className="absolute inset-y-1/2 left-0 right-0 h-px bg-stone-200" />
                    <div className="absolute inset-y-0 border-l border-dashed border-stone-300" style={{ left: pos(0.5) }} />
                    {[...order].reverse().map((k) => {
                      const auc = row.auc[k];
                      return auc == null ? null : (
                        <span key={k} title={`${names[k]}: ${auc.toFixed(2)}`}
                              className="absolute top-1/2 h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-white"
                              style={{ left: pos(auc), background: MULTI_COLORS[k] }} />
                      );
                    })}
                  </div>
                )}
              </td>
              {order.map((k) => (
                <td key={k} className={`py-1.5 pl-2 text-right ${k === order[0] ? "font-semibold" : "text-stone-600"}`}>
                  {row.hours === 0 ? "–" : fmtAuc(row.auc[k])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function TestResult({ test, population, selected, names }: { test: NonNullable<MultiResults["test"]>; population: PopulationKey; selected: string | null; names: Record<string, string> }) {
  const entry = test.populations[population];
  const primary = test.primary;
  const order = [selected ?? "V4_ensemble", "R3_palisades", "distance"];
  return (
    <div className="space-y-4">
      {primary && (
        <Card className="p-5 text-sm text-stone-600">
          <div className="font-medium text-stone-900">Registered test: is {names.V4_ensemble === "New model" ? "the new model" : "last round's model"} better than distance on a new fire?</div>
          {names.V4_ensemble} minus distance only, all homes in the area not yet reached, Mountain fire. Difference in ranking score:{" "}
          <b className="tabular font-semibold text-stone-900">{signed(primary.difference)}</b>
          {primary.ci95 && <span className="tabular"> (95% interval {signed(primary.ci95[0])} to {signed(primary.ci95[1])})</span>}.{" "}
          {primary.supported == null ? null : primary.supported ? (
            <span className="font-medium text-emerald-700">The registered hypothesis is supported.</span>
          ) : (
            <span className="font-medium text-stone-900">The registered hypothesis is not supported.</span>
          )}
        </Card>
      )}
      {entry ? (
        <div className="grid gap-4 sm:grid-cols-3">
          {order.filter((k) => entry.models[k]).map((k) => (
            <Card key={k} className={`p-5 ${k === order[0] ? "ring-2 ring-warn-500/30" : ""}`}>
              <div className="flex items-center gap-2 text-[13px] font-medium text-stone-700">
                <span className="h-2.5 w-2.5 rounded-full" style={{ background: MULTI_COLORS[k] }} />
                {names[k]}
              </div>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="tabular text-4xl font-semibold tracking-tight text-stone-900">{fmtAuc(entry.models[k].auc)}</span>
                <span className="text-[13px] text-stone-500">ranking score</span>
              </div>
              <div className="mt-4 border-t border-stone-100 pt-3 text-[13px] text-stone-600">
                Top 10% caught <b className="font-semibold text-stone-900">{fmtPct(entry.models[k].recall10)}</b> of destroyed homes
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <Card className="p-5 text-sm text-stone-600">No Mountain result for these homes.</Card>
      )}
    </div>
  );
}

function Locked() {
  return (
    <Card className="flex items-start gap-4 p-5">
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-stone-100 text-stone-500">
        <LockIcon width={18} height={18} />
      </span>
      <div className="text-sm leading-relaxed text-stone-600">
        <div className="font-medium text-stone-900">Not scored yet</div>
        The Mountain fire is kept aside to test the new model honestly. It is scored once, after the model is chosen.
      </div>
    </Card>
  );
}

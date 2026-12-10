import { fmtInt, fmtPct } from "../lib/format";

/** Three decimals: the differences between the models are small. */
const fmtAuc = (value: number | null | undefined) => (value == null ? "–" : value.toFixed(3));
import type { Interval, PopulationKey, R7Metrics, R7Population, R7Results, R7Test } from "../types";
import { Card } from "./Controls";
import { LockIcon } from "./Icons";

const ORDER = ["V7_ensemble", "V4_ensemble", "distance"] as const;
const COLORS: Record<string, string> = {
  V7_ensemble: "#c2255c",
  V4_ensemble: "#6a4ce2",
  distance: "#f2a600",
  R3_palisades: "#00b894",
};
const SHORT: Record<string, string> = {
  V7_ensemble: "New model",
  V4_ensemble: "Last round's model",
  distance: "Distance only",
  R3_palisades: "Earlier model",
};
const DETAIL: Record<string, string> = {
  V7_ensemble: "Learns from every fire equally and compares the homes still ahead of the fire at each hour",
  V4_ensemble: "The revision 4 model: same inputs, fires weighted by their size",
  distance: "Closest to the detected fire first",
};

function signed(value: number | null | undefined) {
  return value == null ? "–" : `${value >= 0 ? "+" : "−"}${Math.abs(value).toFixed(3)}`;
}

function interval(ci: Interval | { ci95: [number, number] } | null | undefined) {
  return ci ? `95% interval ${signed(ci.ci95[0])} to ${signed(ci.ci95[1])}` : null;
}

export function Revision7Results({ r7, population }: { r7: R7Results; population: PopulationKey }) {
  const result = r7.populations[population];
  return (
    <>
      <section className="mt-10">
        <div className="mb-4 flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <h2 className="text-lg font-semibold text-stone-900">New model: learning from every fire equally</h2>
          <span className="rounded-full bg-ember-50 px-2 py-0.5 text-[11px] font-medium text-ember-700">New</span>
          {result && (
            <span className="text-[13px] text-stone-500">
              {result.fires} California fires, 2018–2025 · each scored by models trained on the others
            </span>
          )}
        </div>
        {result ? <Development result={result} /> : <Card className="p-5 text-sm text-stone-600">Not built yet for these homes.</Card>}
      </section>

      <section className="mt-12">
        <div className="mb-4 flex flex-wrap items-baseline gap-x-3 gap-y-1">
          <h2 className="text-lg font-semibold text-stone-900">Camp fire</h2>
          <span className="rounded-full bg-stone-100 px-2 py-0.5 text-[11px] font-medium text-stone-600">Held-out test fire</span>
          <span className="text-[13px] text-stone-500">
            Butte County, November 2018 · a region no model had seen · scored once, after every choice was fixed
          </span>
        </div>
        {r7.test ? <CampTest test={r7.test} population={population} /> : <Locked />}
      </section>
    </>
  );
}

function ModelCard({ id, model, highlight }: { id: string; model: R7Metrics; highlight: boolean }) {
  return (
    <Card className={`p-5 ${highlight ? "ring-2 ring-warn-500/30" : ""}`}>
      <div className="flex items-center gap-2 text-[13px] font-medium text-stone-700">
        <span className="h-2.5 w-2.5 rounded-full" style={{ background: COLORS[id] }} />
        {SHORT[id]}
      </div>
      {DETAIL[id] && <div className="mt-0.5 text-[12px] text-stone-500">{DETAIL[id]}</div>}
      <div className="mt-4 flex items-baseline gap-2">
        <span className="tabular text-4xl font-semibold tracking-tight text-stone-900">{fmtAuc(model.auc)}</span>
        <span className="text-[13px] text-stone-500">average ranking score</span>
      </div>
      <dl className="mt-4 space-y-1 border-t border-stone-100 pt-3 text-[13px] text-stone-600">
        <div className="flex justify-between gap-3">
          <dt>First 12 hours</dt>
          <dd className="tabular font-semibold text-stone-900">{fmtAuc(model.early)}</dd>
        </div>
        <div className="flex justify-between gap-3">
          <dt>Hours weighted by homes lost</dt>
          <dd className="tabular font-semibold text-stone-900">{fmtAuc(model.weighted)}</dd>
        </div>
        <div className="flex justify-between gap-3">
          <dt>Destroyed homes in the top 25% just before the fire arrived</dt>
          <dd className="tabular font-semibold text-stone-900">{fmtPct(model.arrival_recall)}</dd>
        </div>
      </dl>
    </Card>
  );
}

function Development({ result }: { result: R7Population }) {
  const best = (row: R7Population["per_fire"][number]) =>
    Math.max(...ORDER.map((k) => row.auc[k] ?? -1));
  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-3">
        {ORDER.map((key) => (
          <ModelCard key={key} id={key} model={result.summary[key]} highlight={key === "V7_ensemble"} />
        ))}
      </div>

      <Card className="p-5 text-[13.5px] leading-relaxed text-stone-600">
        <div className="font-medium text-stone-900">Is the difference real?</div>
        New model minus last round's model:{" "}
        <b className="tabular font-semibold text-stone-900">
          {signed((result.summary.V7_ensemble.auc ?? 0) - (result.summary.V4_ensemble.auc ?? 0))}
        </b>
        {result.vs_previous && <span className="tabular"> ({interval(result.vs_previous)})</span>}. The new model was picked
        by comparing about 35 variants on these same fires, so this lead is optimistic. The Camp fire below, which no
        model saw while it was chosen, is the honest test.
      </Card>

      <Card className="p-5">
        <div className="mb-1 text-sm font-medium text-stone-900">Fire by fire</div>
        <p className="mb-3 text-[12.5px] text-stone-500">
          Average ranking score over the hours with at least 10 destroyed and 10 surviving homes still ahead of the fire.
          The best score on each fire is in bold.
        </p>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[520px] text-[13px]">
            <thead>
              <tr className="border-b border-stone-200 text-left text-[12px] text-stone-500">
                <th className="py-1.5 pr-2 font-medium">Fire</th>
                <th className="py-1.5 pr-2 text-right font-medium">Homes destroyed</th>
                <th className="py-1.5 pr-2 text-right font-medium">Hours scored</th>
                {ORDER.map((k) => (
                  <th key={k} className="py-1.5 pl-2 text-right font-medium">{SHORT[k]}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {result.per_fire.map((row) => (
                <tr key={row.key} className="border-b border-stone-100 last:border-0">
                  <td className="py-1.5 pr-2 text-stone-800">
                    {row.name} <span className="text-stone-400">{row.year}</span>
                  </td>
                  <td className="tabular py-1.5 pr-2 text-right text-stone-600">{fmtInt(row.destroyed)}</td>
                  <td className="tabular py-1.5 pr-2 text-right text-stone-600">{row.hours}</td>
                  {ORDER.map((k) => {
                    const auc = row.auc[k];
                    const top = auc != null && auc === best(row);
                    return (
                      <td key={k} className={`tabular py-1.5 pl-2 text-right ${top ? "font-semibold text-stone-900" : "text-stone-600"}`}>
                        {auc == null ? "–" : fmtAuc(auc)}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

function CampTest({ test, population }: { test: R7Test; population: PopulationKey }) {
  const entry = test.populations[population];
  const primary = test.primary;
  return (
    <div className="space-y-4">
      <Card className="p-5 text-sm leading-relaxed text-stone-600">
        <div className="font-medium text-stone-900">Registered test: does the new model beat last round's model on a new fire?</div>
        New model minus last round's model, all homes in the area not yet reached, Camp fire. Difference in ranking score:{" "}
        <b className="tabular font-semibold text-stone-900">{signed(primary.difference)}</b>
        <span className="tabular"> ({interval(primary)})</span>.{" "}
        {primary.supported ? (
          <span className="font-medium text-emerald-700">The registered hypothesis is supported.</span>
        ) : (
          <span className="font-medium text-stone-900">The registered hypothesis is not supported.</span>
        )}{" "}
        Against distance only: <b className="tabular font-semibold text-stone-900">{signed(test.vs_distance.difference)}</b>
        <span className="tabular"> ({interval(test.vs_distance)})</span>.
      </Card>
      {entry && (entry.models.distance?.weighted ?? 0) > (entry.models.V7_ensemble?.weighted ?? 1) && (
        <Card className="border-amber-200 bg-amber-50/60 p-5 text-sm leading-relaxed text-amber-950">
          <div className="font-medium">When most homes were lost, distance did better</div>
          The average above gives every hour the same weight, and most of Camp's scored hours come late, when few
          destroyed homes were still ahead of the fire. Weighted by the homes lost, distance only scores{" "}
          <b className="tabular">{fmtAuc(entry.models.distance.weighted)}</b> against{" "}
          <b className="tabular">{fmtAuc(entry.models.V7_ensemble.weighted)}</b> for the new model and{" "}
          <b className="tabular">{fmtAuc(entry.models.V4_ensemble?.weighted)}</b> for last round&apos;s. In the first hours,
          as the fire reached Paradise, both models ranked homes no better than chance: they favoured isolated homes in
          steep brush, while the dense town burned (exploratory, after the test).
        </Card>
      )}
      {entry ? (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            {ORDER.filter((k) => entry.models[k]).map((k) => (
              <ModelCard key={k} id={k} model={entry.models[k]} highlight={k === "V7_ensemble"} />
            ))}
          </div>
          <p className="text-[12.5px] text-stone-500">
            {fmtInt(entry.buildings)} homes, {fmtInt(entry.destroyed)} destroyed, {entry.hours} hours scored.
            {entry.models.R3_palisades && (
              <> The earlier Palisades-only model scores {fmtAuc(entry.models.R3_palisades.auc)}.</>
            )}
            {population !== "regional" && entry.vs_previous && (
              <> New minus last round on these homes: {interval(entry.vs_previous)}.</>
            )}
          </p>
        </>
      ) : (
        <Card className="p-5 text-sm text-stone-600">No Camp result for these homes.</Card>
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
        The Camp fire is kept aside to test the new model honestly. It is scored once, against last round's model.
      </div>
    </Card>
  );
}

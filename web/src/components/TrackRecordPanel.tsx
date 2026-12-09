import { MODEL_COLORS } from "../colors";
import { fmtInt, fmtPct } from "../lib/format";
import type { TrackRecord } from "../lib/hour";
import type { RankingKey, Replay } from "../types";

interface Props {
  record: Partial<Record<RankingKey, TrackRecord>>;
  ranking: RankingKey;
  replay: Replay;
  warnedRate: number | null;
  aheadRate: number | null;
  hourLabel: string;
}

const LABELS: Record<RankingKey, string> = {
  model: "Warning model",
  previous: "Previous model",
  distance: "Closest to the fire",
};

export function TrackRecordPanel({ record, ranking, replay, warnedRate, aheadRate, hourLabel }: Props) {
  const base = record.model;
  const current = record[ranking] ?? base;
  if (!base || !current) return null;
  const rows = [
    ...replay.rankingKeys.map((key) => ({
      key,
      label: key === "model" && replay.rankings.previous ? "New warning model" : LABELS[key],
      color: MODEL_COLORS[replay.ranking_models[key] ?? ""] ?? "#78716c",
    })),
    { key: "random" as const, label: "Random 10%", color: "#d6d3d1" },
  ];
  const lift = warnedRate != null && aheadRate ? warnedRate / aheadRate : null;
  if (base.destroyed === 0) {
    return (
      <div className="p-4 text-[13px] leading-snug text-stone-500 sm:p-5">
        No inspected home has been destroyed behind the fire front yet. Move the timeline forward to see how the warnings did.
      </div>
    );
  }
  const share = (r: TrackRecord) => (r.destroyed ? r.caught / r.destroyed : 0);
  return (
    <div className="space-y-4 p-4 sm:p-5">
      <div>
        <div className="text-[13px] leading-snug text-stone-600">
          So far the fire has destroyed <b className="font-semibold text-stone-900">{fmtInt(base.destroyed)}</b> inspected homes it
          reached after the first forecast. How many were on the warning list in the last forecast before it arrived?
        </div>
        <ul className="mt-3 space-y-2">
          {rows.map((row) => {
            const value = row.key === "random" ? 0.1 : share(record[row.key] ?? base);
            const active = row.key === ranking;
            return (
              <li key={row.key}>
                <div className="flex items-baseline justify-between text-[12.5px]">
                  <span className={active ? "font-semibold text-stone-900" : "text-stone-600"}>{row.label}</span>
                  <span className="tabular font-semibold text-stone-900">{fmtPct(value)}</span>
                </div>
                <div className="mt-1 h-2 overflow-hidden rounded-full bg-stone-100">
                  <div className="h-full rounded-full" style={{ width: `${Math.max(1, value * 100)}%`, background: row.color }} />
                </div>
              </li>
            );
          })}
        </ul>
        <p className="mt-2 text-[11.5px] leading-snug text-stone-400">
          The list holds 10% of the homes still ahead, so even a perfect list cannot catch every loss when many more than 10% burn.
        </p>
      </div>

      <dl className="grid grid-cols-2 gap-2">
        <Fact
          label="Warned before arrival"
          value={current.medianLeadHours != null ? `${current.medianLeadHours} h` : "–"}
          hint="median lead time, caught homes"
        />
        <Fact
          label="Warned but not destroyed"
          value={fmtInt(current.falseAlarms)}
          hint={`of ${fmtInt(current.reached)} homes reached`}
        />
      </dl>

      {lift != null && (
        <div className="rounded-xl bg-stone-50 p-3 text-[12.5px] leading-snug text-stone-600">
          Looking ahead from <b className="font-semibold text-stone-900">{hourLabel}</b>:{" "}
          <b className="font-semibold text-stone-900">{fmtPct(warnedRate)}</b> of the homes on the warning list were later destroyed,
          against <b className="font-semibold text-stone-900">{fmtPct(aheadRate)}</b> of all homes still ahead
          {lift >= 1.05 ? ` (${lift.toFixed(1)}× as often)` : ""}.
        </div>
      )}
    </div>
  );
}

function Fact({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="rounded-xl bg-stone-100/80 px-3 py-2">
      <dt className="text-[11.5px] text-stone-500">{label}</dt>
      <dd className="tabular text-lg font-semibold leading-tight text-stone-900">{value}</dd>
      <dd className="text-[10.5px] leading-tight text-stone-400">{hint}</dd>
    </div>
  );
}

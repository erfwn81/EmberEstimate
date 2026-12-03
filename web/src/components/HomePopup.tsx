import { WARNING_PERCENTILE, NOT_REACHED } from "../lib/decode";
import type { RankingKey, Replay } from "../types";

interface Props {
  replay: Replay;
  index: number;
  hour: number;
  ranking: RankingKey;
  hindsight: boolean;
}

export function HomePopup({ replay, index, hour, ranking, hindsight }: Props) {
  const reachedAt = replay.reachedAt[index];
  const inspected = replay.buildings.inspected[index] === 1;
  const destroyed = replay.buildings.destroyed[index] === 1;
  const percentile = replay.rankings[ranking][hour * replay.n + index];
  const reached = reachedAt <= hour;
  const now = replay.hours[hour];

  let headline: string;
  let detail: string | null = null;
  if (reached) {
    const when = replay.hours[reachedAt];
    headline = "Inside the fire area";
    detail = `Since ${when.day.split(" ")[0]} ${when.time}`;
  } else if (percentile > 0) {
    headline = percentile >= WARNING_PERCENTILE ? "On the warning list" : "Still ahead of the fire";
    detail = `Riskier than ${percentile - 1}% of the homes still ahead`;
  } else {
    headline = "Still ahead of the fire";
    detail = "Not ranked this hour";
  }

  return (
    <div className="text-stone-700">
      <div className="text-[11px] font-semibold uppercase tracking-wide text-stone-400">
        {inspected ? "Inspected home" : "Home (not inspected)"} · {now.time}
      </div>
      <div className="mt-1 text-[15px] font-semibold text-stone-900">{headline}</div>
      {detail && <div className="mt-0.5 text-[13px]">{detail}</div>}
      {hindsight && (
        <div className="mt-2 border-t border-stone-100 pt-2 text-[13px]">
          <span className="text-stone-500">What happened: </span>
          <span className="font-semibold text-stone-900">
            {!inspected ? "not inspected" : destroyed ? "destroyed" : "not destroyed"}
          </span>
          {!reached && reachedAt !== NOT_REACHED && (
            <div className="mt-0.5 text-stone-500">
              Fire arrived {replay.hours[reachedAt].day.split(" ")[0]} {replay.hours[reachedAt].time}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

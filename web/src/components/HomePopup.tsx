import { useState } from "react";

import { NOT_REACHED, WARNING_PERCENTILE, WATCH_PERCENTILE, ranks } from "../lib/decode";
import type { PopulationKey, RankingKey, Replay } from "../types";
import type { ColorMode } from "./MapView";

interface Props {
  replay: Replay;
  index: number;
  hour: number;
  ranking: RankingKey;
  mode: ColorMode;
  photos: boolean;
}

function when(replay: Replay, hour: number) {
  const label = replay.hours[hour];
  return `${label.day.split(" ")[0]} ${label.time}`;
}

export function HomePopup({ replay, index, hour, ranking, mode, photos }: Props) {
  const reachedAt = replay.reachedAt[index];
  const inspected = replay.buildings.inspected[index] === 1;
  const destroyed = replay.buildings.destroyed[index] === 1;
  const percentile = ranks(replay, ranking)[hour * replay.n + index];
  const reached = reachedAt <= hour;
  const now = replay.hours[hour];
  const outcomeKnown = reached || mode === "final";

  let headline: string;
  let detail: string | null = null;
  let tone = "text-stone-900";
  if (reached) {
    headline = "Reached by the fire";
    detail = `Inside the detected fire area since ${when(replay, reachedAt)}`;
  } else if (percentile > 0) {
    if (percentile >= WARNING_PERCENTILE) {
      headline = "On the warning list";
      tone = "text-warn-700";
    } else headline = percentile >= WATCH_PERCENTILE ? "Watch" : "Lower risk";
    detail = `Riskier than ${percentile - 1}% of the homes still ahead`;
  } else {
    headline = "Still ahead of the fire";
    detail = "Not ranked this hour";
  }

  return (
    <div className="w-[236px] text-stone-700">
      <div className="text-[11px] font-semibold uppercase tracking-wide text-stone-400">
        {inspected ? "Inspected home" : "Home (not inspected)"} · {now.time}
      </div>
      <div className={`mt-1 text-[15px] font-semibold ${tone}`}>{headline}</div>
      {detail && <div className="mt-0.5 text-[13px] leading-snug">{detail}</div>}
      {percentile > 0 && !reached && <RiskBar percentile={percentile} />}

      {outcomeKnown && (
        <div className="mt-2 border-t border-stone-100 pt-2 text-[13px]">
          <span className="text-stone-500">Damage found afterwards: </span>
          <span className={`font-semibold ${destroyed ? "text-stone-900" : "text-emerald-700"}`}>
            {!inspected ? "not inspected" : destroyed ? "destroyed" : "not destroyed"}
          </span>
          {!reached && reachedAt !== NOT_REACHED && (
            <div className="mt-0.5 text-stone-500">Fire arrived {when(replay, reachedAt)}</div>
          )}
        </div>
      )}

      {photos && (
        <Photos fire={replay.fire} population={replay.population} index={index} showAfter={outcomeKnown} />
      )}
    </div>
  );
}

function RiskBar({ percentile }: { percentile: number }) {
  return (
    <div className="mt-2" aria-hidden>
      <div className="relative h-1.5 rounded-full bg-gradient-to-r from-[#b8c2cf] via-[#a58cf5] to-[#6a4ce2]">
        <span
          className="absolute -top-[3px] h-3 w-1 -translate-x-1/2 rounded-full bg-stone-900 ring-2 ring-white"
          style={{ left: `${Math.min(99, Math.max(1, percentile))}%` }}
        />
      </div>
      <div className="mt-1 flex justify-between text-[10.5px] text-stone-400">
        <span>lower risk</span>
        <span>higher risk</span>
      </div>
    </div>
  );
}

function Photos({ fire, population, index, showAfter }: { fire: string; population: PopulationKey; index: number; showAfter: boolean }) {
  return (
    <div className="mt-2 border-t border-stone-100 pt-2">
      <div className="grid grid-cols-2 gap-1.5">
        <Photo src={`/api/photo/${fire}/${population}/${index}/before`} label="Before" />
        {showAfter ? (
          <Photo src={`/api/photo/${fire}/${population}/${index}/after`} label="After" />
        ) : (
          <div className="flex aspect-square items-center justify-center rounded-lg bg-stone-100 p-2 text-center text-[11px] leading-tight text-stone-400">
            After photo shows once the fire has reached this home
          </div>
        )}
      </div>
      <div className="mt-1 text-[10.5px] leading-tight text-stone-400">Before: USDA NAIP aerial, 2024 · After: NOAA aerial, 28 Jan 2025</div>
    </div>
  );
}

function Photo({ src, label }: { src: string; label: string }) {
  const [state, setState] = useState<"loading" | "ok" | "missing">("loading");
  return (
    <figure className="relative aspect-square overflow-hidden rounded-lg bg-stone-100">
      {state !== "missing" && (
        <img
          src={src}
          alt={label}
          loading="lazy"
          onLoad={() => setState("ok")}
          onError={() => setState("missing")}
          className={`h-full w-full object-cover transition-opacity ${state === "ok" ? "opacity-100" : "opacity-0"}`}
        />
      )}
      {state === "loading" && <span className="absolute inset-0 animate-pulse bg-stone-200/70" />}
      {state === "missing" && (
        <span className="absolute inset-0 flex items-center justify-center p-2 text-center text-[11px] text-stone-400">
          No photo here
        </span>
      )}
      <figcaption className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/65 to-transparent px-1.5 pb-1 pt-3 text-[10.5px] font-medium text-white">
        {label}
      </figcaption>
      {/* Centre marker: the home sits at the middle of each photo. */}
      {state === "ok" && (
        <span className="pointer-events-none absolute left-1/2 top-1/2 h-5 w-5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white/90 shadow" />
      )}
    </figure>
  );
}

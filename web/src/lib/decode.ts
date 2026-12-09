import type { RankingKey, Replay, ReplayPayload } from "../types";

export const NOT_REACHED = 255;
/** Percentiles are ceil(rank * 100), so the top 10% of homes are 91-100. */
export const WARNING_PERCENTILE = 91;
/** The next 20% (percentiles 71-90) are shown as a lighter "watch" tier. */
export const WATCH_PERCENTILE = 71;

export function base64ToBytes(b64: string): Uint8Array {
  const binary = atob(b64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return bytes;
}

export function decodeReplay(payload: ReplayPayload): Replay {
  const { reached_at, rankings, ...rest } = payload;
  const n = payload.buildings.id.length;
  const reachedAt = base64ToBytes(reached_at);
  const reachedByHour = new Array<number>(payload.hours.length).fill(0);
  for (let j = 0; j < n; j++) {
    if (reachedAt[j] !== NOT_REACHED && reachedAt[j] < reachedByHour.length) reachedByHour[reachedAt[j]]++;
  }
  for (let h = 1; h < reachedByHour.length; h++) reachedByHour[h] += reachedByHour[h - 1];
  return {
    ...rest,
    n,
    reachedAt,
    rankings: {
      model: base64ToBytes(rankings.model),
      distance: base64ToBytes(rankings.distance),
      ...(rankings.previous ? { previous: base64ToBytes(rankings.previous) } : {}),
    },
    rankingKeys: (["model", "previous", "distance"] as RankingKey[]).filter((k) => rankings[k] != null),
    reachedByHour,
  };
}

/** Percentile matrix of a ranking; a ranking missing from the bundle falls back to the model. */
export function ranks(replay: Replay, key: RankingKey): Uint8Array {
  return replay.rankings[key] ?? replay.rankings.model;
}

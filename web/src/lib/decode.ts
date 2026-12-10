import type { RankingKey, Replay, ReplayPayload } from "../types";

export const NOT_REACHED = 255;
/** Percentiles are ceil(rank * 100), so the top 10% of homes are 91-100. */
export const WARNING_PERCENTILE = 91;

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
      alternative: base64ToBytes(rankings.alternative ?? rankings.model),
      earlier: base64ToBytes(rankings.earlier ?? rankings.model),
      distance: base64ToBytes(rankings.distance),
    },
    availableRankings: (["model", "alternative", "earlier", "distance"] as RankingKey[]).filter(
      (k) => rankings[k] !== undefined,
    ),
    reachedByHour,
  };
}

/** The ranking to show: the user's choice if this fire has it, else the fire's default. */
export function pickRanking(replay: Replay, choice: RankingKey | null): RankingKey {
  const available = replay.availableRankings;
  if (choice && available.includes(choice)) return choice;
  const fallback = replay.default_ranking;
  return fallback && available.includes(fallback) ? fallback : "model";
}

/** Short button label of a ranking ("model" is the new model only in multi-fire bundles). */
export function rankingShort(replay: Replay, key: RankingKey, legacyModel = "Our model"): string {
  const named = replay.ranking_short?.[key];
  if (named) return named;
  if (key === "distance") return "Distance only";
  if (key === "earlier") return "Earlier model";
  return replay.source === "multi" ? "New model" : legacyModel;
}

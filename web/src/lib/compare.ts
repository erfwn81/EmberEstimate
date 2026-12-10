import type { RankingKey, Replay } from "../types";

/** Prediction map: 0 predicted to survive, 1 predicted destroyed (warned), 2 already reached. */
export const PREDICTION = { survive: 0, destroyed: 1, reached: 2 } as const;
/** Agreement map: 2 already reached, 3 correct warning, 4 false alarm, 5 missed, 6 correctly calm. */
export const AGREEMENT = { reached: 2, hit: 3, falseAlarm: 4, missed: 5, calm: 6 } as const;

export const NOT_INSPECTED = 9;

export interface CompareCounts {
  hit: number;
  falseAlarm: number;
  missed: number;
  calm: number;
  /** Homes already inside the detected fire area at this hour (no prediction made). */
  reached: number;
  /** Homes still ahead that count in the scorecard. */
  scored: number;
  warned: number;
  destroyedAhead: number;
}

export interface CompareView {
  prediction: Uint8Array;
  agreement: Uint8Array;
  counts: CompareCounts;
}

/** Damage code per home (falls back to the destroyed flag for older bundles). */
export function damageCodes(replay: Replay): number[] {
  const { damage, destroyed, inspected } = replay.buildings;
  if (damage) return damage;
  return destroyed.map((d, j) => (inspected[j] ? (d ? 4 : 0) : NOT_INSPECTED));
}

/**
 * Model warning = top `share`% of the homes still ahead of the fire at `hour`. Uninspected homes
 * count as not destroyed (the regional population's assumption) when `countUninspected` is set;
 * otherwise only inspected homes enter the scorecard.
 */
export function compareView(replay: Replay, hour: number, ranking: RankingKey, share: number,
                            countUninspected: boolean): CompareView {
  const { n, reachedAt } = replay;
  const ranks = replay.rankings[ranking].subarray(hour * n, (hour + 1) * n);
  const { destroyed, inspected } = replay.buildings;
  const threshold = 101 - share;
  const prediction = new Uint8Array(n);
  const agreement = new Uint8Array(n);
  const counts: CompareCounts = { hit: 0, falseAlarm: 0, missed: 0, calm: 0, reached: 0, scored: 0, warned: 0, destroyedAhead: 0 };
  for (let j = 0; j < n; j++) {
    if (reachedAt[j] <= hour || ranks[j] === 0) {
      prediction[j] = PREDICTION.reached;
      agreement[j] = AGREEMENT.reached;
      counts.reached++;
      continue;
    }
    const warned = ranks[j] >= threshold;
    prediction[j] = warned ? PREDICTION.destroyed : PREDICTION.survive;
    const lost = destroyed[j] === 1;
    agreement[j] = warned ? (lost ? AGREEMENT.hit : AGREEMENT.falseAlarm) : lost ? AGREEMENT.missed : AGREEMENT.calm;
    if (!inspected[j] && !countUninspected) continue;
    counts.scored++;
    if (warned) counts.warned++;
    if (lost) counts.destroyedAhead++;
    if (warned && lost) counts.hit++;
    else if (warned) counts.falseAlarm++;
    else if (lost) counts.missed++;
    else counts.calm++;
  }
  return { prediction, agreement, counts };
}

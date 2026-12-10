import type { RankingKey, Replay } from "../types";

/** Risk map state: 0 not on the warning list, 1 on the warning list, 2 no forecast for this home. */
export const PREDICTION = { notWarned: 0, warned: 1, none: 2 } as const;
/** Agreement map: 2 no forecast, 3 correct warning, 4 false alarm, 5 missed, 6 correctly calm. */
export const AGREEMENT = { none: 2, hit: 3, falseAlarm: 4, missed: 5, calm: 6 } as const;

export const NOT_INSPECTED = 9;

/**
 * Which forecast the right-hand map shows: each home's last forecast before the detected fire
 * reached it ("arrival"), or the forecast of the hour chosen on the timeline ("hour").
 */
export type Timing = "arrival" | "hour";

export interface CompareCounts {
  hit: number;
  falseAlarm: number;
  missed: number;
  calm: number;
  /** Homes without a forecast (already inside the detected fire area). */
  reached: number;
  /** Homes with a forecast that count in the scorecard. */
  scored: number;
  warned: number;
  destroyedAhead: number;
}

export interface CompareView {
  prediction: Uint8Array;
  agreement: Uint8Array;
  /** Risk percentile (1-100) of the forecast shown for each home; 0 = no forecast. */
  risk: Uint8Array;
  /** Hour index of the forecast shown for each home; -1 = no forecast. */
  forecastHour: Int16Array;
  counts: CompareCounts;
}

/** Damage code per home (falls back to the destroyed flag for older bundles). */
export function damageCodes(replay: Replay): number[] {
  const { damage, destroyed, inspected } = replay.buildings;
  if (damage) return damage;
  return destroyed.map((d, j) => (inspected[j] ? (d ? 4 : 0) : NOT_INSPECTED));
}

/**
 * Hour index of each home's last forecast before the detected fire area reached it (the last
 * hour of the replay for homes never reached); -1 when the fire was there before the first one.
 */
export function lastForecastHours(replay: Replay, ranking: RankingKey): Int16Array {
  const { n, reachedAt, hours } = replay;
  const ranks = replay.rankings[ranking];
  const out = new Int16Array(n);
  for (let j = 0; j < n; j++) {
    let h = Math.min(reachedAt[j], hours.length) - 1;
    while (h >= 0 && ranks[h * n + j] === 0) h--;
    out[j] = h;
  }
  return out;
}

/**
 * Warning list = the top `share`% of the homes still ahead of the fire at the forecast's hour.
 * With `last` (from lastForecastHours) every home is judged on its last forecast before the fire
 * reached it; otherwise on the forecast of `hour`. Uninspected homes count as not destroyed (the
 * regional population's assumption) when `countUninspected` is set; otherwise only inspected
 * homes enter the scorecard.
 */
export function compareView(replay: Replay, hour: number, ranking: RankingKey, share: number,
                            countUninspected: boolean, last: Int16Array | null = null): CompareView {
  const { n, reachedAt } = replay;
  const ranks = replay.rankings[ranking];
  const { destroyed, inspected } = replay.buildings;
  const threshold = 101 - share;
  const prediction = new Uint8Array(n);
  const agreement = new Uint8Array(n);
  const risk = new Uint8Array(n);
  const forecastHour = new Int16Array(n);
  const counts: CompareCounts = { hit: 0, falseAlarm: 0, missed: 0, calm: 0, reached: 0, scored: 0, warned: 0, destroyedAhead: 0 };
  for (let j = 0; j < n; j++) {
    const h = last ? last[j] : reachedAt[j] <= hour ? -1 : hour;
    const p = h >= 0 ? ranks[h * n + j] : 0;
    risk[j] = p;
    forecastHour[j] = p ? h : -1;
    if (!p) {
      prediction[j] = PREDICTION.none;
      agreement[j] = AGREEMENT.none;
      counts.reached++;
      continue;
    }
    const warned = p >= threshold;
    prediction[j] = warned ? PREDICTION.warned : PREDICTION.notWarned;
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
  return { prediction, agreement, risk, forecastHour, counts };
}

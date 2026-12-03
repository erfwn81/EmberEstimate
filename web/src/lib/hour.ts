import type { RankingKey, Replay } from "../types";
import { WARNING_PERCENTILE } from "./decode";

/** Map status per home: 0 = still ahead, 1 = on the warning list, 2 = reached by the fire. */
export const STATUS = { ahead: 0, warned: 1, reached: 2 } as const;

export interface HourView {
  status: Uint8Array;
  reached: number;
  ahead: number;
  warned: number;
  /** Outcome rates among inspected homes still ahead of the fire (hindsight). */
  aheadInspected: number;
  aheadDestroyedRate: number | null;
  warnedInspected: number;
  warnedDestroyedRate: number | null;
}

export function hourView(replay: Replay, hour: number, ranking: RankingKey): HourView {
  const { n, reachedAt } = replay;
  const ranks = replay.rankings[ranking].subarray(hour * n, (hour + 1) * n);
  const { destroyed, inspected } = replay.buildings;
  const status = new Uint8Array(n);
  let reached = 0, warned = 0, aheadKnown = 0, aheadLost = 0, warnedKnown = 0, warnedLost = 0;
  for (let j = 0; j < n; j++) {
    if (reachedAt[j] <= hour) {
      status[j] = STATUS.reached;
      reached++;
      continue;
    }
    const isWarned = ranks[j] >= WARNING_PERCENTILE;
    if (isWarned) {
      status[j] = STATUS.warned;
      warned++;
    }
    if (inspected[j]) {
      aheadKnown++;
      aheadLost += destroyed[j];
      if (isWarned) {
        warnedKnown++;
        warnedLost += destroyed[j];
      }
    }
  }
  return {
    status,
    reached,
    ahead: n - reached,
    warned,
    aheadInspected: aheadKnown,
    aheadDestroyedRate: aheadKnown ? aheadLost / aheadKnown : null,
    warnedInspected: warnedKnown,
    warnedDestroyedRate: warnedKnown ? warnedLost / warnedKnown : null,
  };
}

import type { RankingKey, Replay } from "../types";
import { NOT_REACHED, WATCH_PERCENTILE, WARNING_PERCENTILE, ranks as ranksOf } from "./decode";

/**
 * Map status per home and hour.
 *  ahead of the fire: 0 = lower risk, 3 = watch (top 30%), 1 = warning list (top 10%)
 *  reached by the fire: 2 = outcome not known (not inspected), 4 = destroyed, 5 = not destroyed
 * Outcomes are revealed only once the detected fire has reached the home, so the "live" map never
 * shows anything a forecaster could not have known at that hour, except damage behind the front.
 */
export const STATUS = { low: 0, warned: 1, reached: 2, watch: 3, lost: 4, saved: 5 } as const;

export interface HourView {
  status: Uint8Array;
  reached: number;
  reachedLost: number;
  ahead: number;
  warned: number;
  watch: number;
  /** Outcome rates among inspected homes still ahead of the fire (hindsight). */
  aheadInspected: number;
  aheadDestroyedRate: number | null;
  warnedInspected: number;
  warnedDestroyedRate: number | null;
}

export function hourView(replay: Replay, hour: number, ranking: RankingKey): HourView {
  const { n, reachedAt } = replay;
  const ranks = ranksOf(replay, ranking).subarray(hour * n, (hour + 1) * n);
  const { destroyed, inspected } = replay.buildings;
  const status = new Uint8Array(n);
  let reached = 0, reachedLost = 0, warned = 0, watch = 0;
  let aheadKnown = 0, aheadLost = 0, warnedKnown = 0, warnedLost = 0;
  for (let j = 0; j < n; j++) {
    if (reachedAt[j] <= hour) {
      reached++;
      if (!inspected[j]) status[j] = STATUS.reached;
      else if (destroyed[j]) {
        status[j] = STATUS.lost;
        reachedLost++;
      } else status[j] = STATUS.saved;
      continue;
    }
    const rank = ranks[j];
    const isWarned = rank >= WARNING_PERCENTILE;
    if (isWarned) {
      status[j] = STATUS.warned;
      warned++;
    } else if (rank >= WATCH_PERCENTILE) {
      status[j] = STATUS.watch;
      watch++;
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
    reachedLost,
    ahead: n - reached,
    warned,
    watch,
    aheadInspected: aheadKnown,
    aheadDestroyedRate: aheadKnown ? aheadLost / aheadKnown : null,
    warnedInspected: warnedKnown,
    warnedDestroyedRate: warnedKnown ? warnedLost / warnedKnown : null,
  };
}

/** Per-home facts about the forecasts made before the fire arrived, for one ranking. */
export interface Arrival {
  /** Risk percentile in the last forecast issued before the fire reached the home (0 = none). */
  lastRank: Uint8Array;
  /** First hour the home was on the warning list before the fire reached it (255 = never). */
  firstWarned: Uint8Array;
}

export function arrivals(replay: Replay, ranking: RankingKey): Arrival {
  const { n, reachedAt } = replay;
  const ranks = ranksOf(replay, ranking);
  const lastRank = new Uint8Array(n);
  const firstWarned = new Uint8Array(n).fill(NOT_REACHED);
  for (let j = 0; j < n; j++) {
    const arrival = reachedAt[j];
    if (arrival === NOT_REACHED || arrival === 0) continue;
    lastRank[j] = ranks[(arrival - 1) * n + j];
    for (let h = 0; h < arrival; h++) {
      if (ranks[h * n + j] >= WARNING_PERCENTILE) {
        firstWarned[j] = h;
        break;
      }
    }
  }
  return { lastRank, firstWarned };
}

export interface TrackRecord {
  /** Inspected homes reached so far that had at least one forecast before the fire arrived. */
  reached: number;
  destroyed: number;
  /** Destroyed homes that were on the warning list in the last forecast before arrival. */
  caught: number;
  /** Homes on the warning list just before arrival that were not destroyed. */
  falseAlarms: number;
  /** Median hours between first warning and arrival, among caught homes. */
  medianLeadHours: number | null;
}

export function trackRecord(replay: Replay, arrival: Arrival, hour: number): TrackRecord {
  const { reachedAt } = replay;
  const { destroyed, inspected } = replay.buildings;
  let reached = 0, lost = 0, caught = 0, falseAlarms = 0;
  const leads: number[] = [];
  for (let j = 0; j < replay.n; j++) {
    const at = reachedAt[j];
    if (at === NOT_REACHED || at === 0 || at > hour || !inspected[j]) continue;
    reached++;
    const warned = arrival.lastRank[j] >= WARNING_PERCENTILE;
    if (destroyed[j]) {
      lost++;
      if (warned) {
        caught++;
        leads.push(at - arrival.firstWarned[j]);
      }
    } else if (warned) falseAlarms++;
  }
  leads.sort((a, b) => a - b);
  return {
    reached,
    destroyed: lost,
    caught,
    falseAlarms,
    medianLeadHours: leads.length ? leads[Math.floor(leads.length / 2)] : null,
  };
}

export interface Zone {
  lon: number;
  lat: number;
  homes: number;
  /** Distance from the zone centre to the nearest fire detection known this hour (m). */
  distanceM: number | null;
  /** Compass direction of the zone as seen from the fire's centre. */
  direction: string | null;
}

const COMPASS = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"];
const CELL_DEG = 0.009; // about 1 km
const M_PER_DEG = 111_320;

/** Clusters of homes on the warning list (about 1 km cells), largest first. */
export function warningZones(replay: Replay, status: Uint8Array, hour: number, limit = 5): Zone[] {
  const { lon, lat } = replay.buildings;
  const cells = new Map<string, { sx: number; sy: number; n: number }>();
  for (let j = 0; j < replay.n; j++) {
    if (status[j] !== STATUS.warned) continue;
    const key = `${Math.floor(lon[j] / CELL_DEG)}:${Math.floor(lat[j] / CELL_DEG)}`;
    const cell = cells.get(key) ?? { sx: 0, sy: 0, n: 0 };
    cell.sx += lon[j];
    cell.sy += lat[j];
    cell.n++;
    cells.set(key, cell);
  }
  // Fire points known at this hour: VIIRS hot spots and GOES footprint centres.
  const fx: number[] = [], fy: number[] = [];
  const v = replay.detections.viirs;
  for (let k = 0; k < v.t.length; k++) {
    if (v.t[k] <= hour) {
      fx.push(v.lon[k]);
      fy.push(v.lat[k]);
    }
  }
  for (const g of replay.detections.goes) {
    if (g.t > hour) continue;
    let sx = 0, sy = 0;
    for (const [x, y] of g.ring) {
      sx += x;
      sy += y;
    }
    fx.push(sx / g.ring.length);
    fy.push(sy / g.ring.length);
  }
  const cx = fx.length ? fx.reduce((a, b) => a + b, 0) / fx.length : null;
  const cy = fy.length ? fy.reduce((a, b) => a + b, 0) / fy.length : null;
  const cosLat = Math.cos(((cy ?? 34) * Math.PI) / 180);

  return [...cells.values()]
    .sort((a, b) => b.n - a.n)
    .slice(0, limit)
    .map((cell) => {
      const zx = cell.sx / cell.n, zy = cell.sy / cell.n;
      let best: number | null = null;
      for (let k = 0; k < fx.length; k++) {
        const dx = (zx - fx[k]) * cosLat, dy = zy - fy[k];
        const d = Math.hypot(dx, dy) * M_PER_DEG;
        if (best == null || d < best) best = d;
      }
      let direction: string | null = null;
      if (cx != null && cy != null) {
        const angle = (Math.atan2((zx - cx) * cosLat, zy - cy) * 180) / Math.PI;
        direction = COMPASS[Math.round(((angle + 360) % 360) / 45) % 8];
      }
      return { lon: zx, lat: zy, homes: cell.n, distanceM: best, direction };
    });
}

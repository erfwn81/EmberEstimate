export type RankingKey = "model" | "distance";
export type PopulationKey = "dins" | "regional";

export interface HourLabel {
  utc: string;
  day: string;
  time: string;
}

export interface PopulationMeta {
  key: PopulationKey;
  label: string;
  available: boolean;
}

export interface FireMeta {
  key: string;
  name: string;
  role: string;
  where: string;
  discovered_utc: string;
  populations: PopulationMeta[];
  available: boolean;
}

export interface Meta {
  fires: FireMeta[];
  demo: boolean;
  rankings: Record<RankingKey, string>;
}

/** The /api/replay payload as it travels (matrices are base64). */
export interface ReplayPayload {
  fire: string;
  name: string;
  role: string;
  population: PopulationKey;
  population_label: string;
  hours: HourLabel[];
  buildings: { id: number[]; lon: number[]; lat: number[]; destroyed: number[]; inspected: number[] };
  reached_at: string;
  rankings: Record<RankingKey, string>;
  detections: {
    goes: { t: number; ring: [number, number][] }[];
    viirs: { t: number[]; lon: number[]; lat: number[] };
    known: number[];
  };
  bounds: [number, number, number, number];
}

/** Decoded replay, ready for per-hour lookups. */
export interface Replay extends Omit<ReplayPayload, "reached_at" | "rankings"> {
  n: number;
  /** First hour index at which each home was inside the detected fire area (255 = never). */
  reachedAt: Uint8Array;
  /** hours x homes risk percentile (1-100, 0 = not ranked), row-major. */
  rankings: Record<RankingKey, Uint8Array>;
  /** Homes reached by each hour (cumulative). */
  reachedByHour: number[];
}

export interface ModelSummary {
  label: string;
  auc: number | null;
  recall10: number | null;
  per_hour: { utc: string; auc: number | null }[];
}

export interface PopulationResult {
  buildings: number | null;
  hours_scored: number;
  models: Record<string, ModelSummary>;
}

export interface PrimaryResult {
  difference: number | null;
  ci95: [number, number] | null;
  supported: boolean | null;
}

export interface Results {
  palisades: Record<PopulationKey, PopulationResult | null>;
  eaton: (Partial<Record<PopulationKey, PopulationResult | null>> & { primary?: PrimaryResult }) | null;
  replication: { ours: number; published: number } | null;
  demo: boolean;
}

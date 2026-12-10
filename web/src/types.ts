/** "model" = the default forecast model; "alternative" = the other pooled model (revision 7
 * bundles carry both); "earlier" = the revision 3 model (multi-fire bundles only). */
export type RankingKey = "model" | "alternative" | "earlier" | "distance";
type RankingLabels = Partial<Record<RankingKey, string>> & Record<"model" | "distance", string>;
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
  /** "january" (the January 2025 fires), "earlier" or "test" (held out). */
  group?: string;
  year?: number;
  where: string;
  discovered_utc: string;
  populations: PopulationMeta[];
  available: boolean;
}

export interface Meta {
  fires: FireMeta[];
  demo: boolean;
  rankings: RankingLabels;
}

/** The /api/replay payload as it travels (matrices are base64). */
export interface ReplayPayload {
  fire: string;
  name: string;
  role: string;
  population: PopulationKey;
  population_label: string;
  /** "multi" = leave-one-fire-out scores of the multi-fire model; "legacy" = revision 3. */
  source?: string;
  model_label?: string;
  /** Multi-fire bundles: a label per ranking, the ranking the pages open on and a note. */
  ranking_labels?: Partial<Record<RankingKey, string>>;
  /** Short button names ("New model", "Last round's model") where the bundle sets them. */
  ranking_short?: Partial<Record<RankingKey, string>>;
  default_ranking?: RankingKey;
  ranking_note?: string | null;
  hours: HourLabel[];
  buildings: {
    id: number[];
    lon: number[];
    lat: number[];
    destroyed: number[];
    inspected: number[];
    /** 0 no damage, 1 affected, 2 minor, 3 major, 4 destroyed, 9 not inspected. */
    damage?: number[];
  };
  damage_labels?: Record<string, string>;
  reached_at: string;
  rankings: RankingLabels;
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
  /** Rankings the bundle carries (a missing one falls back to "model" and is never offered). */
  availableRankings: RankingKey[];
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

export interface Interval {
  ci95: [number, number];
  share_above_zero?: number;
}

export interface MultiSummaryModel {
  label: string;
  auc: number | null;
  recall10: number | null;
  ci95: [number, number] | null;
}

export interface MultiFireRow {
  key: string;
  name: string;
  year: number;
  buildings: number;
  destroyed: number;
  hours: number;
  auc: Record<string, number | null | undefined>;
}

export interface MultiPopulation {
  fires: number;
  columns: string[];
  summary: Record<string, MultiSummaryModel>;
  vs_distance: Interval | null;
  vs_earlier: Interval | null;
  per_fire: MultiFireRow[];
  palisades: { key: string; label: string; auc: number | null; recall10: number | null }[];
}

export interface MultiTest {
  fire: string;
  name: string;
  primary: { difference: number | null; ci95: [number, number] | null; supported: boolean | null } | null;
  populations: Partial<
    Record<PopulationKey, { buildings: number; hours: number; models: Record<string, { label: string; auc: number | null; recall10: number | null }> }>
  >;
}

export interface MultiResults {
  selected: string | null;
  selected_label: string | null;
  populations: Partial<Record<PopulationKey, MultiPopulation | null>>;
  test: MultiTest | null;
}

/** Revision 7: the class-balanced model against last round's model and distance. */
export interface R7Metrics {
  short?: string;
  auc: number | null;
  recall10: number | null;
  weighted: number | null;
  early: number | null;
  arrival_recall: number | null;
}

export interface R7Population {
  fires: number;
  summary: Record<string, R7Metrics>;
  per_fire: { key: string; name: string; year: number; destroyed: number; hours: number; auc: Record<string, number | null | undefined> }[];
  vs_previous: Interval | null;
  vs_distance: Interval | null;
}

export interface R7Test {
  fire: string;
  name: string;
  primary: { difference: number; ci95: [number, number]; supported: boolean };
  vs_distance: { difference: number; ci95: [number, number]; supported: boolean };
  populations: Partial<
    Record<PopulationKey, { buildings: number; destroyed: number; hours: number; models: Record<string, R7Metrics>; vs_previous: Interval | null }>
  >;
}

export interface R7Results {
  supported: boolean | null;
  populations: Partial<Record<PopulationKey, R7Population | null>>;
  test: R7Test | null;
}

export interface Results {
  palisades: Record<PopulationKey, PopulationResult | null>;
  eaton: (Partial<Record<PopulationKey, PopulationResult | null>> & { primary?: PrimaryResult }) | null;
  replication: { ours: number; published: number } | null;
  multifire?: MultiResults | null;
  revision7?: R7Results | null;
  demo: boolean;
}

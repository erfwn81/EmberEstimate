/** model = best available warning model; previous = the revision-3 model when a newer one exists. */
export type RankingKey = "model" | "previous" | "distance";
export type PopulationKey = "dins" | "regional";

export interface HourLabel {
  utc: string;
  day: string;
  time: string;
}

/** development: Palisades out-of-fold; test: the registered Eaton test; second_look: Eaton
 * scored again by the revision-4 models after that test (exploratory). */
export type ScoreSource = "development" | "test" | "second_look";

export interface PopulationMeta {
  key: PopulationKey;
  label: string;
  available: boolean;
  source?: ScoreSource | null;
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
  /** Before/after aerial photos can be fetched for a home. */
  photos: boolean;
  rankings: Record<RankingKey, string>;
}

export interface RankingSet<T> {
  model: T;
  distance: T;
  previous?: T;
}

/** The /api/replay payload as it travels (matrices are base64). */
export interface ReplayPayload {
  fire: string;
  name: string;
  role: string;
  population: PopulationKey;
  population_label: string;
  source?: ScoreSource | null;
  /** False for fires without before/after photos (Park). */
  photos?: boolean;
  hours: HourLabel[];
  buildings: { id: number[]; lon: number[]; lat: number[]; destroyed: number[]; inspected: number[] };
  reached_at: string;
  rankings: RankingSet<string>;
  /** Display label and score column of each ranking in this bundle. */
  ranking_labels: Partial<Record<RankingKey, string>>;
  ranking_models: Partial<Record<RankingKey, string>>;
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
  rankings: RankingSet<Uint8Array>;
  /** Rankings present in this bundle, best model first. */
  rankingKeys: RankingKey[];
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

/** Macro AUC difference between two models with its block-bootstrap 95% interval. */
export interface Difference {
  difference: number;
  ci95: [number, number];
  share_above_zero: number | null;
  supported: boolean;
}

export interface AblationRow {
  family: string;
  label: string;
  without: number | null;
  gain: number | null;
}

export interface TunedFold {
  fold: number;
  inner_score: number;
  num_leaves: number;
  learning_rate: number;
  n_estimators: number;
  min_child_samples: number;
  subsample: number;
  colsample_bytree: number;
  reg_lambda: number;
}

/** Protocol revision 4: the new model (registered 2026-12-09). */
export interface R4Result {
  palisades: PopulationResult | null;
  primary: Difference | null;
  same_learner: Difference | null;
  ablation: { previous: number | null; all: number; rows: AblationRow[] } | null;
  tuned: TunedFold[];
  evaluation: string | null;
  eaton: PopulationResult | null;
  eaton_primary: Difference | null;
  reverse: PopulationResult | null;
  /** New model minus the distance ranking (registered secondary). */
  vs_distance?: Difference | null;
  eaton_vs_distance?: Difference | null;
}

/** Protocol revision 5: the Park Fire (2024), scored once by models trained on both LA fires. */
export interface ParkPopulation {
  evaluable: boolean;
  eligible_hours: number;
  hours_scored: number | null;
  buildings: number | null;
  summary: PopulationResult | null;
  primary: Difference | null;
  vs_distance: Difference | null;
  /** Both models refitted without any footprint-derived input (amendment 1). */
  footprint_free: Difference | null;
  footprint_free_auc: { model: number | null; previous: number | null };
  imputed_footprint_share: number | null;
}

export interface ParkResult {
  protocol: string | null;
  scored_at_utc: string | null;
  dins?: ParkPopulation | null;
  regional?: ParkPopulation | null;
}

export interface Results {
  palisades: Record<PopulationKey, PopulationResult | null>;
  eaton: (Partial<Record<PopulationKey, PopulationResult | null>> & { primary?: PrimaryResult }) | null;
  replication: { ours: number; published: number } | null;
  r4?: Partial<Record<PopulationKey, R4Result | null>>;
  park?: ParkResult | null;
  demo: boolean;
}

export interface SourceRow {
  name: string;
  provider: string;
  what: string;
  resolution: string;
  time: string;
  use: string;
  license: string;
}

export interface PopulationSummary {
  homes: number;
  inspected: number;
  destroyed: number;
  not_destroyed: number;
  damage: Record<string, number>;
  blocks: number;
  hours: number;
  first_hour: HourLabel;
  last_hour: HourLabel;
  at_risk_first_hour: number;
  at_risk_first_hour_destroyed: number;
  rows: number;
}

export interface FireData {
  name: string;
  role: string;
  where: string;
  populations: Record<PopulationKey, PopulationSummary | null>;
}

export interface FoldRow {
  fold: number;
  blocks: number;
  homes: number;
  destroyed: number;
  rows: number;
}

export interface BlockCell {
  block: string;
  fold: number;
  homes: number;
  destroyed: number;
  ring: [number, number][];
}

export interface FeatureRow {
  name: string;
  group: string;
  unit: string;
  description: string;
  missing: number;
  median_destroyed: number | null;
  median_survived: number | null;
  auc: number | null;
  /** Added by protocol revision 4 (used only by the new model). */
  new?: boolean;
}

export interface HourRow {
  hour: HourLabel;
  ahead: number;
  destroyed: number;
  eligible: boolean;
  auc_new?: number | null;
  auc_model: number | null;
  auc_distance: number | null;
}

export interface GalleryItem {
  fire: string;
  name: string;
  population: PopulationKey;
  index: number;
  destroyed: number;
}

export interface DataSummary {
  sources: SourceRow[];
  fires: Record<string, FireData>;
  split: { folds: FoldRow[]; blocks: BlockCell[] } | null;
  features: FeatureRow[];
  hours: HourRow[];
  sample: {
    columns: string[];
    rows: { hour: string; values: (number | null)[]; score: number | null; destroyed: number }[];
    /** Score column shown: R4_lgbm when the new model exists, else SD_hgb. */
    score_model?: string | null;
  };
  gallery: GalleryItem[];
  demo: boolean;
}

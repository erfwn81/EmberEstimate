/** One place for the colours shared by the map, legend and charts.
 *  Home colours were checked with the dataviz validator (all pairs, light surface): warned, watch,
 *  lower risk and not destroyed clear the colour-blind and normal-vision separation floors. */
export const COLORS = {
  warned: "#6a4ce2",
  watch: "#a58cf5",
  ahead: "#b8c2cf",
  reached: "#a8a29e",
  goesFill: "#f97316",
  goesLine: "#ea580c",
  viirs: "#dc2626",
  destroyed: "#111827",
  survived: "#0aa86a",
  uninspected: "#d6d3d1",
} as const;

/** Model line colours: dataviz validator, all four pairs, light surface (CVD and normal vision
 *  pass). The newest warning model keeps the violet of the warning list on the map. */
export const MODEL_COLORS: Record<string, string> = {
  R4_lgbm: "#6a4ce2",
  SD_hgb: "#ec4647",
  S_hgb: "#00b894",
  distance_rank: "#f2a600",
};

export const MODEL_SHORT: Record<string, string> = {
  R4_lgbm: "New model",
  SD_hgb: "Previous model",
  S_hgb: "Buildings only",
  distance_rank: "Distance only",
};

export const MODEL_DETAIL: Record<string, string> = {
  R4_lgbm: "Tuned boosting; adds greenery, burning neighbours and fire shape",
  SD_hgb: "Buildings, live fire detections and wind",
  S_hgb: "Buildings and terrain, no fire data",
  distance_rank: "Closest to the detected fire first",
};

/** Cross-validation map: blocks used for training vs the block group held out in a round. */
export const SPLIT_COLORS = { train: "#257de0", heldOut: "#f47230", test: "#f47230" } as const;

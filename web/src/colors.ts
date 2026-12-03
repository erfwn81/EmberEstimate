/** One place for the colours shared by the map, legend and charts. */
export const COLORS = {
  warned: "#6a4ce2",
  ahead: "#64748b",
  reached: "#78716c",
  goesFill: "#f97316",
  goesLine: "#ea580c",
  viirs: "#dc2626",
  destroyed: "#111827",
  survived: "#0ea5e9",
  uninspected: "#d6d3d1",
} as const;

/** Model line colours (validated for colour-blind separation, all pairs). */
export const MODEL_COLORS: Record<string, string> = {
  SD_hgb: "#6a4ce2",
  S_hgb: "#00b894",
  distance_rank: "#f2a600",
};

export const MODEL_SHORT: Record<string, string> = {
  SD_hgb: "Warning model",
  S_hgb: "Buildings only",
  distance_rank: "Distance only",
};

export const MODEL_DETAIL: Record<string, string> = {
  SD_hgb: "Uses the buildings, live fire detections and wind",
  S_hgb: "Uses the buildings and terrain, no fire data",
  distance_rank: "Closest to the detected fire first",
};

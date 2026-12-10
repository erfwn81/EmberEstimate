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

/** Compare page: the same two colours mean "destroyed" and "survived" on both maps. */
export const COMPARE = {
  destroyed: "#b42318",
  damaged: "#f59e0b",
  survived: "#2b8cbe",
  uninspected: "#bdb6ae",
  reached: "#a8a29e",
  // Agreement view
  hit: "#b42318",
  falseAlarm: "#7c3aed",
  missed: "#f59e0b",
  calm: "#9ecae1",
} as const;

/**
 * Compare page risk shades, lowest to highest: bottom 25%, 25-50%, 50-75%, 75-90%, top 10% of
 * the homes still ahead (the bands line up with the 10/25/50% warning-list choices).
 */
export const RISK_BANDS = [
  { from: 1, color: "#4575b4", label: "Bottom 25%" },
  { from: 26, color: "#91bfdb", label: "25–50%" },
  { from: 51, color: "#fdae61", label: "Top 50%" },
  { from: 76, color: "#f46d43", label: "Top 25%" },
  { from: 91, color: "#a50026", label: "Top 10%" },
] as const;

export const MULTI_COLORS: Record<string, string> = {
  V4_ensemble: "#6a4ce2",
  V4_hgb: "#6a4ce2",
  V4_logistic: "#6a4ce2",
  R3_palisades: "#00b894",
  distance: "#f2a600",
};

export const MULTI_SHORT: Record<string, string> = {
  V4_ensemble: "New model",
  V4_hgb: "New model",
  V4_logistic: "New model",
  R3_palisades: "Earlier model",
  distance: "Distance only",
};

export const MULTI_DETAIL: Record<string, string> = {
  V4_ensemble: "Trained on the other fires: buildings, live fire detections and wind",
  V4_hgb: "Trained on the other fires: buildings, live fire detections and wind",
  V4_logistic: "Trained on the other fires: buildings, live fire detections and wind",
  R3_palisades: "The first model, trained on the Palisades fire only",
  distance: "Closest to the detected fire first",
};

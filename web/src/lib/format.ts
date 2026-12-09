const integer = new Intl.NumberFormat("en-US");

export const fmtInt = (value: number) => integer.format(value);

export function fmtPct(value: number | null | undefined, digits = 0): string {
  if (value == null || Number.isNaN(value)) return "–";
  return `${(value * 100).toFixed(digits)}%`;
}

export function fmtAuc(value: number | null | undefined): string {
  return value == null || Number.isNaN(value) ? "–" : value.toFixed(2);
}

/** "30 min", "6 h", "6 h 30 min" */
export function fmtElapsed(fromIso: string, toIso: string): string {
  const minutes = Math.max(0, Math.round((Date.parse(toIso) - Date.parse(fromIso)) / 60000));
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  if (h === 0) return `${m} min`;
  return m === 0 ? `${h} h` : `${h} h ${m} min`;
}

/** Signed difference, e.g. "+0.044". */
export function fmtDiff(value: number | null | undefined, digits = 3): string {
  if (value == null || Number.isNaN(value)) return "–";
  return `${value >= 0 ? "+" : "−"}${Math.abs(value).toFixed(digits)}`;
}

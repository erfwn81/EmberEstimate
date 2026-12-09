export type Cell = string | number | boolean | null | undefined;

/** RFC 4180 CSV: quote cells holding a comma, quote or line break. */
export function toCsv(header: string[], rows: Cell[][]): string {
  const cell = (value: Cell) => {
    if (value == null || (typeof value === "number" && Number.isNaN(value))) return "";
    const text = String(value);
    return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
  };
  return [header, ...rows].map((row) => row.map(cell).join(",")).join("\r\n") + "\r\n";
}

/** Save a table as a CSV file in the browser (nothing leaves this computer). */
export function downloadCsv(filename: string, header: string[], rows: Cell[][]) {
  // A byte-order mark makes Excel read the file as UTF-8 (m², °, −).
  const blob = new Blob(["﻿", toCsv(header, rows)], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

import type { FireMeta } from "../types";

const GROUPS: { key: string; label: string }[] = [
  { key: "january", label: "January 2025" },
  { key: "test", label: "Held-out test fire" },
  { key: "earlier", label: "Earlier fires (2018–2024)" },
];

/** Dropdown of every fire, grouped; fires not built on this computer are disabled. */
export function FirePicker({ fires, fire, onFire, className = "" }: {
  fires: FireMeta[]; fire: string; onFire: (fire: string) => void; className?: string;
}) {
  const grouped = GROUPS.map((g) => ({ ...g, fires: fires.filter((f) => (f.group ?? "january") === g.key) }))
    .filter((g) => g.fires.length);
  const label = (f: FireMeta) =>
    `${f.name}${f.year ? ` (${f.year})` : ""}${f.available ? "" : f.role === "test" ? " – test not run yet" : " – not built"}`;
  return (
    <label className={`relative inline-flex items-center ${className}`}>
      <span className="sr-only">Fire</span>
      <select
        value={fire}
        onChange={(event) => onFire(event.target.value)}
        className="w-full appearance-none rounded-full bg-stone-100 py-1.5 pl-3.5 pr-8 text-[13px] font-medium text-stone-800 ring-1 ring-transparent hover:bg-stone-200/70 focus:outline-none focus-visible:ring-2 focus-visible:ring-ember-500"
      >
        {grouped.map((g) => (
          <optgroup key={g.key} label={g.label}>
            {g.fires.map((f) => (
              <option key={f.key} value={f.key} disabled={!f.available}>
                {label(f)}
              </option>
            ))}
          </optgroup>
        ))}
      </select>
      <svg aria-hidden="true" viewBox="0 0 20 20" className="pointer-events-none absolute right-2.5 h-4 w-4 text-stone-500">
        <path d="M5 7.5l5 5 5-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </label>
  );
}

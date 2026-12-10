import type { FireMeta } from "../types";
import { Segmented } from "./Controls";
import { FlameIcon, PrinterIcon } from "./Icons";

export type Tab = "replay" | "results" | "data" | "about";

const TABS: { value: Tab; label: string }[] = [
  { value: "replay", label: "Replay" },
  { value: "results", label: "Results" },
  { value: "data", label: "Data" },
  { value: "about", label: "About" },
];

interface Props {
  tab: Tab;
  onTab: (tab: Tab) => void;
  fires: FireMeta[];
  fire: string;
  onFire: (fire: string) => void;
  demo: boolean;
}

export function TopBar({ tab, onTab, fires, fire, onFire, demo }: Props) {
  const fireOptions = fires.map((f) => ({
    value: f.key,
    label: f.name,
    disabled: !f.available,
    title: f.available ? `${f.name} fire` : `${f.name} is not built on this computer yet`,
  }));
  return (
    <header className="relative z-20 flex h-14 print:hidden shrink-0 items-center gap-3 border-b border-stone-200 bg-white px-4 sm:px-6">
      <div className="flex min-w-0 flex-1 items-center gap-2">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-ember-50 text-ember-600">
          <FlameIcon width={18} height={18} />
        </span>
        <span className="hidden text-[15px] font-semibold tracking-tight text-stone-900 sm:inline">EmberEstimate</span>
        {demo && (
          <span
            className="hidden rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-amber-800 md:inline"
            title="The data on screen are made up, for working on the app"
          >
            Demo data
          </span>
        )}
      </div>

      <nav aria-label="Pages">
        <Segmented value={tab} options={TABS} onChange={onTab} label="Pages" size="sm" />
      </nav>

      <div className="flex min-w-0 flex-1 justify-end">
        {tab === "replay" && fires.length > 0 && (
          <div className="hidden sm:block">
            <Segmented value={fire} options={fireOptions} onChange={onFire} label="Fire" size="sm" />
          </div>
        )}
        {tab !== "replay" && (
          <button
            type="button"
            onClick={() => window.print()}
            className="hidden items-center gap-1.5 rounded-full px-3 py-1.5 text-[13px] font-medium text-stone-600 transition hover:bg-stone-100 hover:text-stone-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ember-500/40 sm:inline-flex"
            title="Print this page or save it as a PDF (choose 'Save as PDF' in the print dialog)"
          >
            <PrinterIcon width={16} height={16} />
            Save as PDF
          </button>
        )}
      </div>
    </header>
  );
}

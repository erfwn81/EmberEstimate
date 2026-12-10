import type { FireMeta } from "../types";
import { Segmented } from "./Controls";
import { FirePicker } from "./FirePicker";
import { FlameIcon } from "./Icons";

export type Tab = "replay" | "compare" | "results" | "about";

const TABS: { value: Tab; label: string }[] = [
  { value: "replay", label: "Replay" },
  { value: "compare", label: "Compare" },
  { value: "results", label: "Results" },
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
  return (
    <header className="relative z-20 flex h-14 shrink-0 items-center gap-3 border-b border-stone-200 bg-white px-4 sm:px-6">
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
        {(tab === "replay" || tab === "compare") && fires.length > 0 && (
          <FirePicker fires={fires} fire={fire} onFire={onFire} className="w-[150px] sm:w-[190px]" />
        )}
      </div>
    </header>
  );
}

import { fmtInt } from "../lib/format";
import type { Zone } from "../lib/hour";

interface Props {
  zones: Zone[];
  warned: number;
  onZone: (zone: Zone) => void;
  onReset: () => void;
}

function distance(m: number | null) {
  if (m == null) return null;
  return m < 950 ? `${Math.max(100, Math.round(m / 100) * 100)} m` : `${(m / 1000).toFixed(1)} km`;
}

export function ZonesPanel({ zones, warned, onZone, onReset }: Props) {
  const largest = zones[0]?.homes ?? 1;
  return (
    <div className="p-4 sm:p-5">
      <p className="text-[13px] leading-snug text-stone-600">
        The <b className="font-semibold text-stone-900">{fmtInt(warned)}</b> homes on the warning list, grouped into areas of about
        1 km. Click an area to zoom in.
      </p>
      {zones.length === 0 ? (
        <div className="mt-3 rounded-xl bg-stone-50 p-3 text-[13px] text-stone-500">No homes on the warning list this hour.</div>
      ) : (
        <ol className="mt-3 space-y-1.5">
          {zones.map((zone, i) => {
            const away = distance(zone.distanceM);
            return (
              <li key={`${zone.lon}:${zone.lat}`}>
                <button
                  type="button"
                  onClick={() => onZone(zone)}
                  className="group flex w-full items-center gap-3 rounded-xl border border-stone-200/80 px-3 py-2 text-left transition hover:border-warn-500/50 hover:bg-warn-100/30 focus-visible:outline focus-visible:outline-2 focus-visible:outline-ember-500"
                >
                  <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-warn-100 text-[12px] font-semibold text-warn-700">
                    {i + 1}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="flex items-baseline justify-between gap-2">
                      <span className="text-[13.5px] font-semibold text-stone-900">{fmtInt(zone.homes)} homes</span>
                      {away && <span className="tabular text-[12px] text-stone-500">{away} from the fire</span>}
                    </span>
                    <span className="mt-1 block h-1 overflow-hidden rounded-full bg-stone-100">
                      <span className="block h-full rounded-full bg-warn-500" style={{ width: `${(zone.homes / largest) * 100}%` }} />
                    </span>
                    {zone.direction && (
                      <span className="mt-1 block text-[11.5px] text-stone-500">{zone.direction} of the fire's centre</span>
                    )}
                  </span>
                </button>
              </li>
            );
          })}
        </ol>
      )}
      <button
        type="button"
        onClick={onReset}
        className="mt-3 text-[12.5px] font-medium text-stone-500 underline-offset-2 hover:text-stone-800 hover:underline"
      >
        Zoom back out
      </button>
    </div>
  );
}

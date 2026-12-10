import type { ReactNode } from "react";

import { Card } from "./Controls";
import { HomeIcon, ListIcon, SatelliteIcon, ShieldIcon } from "./Icons";

export function AboutView() {
  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-3xl px-4 pb-16 pt-8 sm:px-6 sm:pt-12">
        <h1 className="text-2xl font-semibold tracking-tight text-stone-900 sm:text-[28px]">About EmberEstimate</h1>
        <p className="mt-3 text-[15px] leading-relaxed text-stone-600">
          EmberEstimate asks a simple question: while a wildfire is still spreading, can satellite fire detections and
          wind tell us which homes are most at risk in the next hours? The replay shows what such a warning list would
          have looked like, hour by hour, during the January 2025 Los Angeles fires and earlier Southern California
          fires from 2018 to 2024. The model shown for each fire was trained on the other fires, never on that one.
        </p>

        <h2 className="mt-10 text-lg font-semibold text-stone-900">How the replay works</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-3">
          <Step icon={<SatelliteIcon width={18} height={18} />} title="1. Watch the fire">
            Orange squares are where the GOES weather satellite saw fire; red dots are sharper VIIRS hot spots. Only what
            was known at that hour is shown.
          </Step>
          <Step icon={<ListIcon width={18} height={18} />} title="2. Read the list">
            Each hour, the homes still ahead of the fire are ranked. The riskiest 10% turn purple: that is the warning
            list.
          </Step>
          <Step icon={<HomeIcon width={18} height={18} />} title="3. Check it">
            Open <i>Compare</i> to see what the inspectors found next to what the model predicted, or turn on{" "}
            <i>Show what happened</i> on the replay.
          </Step>
        </div>

        <h2 className="mt-10 text-lg font-semibold text-stone-900">Where the data comes from</h2>
        <ul className="mt-3 space-y-2 text-[15px] leading-relaxed text-stone-600">
          <Source name="GOES fire detections">
            NOAA geostationary satellites (GOES-16, -17 or -18, whichever covered California at the time), every 5
            minutes, 2 km pixels.
          </Source>
          <Source name="VIIRS active fire">NOAA hot spots from polar satellites, 375 m, a few passes a day (fires from 2024 on).</Source>
          <Source name="CAL FIRE damage inspections (DINS)">The damage outcome for each inspected home.</Source>
          <Source name="Building footprints">USA Structures footprints, for homes that were not inspected.</Source>
          <Source name="Wind, terrain and fuels">NOAA HRRR wind forecasts, USGS elevation and LANDFIRE fuel maps.</Source>
        </ul>

        <Card className="mt-10 flex items-start gap-4 p-5">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-emerald-50 text-emerald-700">
            <ShieldIcon width={18} height={18} />
          </span>
          <div className="text-sm leading-relaxed text-stone-600">
            <div className="font-medium text-stone-900">Stays on this computer</div>
            The app only answers your own computer and never uploads data. It shows no addresses or owner names. The
            damage data's reuse terms are not confirmed yet, so please keep maps and screenshots private. Only the
            background street map is fetched, from OpenFreeMap (free, no account).
          </div>
        </Card>

        <p className="mt-8 text-[13px] text-stone-400">
          A research prototype, not an emergency tool. In a real fire, follow official evacuation orders.
        </p>
      </div>
    </div>
  );
}

function Step({ icon, title, children }: { icon: ReactNode; title: string; children: ReactNode }) {
  return (
    <Card className="p-5">
      <span className="flex h-9 w-9 items-center justify-center rounded-full bg-ember-50 text-ember-700">{icon}</span>
      <div className="mt-3 text-sm font-medium text-stone-900">{title}</div>
      <p className="mt-1 text-[13px] leading-relaxed text-stone-600">{children}</p>
    </Card>
  );
}

function Source({ name, children }: { name: string; children: ReactNode }) {
  return (
    <li className="flex gap-3">
      <span className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-ember-500" />
      <span>
        <span className="font-medium text-stone-900">{name}.</span> {children}
      </span>
    </li>
  );
}

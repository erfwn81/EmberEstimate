import type { ReactNode } from "react";

import { MODEL_COLORS } from "../colors";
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
          have looked like, hour by hour, during the January 2025 Los Angeles fires.
        </p>

        <h2 className="mt-10 text-lg font-semibold text-stone-900">How the replay works</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-3">
          <Step icon={<SatelliteIcon width={18} height={18} />} title="1. Watch the fire">
            Orange squares are where the GOES-18 satellite saw fire; red dots are sharper VIIRS hot spots. Only what was
            known at that hour is shown.
          </Step>
          <Step icon={<ListIcon width={18} height={18} />} title="2. Read the list">
            Each hour, the homes still ahead of the fire are ranked. The riskiest 10% turn purple: that is the warning
            list.
          </Step>
          <Step icon={<HomeIcon width={18} height={18} />} title="3. Check it">
            As the fire reaches a home, its real outcome appears. <i>Track record</i> counts how many lost homes were on
            the list before the fire arrived; <i>Final damage</i> shows every outcome at once.
          </Step>
        </div>

        <h2 className="mt-10 text-lg font-semibold text-stone-900">The warning models</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-3">
          <ModelBlurb color={MODEL_COLORS.R4_lgbm} name="New model">
            Gradient boosting (LightGBM) tuned without looking at the held-out blocks. On top of the previous inputs it
            reads how green the surroundings were in 2024 aerial photos, how many neighbours the fire has already
            reached, and where the home sits relative to the fire and the wind.
          </ModelBlurb>
          <ModelBlurb color={MODEL_COLORS.SD_hgb} name="Previous model">
            Boosted trees on 24 inputs: the building and its neighbourhood, terrain, wildland fuel, distance to the
            detected fire, how fast it is approaching, and forecast wind and gusts.
          </ModelBlurb>
          <ModelBlurb color={MODEL_COLORS.distance_rank} name="Closest to the fire">
            No model at all: homes closest to the latest detection go first. Any model has to beat this to be useful.
          </ModelBlurb>
        </div>
        <p className="mt-4 text-[13.5px] leading-relaxed text-stone-600">
          Palisades scores come from models that never saw the neighbourhood they score (the Data page shows the
          split). Eaton was held out as a test fire. The July 2024 Park Fire in Northern California is a third, clean
          test: models trained on both Los Angeles fires were frozen with checksums and scored on Park once, and the
          app shows Park only after that score exists. Rules for each test were written down before it was run, and
          results that did not pass are reported as such on the Results page.
        </p>

        <h2 className="mt-10 text-lg font-semibold text-stone-900">Where the data comes from</h2>
        <ul className="mt-3 space-y-2 text-[15px] leading-relaxed text-stone-600">
          <Source name="GOES-18 fire detections">NOAA geostationary satellite, every 5 minutes, 2 km pixels.</Source>
          <Source name="VIIRS active fire">NOAA I-band hot spots from the S-NPP, NOAA-20 and NOAA-21 polar satellites, 375 m, a few passes a day.</Source>
          <Source name="CAL FIRE damage inspections (DINS)">The damage outcome for each inspected home.</Source>
          <Source name="Building footprints">ORNL/FEMA USA Structures, including homes that were not inspected.</Source>
          <Source name="Wind and terrain">NOAA HRRR forecast wind and gusts, USGS elevation, LANDFIRE fuels.</Source>
          <Source name="Aerial photos">USDA NAIP from 2024 (before) and NOAA emergency-response photos from 28 January 2025 (after).</Source>
        </ul>

        <Card className="mt-10 flex items-start gap-4 p-5">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-emerald-50 text-emerald-700">
            <ShieldIcon width={18} height={18} />
          </span>
          <div className="text-sm leading-relaxed text-stone-600">
            <div className="font-medium text-stone-900">Stays on this computer</div>
            The app only answers your own computer and never uploads data. It shows no addresses or owner names. The
            damage data's reuse terms are not confirmed yet, so please keep maps and screenshots private. From the
            internet it fetches only background maps (OpenFreeMap, USGS) and, when you open a home, its aerial photos
            from public USDA and NOAA servers (the request names a small box on the map, nothing else).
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

function ModelBlurb({ color, name, children }: { color: string; name: string; children: ReactNode }) {
  return (
    <Card className="p-5">
      <div className="flex items-center gap-2 text-sm font-medium text-stone-900">
        <span className="h-2.5 w-2.5 rounded-full" style={{ background: color }} />
        {name}
      </div>
      <p className="mt-2 text-[13px] leading-relaxed text-stone-600">{children}</p>
    </Card>
  );
}

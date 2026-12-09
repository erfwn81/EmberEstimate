import { useMemo } from "react";

import type { HourLabel } from "../types";
import { Segmented } from "./Controls";
import { ChevronLeft, ChevronRight, PauseIcon, PlayIcon } from "./Icons";

interface Props {
  hours: HourLabel[];
  hour: number;
  onHour: (hour: number) => void;
  playing: boolean;
  onTogglePlay: () => void;
  speed: string;
  onSpeed: (speed: string) => void;
  reachedByHour: number[];
}

const THUMB = 18; // px, keep in sync with index.css

export function Timeline({ hours, hour, onHour, playing, onTogglePlay, speed, onSpeed, reachedByHour }: Props) {
  const last = Math.max(1, hours.length - 1);
  const fill = `${(hour / last) * 100}%`;

  // Midnight markers (local time) under the slider. The bar sits exactly on midnight; the
  // first day's label is dropped when the first midnight comes too soon for both to fit.
  const days = useMemo(() => {
    const marks = hours.flatMap((h, i) => (i === 0 || h.day !== hours[i - 1].day ? [{ i, day: h.day }] : []));
    return marks.length > 1 && marks[1].i / last < 0.2 ? marks.slice(1) : marks;
  }, [hours, last]);

  const area = useMemo(() => {
    const top = Math.max(1, reachedByHour[reachedByHour.length - 1] ?? 1);
    const points = reachedByHour.map((v, i) => `${i},${(1 - v / top).toFixed(4)}`);
    return `M0,1 L${points.join(" L")} L${reachedByHour.length - 1},1 Z`;
  }, [reachedByHour]);

  const step = (delta: number) => onHour(Math.min(last, Math.max(0, hour + delta)));
  const current = hours[hour];

  return (
    <div className="flex items-center gap-3 sm:gap-4">
      <button
        type="button"
        onClick={onTogglePlay}
        aria-label={playing ? "Pause" : "Play"}
        className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-ember-600 text-white shadow-sm transition hover:bg-ember-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ember-500"
      >
        {playing ? <PauseIcon width={18} height={18} /> : <PlayIcon width={18} height={18} className="ml-0.5" />}
      </button>

      <div className="min-w-0 flex-1">
        <div className="mb-1 flex items-baseline justify-between gap-2">
          <div className="flex items-baseline gap-2">
            <span className="tabular text-[15px] font-semibold text-stone-900">{current?.time}</span>
            <span className="text-[13px] text-stone-500">{current?.day}</span>
          </div>
          <div className="flex items-center gap-0.5">
            <button type="button" aria-label="Previous hour" onClick={() => step(-1)} disabled={hour === 0}
                    className="rounded-md p-1 text-stone-500 hover:bg-stone-100 hover:text-stone-900 disabled:opacity-30">
              <ChevronLeft width={16} height={16} />
            </button>
            <span className="tabular w-16 text-center text-[12px] text-stone-500">
              {hour + 1} / {hours.length}
            </span>
            <button type="button" aria-label="Next hour" onClick={() => step(1)} disabled={hour === last}
                    className="rounded-md p-1 text-stone-500 hover:bg-stone-100 hover:text-stone-900 disabled:opacity-30">
              <ChevronRight width={16} height={16} />
            </button>
          </div>
        </div>

        <div className="relative" style={{ paddingLeft: THUMB / 2, paddingRight: THUMB / 2 }}>
          <svg viewBox={`0 0 ${reachedByHour.length - 1} 1`} preserveAspectRatio="none" className="block h-6 w-full"
               aria-hidden="true">
            <defs>
              <clipPath id="tl-past">
                <rect x="0" y="0" width={hour} height="1" />
              </clipPath>
            </defs>
            <path d={area} fill="#fed7aa" opacity="0.55" />
            <path d={area} fill="#fb923c" opacity="0.55" clipPath="url(#tl-past)" />
          </svg>
        </div>
        <input
          type="range"
          className="timeline -mt-1 block"
          min={0}
          max={last}
          step={1}
          value={hour}
          onChange={(event) => onHour(Number(event.target.value))}
          style={{ ["--fill" as string]: fill }}
          aria-label="Hour"
          aria-valuetext={current ? `${current.day}, ${current.time}` : undefined}
        />
        <div className="relative mt-0.5 h-4 text-[11px] text-stone-400"
             style={{ marginLeft: THUMB / 2, marginRight: THUMB / 2 }}>
          {days.map(({ i, day }) => {
            const share = i / last;
            const flip = share > 0.8; // near the end: label to the left of its bar
            return (
              <span key={i} className="absolute whitespace-nowrap"
                    style={{ left: `${share * 100}%`, transform: flip ? "translateX(-100%)" : "none" }}>
                {i === 0 ? day : flip ? `${day} |` : `| ${day}`}
              </span>
            );
          })}
        </div>
      </div>

      <div className="hidden shrink-0 md:block">
        <Segmented
          value={speed}
          onChange={onSpeed}
          label="Playback speed"
          size="sm"
          options={[{ value: "1", label: "1×" }, { value: "2", label: "2×" }, { value: "4", label: "4×" }]}
        />
      </div>
    </div>
  );
}

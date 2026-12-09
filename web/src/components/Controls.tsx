import type { ReactNode } from "react";

import { type Cell, downloadCsv } from "../lib/csv";
import { DownloadIcon } from "./Icons";

export interface Option<T extends string> {
  value: T;
  label: ReactNode;
  disabled?: boolean;
  title?: string;
}

interface SegmentedProps<T extends string> {
  value: T;
  options: Option<T>[];
  onChange: (value: T) => void;
  label: string;
  /** Stretch to the parent's width with equal segments. */
  block?: boolean;
  size?: "sm" | "md";
}

export function Segmented<T extends string>({ value, options, onChange, label, block, size = "md" }: SegmentedProps<T>) {
  const pad = size === "sm" ? "px-3 py-1 text-[13px]" : "px-4 py-1.5 text-sm";
  return (
    <div
      role="group"
      aria-label={label}
      className={`${block ? "grid w-full" : "inline-flex"} rounded-full bg-stone-100 p-1`}
      style={block ? { gridTemplateColumns: `repeat(${options.length}, minmax(0, 1fr))` } : undefined}
    >
      {options.map((option) => {
        const selected = option.value === value;
        return (
          <button
            key={option.value}
            type="button"
            aria-pressed={selected}
            disabled={option.disabled}
            title={option.title}
            onClick={() => onChange(option.value)}
            className={`${pad} whitespace-nowrap rounded-full font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-ember-500 ${
              selected
                ? "bg-white text-stone-900 shadow-sm ring-1 ring-stone-200/70"
                : "text-stone-500 hover:text-stone-800"
            } disabled:cursor-not-allowed disabled:text-stone-300 disabled:hover:text-stone-300`}
          >
            {option.label}
          </button>
        );
      })}
    </div>
  );
}

interface SwitchProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label: ReactNode;
  description?: ReactNode;
}

export function Switch({ checked, onChange, label, description }: SwitchProps) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className="group flex w-full items-start gap-3 rounded-xl text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ember-500"
    >
      <span
        className={`relative mt-0.5 inline-flex h-5 w-9 shrink-0 rounded-full transition-colors ${
          checked ? "bg-stone-900" : "bg-stone-300 group-hover:bg-stone-400"
        }`}
      >
        <span
          className={`absolute top-0.5 h-4 w-4 rounded-full bg-white shadow transition-transform ${
            checked ? "translate-x-[18px]" : "translate-x-0.5"
          }`}
        />
      </span>
      <span className="min-w-0">
        <span className="block text-sm font-medium text-stone-900">{label}</span>
        {description && <span className="mt-0.5 block text-[13px] leading-snug text-stone-500">{description}</span>}
      </span>
    </button>
  );
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-2xl border border-stone-200/80 bg-white shadow-card ${className}`}>{children}</div>;
}

export function Spinner({ label }: { label: string }) {
  return (
    <div className="flex h-full items-center justify-center" role="status">
      <div className="flex items-center gap-3 text-sm text-stone-500">
        <span className="h-4 w-4 animate-spin rounded-full border-2 border-stone-300 border-t-ember-600" />
        {label}
      </div>
    </div>
  );
}

export function Notice({ icon, title, children }: { icon?: ReactNode; title: string; children: ReactNode }) {
  return (
    <div className="flex h-full items-center justify-center p-4">
      <Card className="max-w-md p-6 text-center">
        {icon && <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-stone-100 text-stone-500">{icon}</div>}
        <h2 className="text-base font-semibold text-stone-900">{title}</h2>
        <div className="mt-2 text-sm leading-relaxed text-stone-600">{children}</div>
      </Card>
    </div>
  );
}

/** Small "CSV" button that saves a table (built on click, so it costs nothing until used). */
export function CsvButton({ filename, table }: { filename: string; table: () => { header: string[]; rows: Cell[][] } }) {
  return (
    <button
      type="button"
      onClick={() => {
        const { header, rows } = table();
        downloadCsv(filename, header, rows);
      }}
      title="Download this table as a CSV file"
      className="inline-flex shrink-0 items-center gap-1.5 rounded-full border border-stone-200 bg-white px-3 py-1 text-[12.5px] font-medium text-stone-600 hover:border-stone-300 hover:text-stone-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-ember-500"
    >
      <DownloadIcon width={14} height={14} />
      CSV
    </button>
  );
}

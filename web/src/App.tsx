import { useEffect, useState } from "react";

import { api } from "./api";
import { AboutView } from "./components/AboutView";
import { DataView } from "./components/DataView";
import { Notice, Spinner } from "./components/Controls";
import { ReplayView } from "./components/ReplayView";
import { ResultsView } from "./components/ResultsView";
import { type Tab, TopBar } from "./components/TopBar";
import type { Meta } from "./types";

const TABS: Tab[] = ["replay", "results", "data", "about"];
const tabFromHash = (): Tab => {
  const hash = window.location.hash.slice(1) as Tab;
  return TABS.includes(hash) ? hash : "replay";
};

export default function App() {
  const [tab, setTab] = useState<Tab>(tabFromHash);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [fire, setFire] = useState("palisades");

  useEffect(() => {
    api.meta().then(
      (m) => {
        setMeta(m);
        const first = m.fires.find((f) => f.available);
        if (first) setFire(first.key);
      },
      (reason: Error) => setError(reason.message),
    );
    const onHash = () => setTab(tabFromHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const changeTab = (next: Tab) => {
    window.history.replaceState(null, "", `#${next}`);
    setTab(next);
  };

  return (
    <div className="flex h-full flex-col print:block print:h-auto">
      <TopBar tab={tab} onTab={changeTab} fires={meta?.fires ?? []} fire={fire} onFire={setFire} demo={meta?.demo ?? false} />
      <main className="relative min-h-0 flex-1">
        {error ? (
          <Notice title="The app's server is not answering">
            Start it with <code className="rounded bg-stone-100 px-1">python scripts/run_app.py</code> and reload. ({error})
          </Notice>
        ) : !meta ? (
          <Spinner label="Starting…" />
        ) : (
          <>
            {/* The replay stays mounted so the map and the chosen hour survive tab switches. */}
            <div className={tab === "replay" ? "absolute inset-0" : "hidden"}>
              <ReplayView meta={meta} fire={fire} onFire={setFire} active={tab === "replay"} />
            </div>
            {tab === "results" && <ResultsView />}
            {tab === "data" && <DataView />}
            {tab === "about" && <AboutView />}
          </>
        )}
      </main>
    </div>
  );
}

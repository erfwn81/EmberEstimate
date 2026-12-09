import { decodeReplay } from "./lib/decode";
import type { DataSummary, Meta, PopulationKey, Replay, ReplayPayload, Results } from "./types";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function getJson<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) {
    let detail = response.statusText;
    try {
      detail = (await response.json()).detail ?? detail;
    } catch {
      /* not JSON */
    }
    throw new ApiError(response.status, detail);
  }
  return response.json() as Promise<T>;
}

// Replays are a few MB decoded; keep the ones already opened so switching back is instant.
const replayCache = new Map<string, Promise<Replay>>();

export const api = {
  meta: () => getJson<Meta>("/api/meta"),
  results: () => getJson<Results>("/api/results"),
  data: () => getJson<DataSummary>("/api/data"),
  replay(fire: string, population: PopulationKey): Promise<Replay> {
    const key = `${fire}/${population}`;
    let pending = replayCache.get(key);
    if (!pending) {
      pending = getJson<ReplayPayload>(`/api/replay/${fire}?population=${population}`).then(decodeReplay);
      pending.catch(() => replayCache.delete(key));
      replayCache.set(key, pending);
    }
    return pending;
  },
};

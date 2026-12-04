import { useEffect, useSyncExternalStore } from "react";
import { applyLiveMuseum, getLiveState, getMuseumVersion, subscribeMuseum } from "@/data/museum";
import { getExhibition } from "@/lib/api";

/**
 * Re-renders the calling component when the live museum replaces the static content.
 * The server and the first client render always see the static file (no hydration mismatch).
 */
export function useMuseumData() {
  useSyncExternalStore(subscribeMuseum, getMuseumVersion, () => 0);
  return {
    liveState: useSyncExternalStore(subscribeMuseum, getLiveState, () => "static" as const),
  };
}

let started = false;

/** Loads the backend's live museum once per page load (approved proposals and corrections). */
export function useLoadLiveMuseum() {
  useEffect(() => {
    if (started) return;
    started = true;
    getExhibition()
      .then((data) => applyLiveMuseum(data))
      .catch(() => applyLiveMuseum(null));
  }, []);
}

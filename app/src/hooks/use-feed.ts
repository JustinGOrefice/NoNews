import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

import { type Article, type Category, fetchFeed } from '@/lib/api';
import { rank, type Ranked, useInterests } from '@/lib/interests';

/** A section shows the last few days, then ends: "You're caught up" (Philosophy 2.4). */
export const RECENT_DAYS = 3;
const RECENT_LIMIT = 100;
const EARLIER_PAGE = 20;

type State = {
  recent: Article[];
  earlier: Article[];
  /** Where the recent window starts; earlier pages load from before it. */
  since: string;
  hasEarlier: boolean;
  loading: boolean;
  refreshing: boolean;
  loadingEarlier: boolean;
  error: string | null;
  /** Loading older stories failed; the stories already shown stay. */
  earlierFailed: boolean;
};

const initial: State = {
  recent: [],
  earlier: [],
  since: '',
  hasEarlier: true,
  loading: true,
  refreshing: false,
  loadingEarlier: false,
  error: null,
  earlierFailed: false,
};

export function useFeed(category: Category) {
  const [state, setState] = useState<State>(initial);
  const inFlight = useRef<AbortController | null>(null);
  const interests = useInterests();
  const region = interests.region;

  const start = useCallback(() => {
    inFlight.current?.abort();
    const controller = new AbortController();
    inFlight.current = controller;
    return controller;
  }, []);

  /** Load the recent window. The caller has already set `loading` or `refreshing`. */
  const load = useCallback(async () => {
    const controller = start();
    const since = new Date(Date.now() - RECENT_DAYS * 24 * 3600 * 1000).toISOString();
    try {
      const page = await fetchFeed(
        category,
        { since, limit: RECENT_LIMIT, region },
        controller.signal
      );
      setState({ ...initial, recent: page.items, since, loading: false });
    } catch (e) {
      if (controller.signal.aborted) return;
      setState((s) => ({
        ...s,
        loading: false,
        refreshing: false,
        error: e instanceof Error ? e.message : 'Something went wrong',
      }));
    }
  }, [category, region, start]);

  // Runs again when the reader changes region: local stories come and go.
  useEffect(() => {
    load();
    return () => inFlight.current?.abort();
  }, [load]);

  const refresh = useCallback(() => {
    setState((s) => ({ ...s, error: null, refreshing: true }));
    load();
  }, [load]);

  /** One more page of older stories, on the reader's tap. Never loads by itself. */
  const showEarlier = useCallback(async () => {
    if (state.loadingEarlier || state.loading || state.refreshing || !state.hasEarlier) return;
    const oldest = state.earlier.at(-1) ?? state.recent.at(-1);
    // The oldest recent story, or the window's start when nothing is recent.
    const before = oldest?.published_at ?? state.since;
    const controller = start();
    setState((s) => ({ ...s, loadingEarlier: true, earlierFailed: false }));
    try {
      const page = await fetchFeed(
        category,
        { before, limit: EARLIER_PAGE, region },
        controller.signal
      );
      setState((s) => ({
        ...s,
        earlier: [...s.earlier, ...page.items],
        hasEarlier: page.items.length === EARLIER_PAGE,
        loadingEarlier: false,
      }));
    } catch {
      if (!controller.signal.aborted) {
        setState((s) => ({ ...s, loadingEarlier: false, earlierFailed: true }));
      }
    }
  }, [category, region, state, start]);

  const ranked: Ranked[] = useMemo(() => rank(state.recent, interests), [state.recent, interests]);

  return { ...state, ranked, refresh, showEarlier };
}

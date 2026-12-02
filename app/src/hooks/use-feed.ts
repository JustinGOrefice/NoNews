import { useCallback, useEffect, useRef, useState } from 'react';

import { type Article, type Category, fetchFeed } from '@/lib/api';

type State = {
  items: Article[];
  cursor: string | null;
  loading: boolean;
  refreshing: boolean;
  loadingMore: boolean;
  error: string | null;
};

const initial: State = {
  items: [],
  cursor: null,
  loading: true,
  refreshing: false,
  loadingMore: false,
  error: null,
};

export function useFeed(category: Category) {
  const [state, setState] = useState<State>(initial);
  const inFlight = useRef<AbortController | null>(null);

  const load = useCallback(
    async (mode: 'initial' | 'refresh' | 'more', cursor: string | null = null) => {
      inFlight.current?.abort();
      const controller = new AbortController();
      inFlight.current = controller;
      setState((s) => ({
        ...s,
        error: null,
        loading: mode === 'initial',
        refreshing: mode === 'refresh',
        loadingMore: mode === 'more',
      }));
      try {
        const page = await fetchFeed(category, cursor, controller.signal);
        setState((s) => ({
          ...s,
          items: mode === 'more' ? [...s.items, ...page.items] : page.items,
          cursor: page.next_cursor,
          loading: false,
          refreshing: false,
          loadingMore: false,
        }));
      } catch (e) {
        if (controller.signal.aborted) return;
        setState((s) => ({
          ...s,
          loading: false,
          refreshing: false,
          loadingMore: false,
          error: e instanceof Error ? e.message : 'Something went wrong',
        }));
      }
    },
    [category]
  );

  useEffect(() => {
    load('initial');
    return () => inFlight.current?.abort();
  }, [load]);

  const refresh = useCallback(() => load('refresh'), [load]);
  const loadMore = useCallback(() => {
    if (state.cursor && !state.loadingMore && !state.loading) load('more', state.cursor);
  }, [load, state.cursor, state.loadingMore, state.loading]);

  return { ...state, refresh, loadMore };
}

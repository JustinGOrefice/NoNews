import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { AppState } from 'react-native';

import {
  type Article,
  type Category,
  cursorAfter,
  fetchFeed,
  fetchResults,
  listedAt,
  type RequestOptions,
} from '@/lib/api';
import { type Interests, interestsReady, rank, type Ranked, useInterests } from '@/lib/interests';
import { keepFeed, readKeptFeed, remember } from '@/lib/kept-feeds';

/**
 * A section shows the last few days, then ends: "You're caught up" (Philosophy 2.4). Good News
 * goes back further: few stories report a real result, and they don't go out of date in days
 * (#340).
 */
export const RECENT_DAYS: Record<Category, number> = {
  decisions: 3,
  good_news: 14,
  deep_dives: 3,
  sports: 3,
};
/** The most stories the API sends at once (backend api.py). */
const RECENT_LIMIT = 100;
const EARLIER_PAGE = 20;
const HOUR_MS = 3600 * 1000;
/** Stories older than this reload when the reader comes back to the app or the section (#169). */
export const STALE_AFTER_MS = 15 * 60 * 1000;

/**
 * Where a section's recent window starts, rounded down to the hour. Every load in the
 * same hour asks for the same URL, so an answer the device kept can be used again (#109).
 */
export function recentSince(category: Category, now: number): string {
  const start = now - RECENT_DAYS[category] * 24 * HOUR_MS;
  return new Date(Math.floor(start / HOUR_MS) * HOUR_MS).toISOString();
}

type State = {
  recent: Article[];
  /** Sports only: recent final scores in every results league, before keeping followed teams. */
  results: Article[];
  earlier: Article[];
  /** Where the recent window starts; earlier pages load from before it. */
  since: string;
  hasEarlier: boolean;
  loading: boolean;
  refreshing: boolean;
  loadingEarlier: boolean;
  error: string | null;
  /** When loading last failed, in ms: the kept-feed note gives the stories' age then. */
  errorAt: number | null;
  /** Loading older stories failed; the stories already shown stay. */
  earlierFailed: boolean;
  /** Which feed the stories are, "category|region": another region's are never shown. */
  shownFor: string;
  /** When the server sent the stories shown, in ms; null before there are any. */
  updatedAt: number | null;
  /** The stories are the feed kept on the device, not yet replaced by the server's (#108). */
  stale: boolean;
  /**
   * When the newest story in any section was listed, as the server last said (FeedPage), or
   * null: for "No new stories since …" (#270).
   */
  newest: string | null;
  /** The day to call it, when the server named one (#380). */
  newestDay: string | null;
};

const initial: State = {
  recent: [],
  results: [],
  earlier: [],
  since: '',
  hasEarlier: true,
  loading: true,
  refreshing: false,
  loadingEarlier: false,
  error: null,
  errorAt: null,
  earlierFailed: false,
  shownFor: '',
  updatedAt: null,
  stale: false,
  newest: null,
  newestDay: null,
};

/** Followed teams' games, merged into a section's stories, in the feed's order (listed_at). */
export function withTeamResults(recent: Article[], results: Article[], i: Interests): Article[] {
  const teams = new Set(i.follow.filter((x) => x.startsWith('team:')).map((x) => x.slice(5)));
  const games = results.filter((r) => (r.teams ?? []).some((t) => teams.has(t)));
  if (games.length === 0) return recent;
  return [...recent, ...games].sort((a, b) => listedAt(b).localeCompare(listedAt(a)));
}

/** Where the stories after the ones `shown` start: with none, before the window's start. */
function cursorBelow(shown: Article[], since: string): string {
  const last = shown.at(-1);
  return last ? cursorAfter(last) : since;
}

/**
 * The earlier stories a reader has opened, asked for again (#385): from the end of the `recent`
 * window, wherever it starts by now, down to when `oldest` was listed. Each request goes on from
 * the last, so no story is missed or comes twice.
 */
async function reloadEarlier(
  feed: { category: Category; since: string; region: string | null },
  recent: Article[],
  oldest: Article,
  options: RequestOptions
): Promise<Article[]> {
  const earlier: Article[] = [];
  let more = true;
  while (more) {
    const before = cursorBelow([...recent, ...earlier], feed.since);
    const { items } = await fetchFeed(
      feed.category,
      { since: listedAt(oldest), before, limit: RECENT_LIMIT, region: feed.region },
      options
    );
    earlier.push(...items);
    more = items.length === RECENT_LIMIT;
  }
  return earlier;
}

const followsTeams = (i: Interests) => i.follow.some((x) => x.startsWith('team:'));

export function useFeed(category: Category) {
  const [state, setState] = useState<State>(initial);
  const inFlight = useRef<AbortController | null>(null);
  const interests = useInterests();
  const ready = interestsReady();
  const region = interests.region;
  // Final scores go only to readers who follow a team, so only they ask for them.
  const wantsResults = category === 'sports' && followsTeams(interests);

  const start = useCallback(() => {
    inFlight.current?.abort();
    const controller = new AbortController();
    inFlight.current = controller;
    return controller;
  }, []);

  /**
   * Load the recent window. The caller has already set `loading` or `refreshing`. `fresh` skips
   * any copy the device's HTTP cache kept, so a pull to refresh always asks the server.
   *
   * While the server answers, the section shows the feed kept on the device, if it has one for
   * this region (#108). The server's answer replaces it whole, so a story retracted since leaves.
   *
   * With `oldest`, the earlier stories down to that one are loaded again too, and all of them
   * replaced together (#385). Without it, the section starts over with only the recent window.
   */
  const load = useCallback(
    async (fresh = false, oldest?: Article) => {
      const controller = start();
      const since = recentSince(category, Date.now());
      const options = { signal: controller.signal, fresh };
      const shownFor = `${category}|${region ?? ''}`;
      // Scores are extra: if they fail to load, the section still shows its stories.
      const request = Promise.all([
        fetchFeed(category, { since, limit: RECENT_LIMIT, region }, options),
        wantsResults
          ? fetchResults(since, options).then(
              (r) => r.items,
              () => []
            )
          : Promise.resolve([]),
      ]);
      // Awaited below; this only keeps a failure that comes first from being reported unhandled.
      request.catch(() => {});

      const kept = await readKeptFeed(category, region, Date.now());
      if (controller.signal.aborted) return;
      // Stories already shown for this feed are at least as new. Another feed's never stay.
      setState((s) => {
        if (s.shownFor === shownFor) return s;
        if (!kept) return { ...initial, shownFor };
        return {
          ...initial,
          recent: kept.recent,
          results: kept.results,
          since: kept.since,
          loading: false,
          shownFor,
          updatedAt: kept.at,
          stale: true,
          newest: kept.newest ?? null,
          newestDay: kept.newestDay ?? null,
        };
      });

      try {
        const [page, results] = await request;
        const at = Date.now();
        const earlier = oldest
          ? await reloadEarlier({ category, since, region }, page.items, oldest, options)
          : [];
        // An API from before #270 doesn't say: then nothing is said about it.
        const newest = page.newest_story_at ?? null;
        const newestDay = page.newest_story_day ?? null;
        keepFeed(category, { region, at, since, recent: page.items, results, newest, newestDay });
        remember(earlier);
        setState((s) => ({
          ...initial,
          recent: page.items,
          results,
          earlier,
          since,
          // They end where they did, so what's below them is as it was.
          hasEarlier: oldest ? s.hasEarlier : initial.hasEarlier,
          loading: false,
          shownFor,
          updatedAt: at,
          newest,
          newestDay,
        }));
      } catch (e) {
        if (controller.signal.aborted) return;
        setState((s) => ({
          ...s,
          loading: false,
          refreshing: false,
          // This load cancelled any earlier page loading: its link comes back (#185).
          loadingEarlier: false,
          error: e instanceof Error ? e.message : 'Something went wrong',
          errorAt: Date.now(),
        }));
      }
    },
    [category, region, wantsResults, start]
  );

  // Waits for the reader's stored interests: loading before them would ask for no region, then
  // again for theirs (#139). Runs again when the reader changes region (local stories come and
  // go) or starts or stops following teams.
  useEffect(() => {
    if (!ready) return;
    load();
    return () => inFlight.current?.abort();
  }, [load, ready]);

  const refresh = useCallback(() => {
    setState((s) => ({ ...s, error: null, refreshing: true }));
    load(true);
  }, [load]);

  // A section loads once, when first shown: one left in the background overnight would still
  // show yesterday's stories (#169). Coming back to the app or to the section reloads stories
  // more than STALE_AFTER_MS old, keeping them up meanwhile, and keeps the earlier stories the
  // reader has opened (#385). Read through refs, so it's the same function every render: a failed
  // reload doesn't set off another.
  const current = useRef({ state, load });
  current.current = { state, load };
  /** That reload is in flight. It sets no state while it runs: nothing else may cancel it. */
  const revalidating = useRef(false);
  const revalidate = useCallback(() => {
    const { state: s, load: reload } = current.current;
    // Also while a kept feed is up and its first check hasn't answered (a failed one may retry).
    const checkingKept = s.stale && s.error === null;
    const busy =
      s.loading || s.refreshing || s.loadingEarlier || checkingKept || revalidating.current;
    if (busy || s.updatedAt === null || Date.now() - s.updatedAt < STALE_AFTER_MS) return;
    revalidating.current = true;
    void reload(true, s.earlier.at(-1)).finally(() => {
      revalidating.current = false;
    });
  }, []);
  useEffect(() => {
    const sub = AppState.addEventListener('change', (next) => {
      if (next === 'active') revalidate();
    });
    return () => sub.remove();
  }, [revalidate]);

  /** One more page of older stories, on the reader's tap. Never loads by itself. */
  /**
   * A kept feed is shown and the server hasn't answered yet. Older pages wait: loading one would
   * cancel that request and leave the kept stories up as if they were current.
   */
  const checking = state.stale && state.error === null;

  const showEarlier = useCallback(async () => {
    const busy =
      state.loadingEarlier || state.loading || state.refreshing || checking || revalidating.current;
    if (busy || !state.hasEarlier) return;
    const before = cursorBelow([...state.recent, ...state.earlier], state.since);
    const controller = start();
    setState((s) => ({ ...s, loadingEarlier: true, earlierFailed: false }));
    try {
      const page = await fetchFeed(
        category,
        { before, limit: EARLIER_PAGE, region },
        { signal: controller.signal }
      );
      remember(page.items);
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
  }, [category, region, state, checking, start]);

  const ranked: Ranked[] = useMemo(
    () => rank(withTeamResults(state.recent, state.results, interests), interests),
    [state.recent, state.results, interests]
  );

  return { ...state, checking, ranked, refresh, revalidate, showEarlier };
}

import AsyncStorage from '@react-native-async-storage/async-storage';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import { AppState, type AppStateStatus } from 'react-native';

import type { Article, FeedPage, RequestOptions } from '@/lib/api';
import type { Interests } from '@/lib/interests';
import type { KeptFeed } from '@/lib/kept-feeds';

import { article } from '../../test/article';
import { fresh } from '../../test/fresh';

// Not on the hour: the window starts three days ago, rounded down to the hour.
const NOW = Date.parse('2026-12-04T12:34:56.789Z');
const THREE_DAYS_AGO = '2026-12-01T12:00:00.000Z';

type Window = { since?: string; before?: string; limit: number; region?: string | null };

/** `newest`: the server's newest story in any section (#270); left out, an API from before. */
function load(
  answer: (w: Window) => Promise<Article[]>,
  scores: () => Promise<Article[]> = async () => [],
  newest?: string | null
) {
  const fetchFeed = jest.fn(
    async (_c: string, w: Window, _o?: RequestOptions): Promise<FeedPage> => ({
      items: await answer(w),
      next_cursor: null,
      ...(newest === undefined ? {} : { newest_story_at: newest }),
    })
  );
  const fetchResults = jest.fn(async (_since: string, _o?: RequestOptions) => ({
    items: await scores(),
  }));
  const { mod, storage } = fresh(() => {
    jest.doMock('@/lib/api', () => ({
      cursorAfter: jest.requireActual<typeof import('@/lib/api')>('@/lib/api').cursorAfter,
      listedAt: jest.requireActual<typeof import('@/lib/api')>('@/lib/api').listedAt,
      fetchFeed,
      fetchResults,
    }));
    return {
      feed: require('./use-feed') as typeof import('./use-feed'),
      interests: require('@/lib/interests') as typeof import('@/lib/interests'),
      kept: require('@/lib/kept-feeds') as typeof import('@/lib/kept-feeds'),
    };
  });
  return { ...mod, storage, fetchFeed, fetchResults };
}

const RESULTS = { id: 'results-nba', name: 'NBA results', kind: 'results' as const };
const game = (id: string, teams: string[], published_at: string) =>
  article(id, { category: 'sports', source_id: RESULTS.id, source: RESULTS, teams, published_at });

const page = (prefix: string, n: number, from = '2026-11-30') =>
  Array.from({ length: n }, (_, i) =>
    article(`${prefix}${i}`, { published_at: `${from}T${String(23 - i).padStart(2, '0')}:00:00Z` })
  );

beforeEach(async () => {
  jest.spyOn(Date, 'now').mockReturnValue(NOW);
  // Device storage outlives fresh() within a file: each test starts with nothing kept.
  await AsyncStorage.clear();
});
afterEach(() => jest.restoreAllMocks());

describe('useFeed', () => {
  it('loads the last three days, then ends', async () => {
    const recent = [article('r1', { published_at: '2026-12-03T10:00:00Z' })];
    const { feed, fetchFeed } = load(async () => recent);
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(fetchFeed).toHaveBeenCalledWith(
      'decisions',
      { since: THREE_DAYS_AGO, limit: 100, region: null },
      expect.anything()
    );
    expect(result.current.ranked.map((r) => r.article.id)).toEqual(['r1']);
    expect(result.current.earlier).toEqual([]);
    expect(result.current.hasEarlier).toBe(true);
  });

  it('goes back 14 days in Good News (#340)', async () => {
    const { feed, fetchFeed } = load(async () => []);
    await renderHook(() => feed.useFeed('good_news'));
    const since = feed.recentSince('good_news', NOW);
    expect(Date.parse(THREE_DAYS_AGO) - Date.parse(since)).toBe(11 * 24 * 3600 * 1000);
    await waitFor(() =>
      expect(fetchFeed).toHaveBeenCalledWith(
        'good_news',
        { since, limit: 100, region: null },
        expect.anything()
      )
    );
  });

  it('shows earlier stories a page at a time, only on request', async () => {
    const recent = [article('r1', { published_at: '2026-12-02T10:00:00Z' })];
    const pages = [page('p', 20), page('q', 3, '2026-11-20')];
    const { feed, fetchFeed } = load(async (w) => (w.before ? pages.shift()! : recent));
    const { result } = await renderHook(() => feed.useFeed('good_news'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(fetchFeed).toHaveBeenCalledTimes(1); // nothing older loads by itself

    await act(() => result.current.showEarlier());
    expect(fetchFeed).toHaveBeenLastCalledWith(
      'good_news',
      { before: '2026-12-02T10:00:00Z|r1', limit: 20, region: null }, // its time and its id
      expect.anything()
    );
    expect(result.current.earlier).toHaveLength(20);
    expect(result.current.hasEarlier).toBe(true);

    await act(() => result.current.showEarlier());
    expect(fetchFeed.mock.calls[2][1].before).toBe('2026-11-30T04:00:00Z|p19'); // the oldest so far
    expect(result.current.earlier).toHaveLength(23);
    expect(result.current.hasEarlier).toBe(false); // a short page: nothing older

    await act(() => result.current.showEarlier());
    expect(fetchFeed).toHaveBeenCalledTimes(3);
  });

  it('starts earlier pages at the window’s start when nothing is recent', async () => {
    const { feed, fetchFeed } = load(async () => []);
    const { result } = await renderHook(() => feed.useFeed('sports'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    await act(() => result.current.showEarlier());
    expect(fetchFeed.mock.calls[1][1].before).toBe(THREE_DAYS_AGO);
  });

  it('keeps the stories shown when an earlier page fails, and can try again', async () => {
    const recent = [article('r1')];
    let fail = true;
    const { feed } = load(async (w) => {
      if (w.before && fail) throw new Error('offline');
      return w.before ? page('p', 2) : recent;
    });
    const { result } = await renderHook(() => feed.useFeed('deep_dives'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    await act(() => result.current.showEarlier());
    expect(result.current.earlierFailed).toBe(true);
    expect(result.current.ranked).toHaveLength(1);
    fail = false;
    await act(() => result.current.showEarlier());
    expect(result.current.earlierFailed).toBe(false);
    expect(result.current.earlier).toHaveLength(2);
  });

  it('brings "Show earlier stories" back when a refresh cancels it and then fails (#185)', async () => {
    let refreshFails = false;
    const { feed, fetchFeed } = load(async (w) => {
      if (w.before) return new Promise<Article[]>(() => {}); // a slow connection
      if (refreshFails) throw new Error('offline');
      return [article('r1')];
    });
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    await act(async () => {
      void result.current.showEarlier(); // started, never answered
    });
    expect(result.current.loadingEarlier).toBe(true);
    refreshFails = true;
    await act(() => result.current.refresh());
    await waitFor(() => expect(result.current.error).toBe('offline'));
    expect(result.current.loadingEarlier).toBe(false);
    expect(result.current.ranked).toHaveLength(1); // the stories shown stay
    await act(async () => {
      void result.current.showEarlier(); // and the link works again
    });
    expect(fetchFeed.mock.calls.filter(([, w]) => w.before)).toHaveLength(2);
  });

  it('reloads stories some minutes old when the reader comes back to the app (#169)', async () => {
    const changes: ((state: AppStateStatus) => void)[] = [];
    jest.spyOn(AppState, 'addEventListener').mockImplementation((_type, handler) => {
      changes.push(handler);
      return { remove: () => {} };
    });
    let answer = [article('monday')];
    const { feed, fetchFeed } = load(async () => answer);
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    const back = async (after: number) => {
      jest.spyOn(Date, 'now').mockReturnValue(NOW + after);
      await act(async () => changes.forEach((change) => change('active')));
    };
    await back(feed.STALE_AFTER_MS - 1000); // a few minutes away: nothing to do
    expect(fetchFeed).toHaveBeenCalledTimes(1);
    answer = [article('tuesday')];
    await back(24 * 3600 * 1000); // the next day
    await waitFor(() => expect(result.current.ranked[0]?.article.id).toBe('tuesday'));
    expect(fetchFeed).toHaveBeenCalledTimes(2);
    expect(fetchFeed.mock.calls[1][2]).toMatchObject({ fresh: true });
  });

  it('lets nothing cancel that reload: not older stories, nor coming back again', async () => {
    let answerTuesday!: (items: Article[]) => void;
    let reloading = false;
    const { feed, fetchFeed } = load(async (w) => {
      if (w.before) return page('p', 2);
      if (!reloading) return [article('monday')];
      return new Promise<Article[]>((resolve) => (answerTuesday = resolve));
    });
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    reloading = true;
    jest.spyOn(Date, 'now').mockReturnValue(NOW + 24 * 3600 * 1000);
    await act(async () => result.current.revalidate());
    await act(async () => {
      await result.current.showEarlier(); // held back
      result.current.revalidate(); // another tab: already on its way
    });
    expect(fetchFeed).toHaveBeenCalledTimes(2);
    await act(async () => answerTuesday([article('tuesday')]));
    await waitFor(() => expect(result.current.ranked[0]?.article.id).toBe('tuesday'));
    await act(() => result.current.showEarlier()); // and then works
    expect(fetchFeed.mock.calls.at(-1)![1].before).toBeDefined();
  });

  it('keeps the stories when that reload fails, and doesn’t try again by itself', async () => {
    let fail = false;
    const { feed, fetchFeed } = load(async () => {
      if (fail) throw new Error('offline');
      return [article('r1')];
    });
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    const revalidate = result.current.revalidate;
    fail = true;
    jest.spyOn(Date, 'now').mockReturnValue(NOW + feed.STALE_AFTER_MS + 1000);
    await act(async () => result.current.revalidate());
    await waitFor(() => expect(result.current.error).toBe('offline'));
    expect(result.current.ranked).toHaveLength(1);
    expect(result.current.revalidate).toBe(revalidate); // the same function: no effect reruns
    expect(fetchFeed).toHaveBeenCalledTimes(2);
  });

  it('asks for the same window all hour, so a kept answer can be used again', async () => {
    const { feed } = load(async () => []);
    expect(feed.recentSince('decisions', Date.parse('2026-12-04T12:00:00Z'))).toBe(THREE_DAYS_AGO);
    expect(feed.recentSince('decisions', Date.parse('2026-12-04T12:59:59.999Z'))).toBe(
      THREE_DAYS_AGO
    );
    expect(feed.recentSince('decisions', Date.parse('2026-12-04T13:00:00Z'))).toBe(
      '2026-12-01T13:00:00.000Z'
    );
  });

  it('may use a kept answer when it opens, but a pull to refresh asks the server', async () => {
    const { feed, interests, fetchFeed, fetchResults } = load(async () => []);
    await act(() => interests.toggleFollow('team:Boston Celtics'));
    const { result } = await renderHook(() => feed.useFeed('sports'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(fetchFeed.mock.calls[0][2]).toMatchObject({ fresh: false });
    expect(fetchResults.mock.calls[0][1]).toMatchObject({ fresh: false });

    await act(async () => result.current.refresh());
    await waitFor(() => expect(result.current.refreshing).toBe(false));
    expect(fetchFeed.mock.calls[1][2]).toMatchObject({ fresh: true });
    expect(fetchResults.mock.calls[1][1]).toMatchObject({ fresh: true });

    await act(() => result.current.showEarlier()); // a tap for older stories isn't a refresh
    expect(fetchFeed.mock.calls[2][2]?.fresh).toBeFalsy();
  });

  it('shows an error, and a refresh clears it', async () => {
    let fail = true;
    const { feed } = load(async () => {
      if (fail) throw new Error('Request failed (503)');
      return [article('r1')];
    });
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await waitFor(() => expect(result.current.error).toBe('Request failed (503)'));
    expect(result.current.loading).toBe(false);
    fail = false;
    await act(async () => result.current.refresh());
    await waitFor(() => expect(result.current.ranked).toHaveLength(1));
    expect(result.current.error).toBeNull();
    expect(result.current.refreshing).toBe(false);
  });

  it('reloads with local decisions when the reader picks a state, and ranks them up', async () => {
    const national = article('n1', { published_at: '2026-12-03T10:00:00Z' });
    const ohio = article('oh1', { published_at: '2026-12-02T10:00:00Z', regions: ['us-oh'] });
    const { feed, interests, fetchFeed } = load(async (w) =>
      w.region === 'us-oh' ? [national, ohio] : [national]
    );
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await waitFor(() => expect(result.current.ranked).toHaveLength(1));
    await act(() => interests.setRegion('us-oh'));
    await waitFor(() => expect(result.current.ranked).toHaveLength(2));
    expect(fetchFeed).toHaveBeenLastCalledWith(
      'decisions',
      expect.objectContaining({ region: 'us-oh' }),
      expect.anything()
    );
    expect(result.current.ranked.map((r) => [r.article.id, r.reason])).toEqual([
      ['oh1', 'Because you’re in Ohio'],
      ['n1', null],
    ]);
  });

  it('waits for the reader’s stored interests, so it asks once, for their feed', async () => {
    const { feed, storage, fetchFeed, fetchResults } = load(async () => []);
    await storage.setItem(
      'nonews.interests.v1',
      JSON.stringify({ region: 'us-pa', follow: ['team:Boston Celtics'] })
    );
    const { result } = await renderHook(() => feed.useFeed('sports'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    // Not first for everyone with no scores, then again for Pennsylvania with them (#139).
    expect(fetchFeed.mock.calls.map(([, w]) => w.region)).toEqual(['us-pa']);
    expect(fetchResults).toHaveBeenCalledTimes(1);
  });

  it('adds followed teams’ final scores to Sports, and asks only once a team is followed', async () => {
    const story = article('s1', { category: 'sports', published_at: '2026-12-03T10:00:00Z' });
    const celtics = game('g1', ['Boston Celtics', 'New York Knicks'], '2026-12-03T02:00:00Z');
    const jazz = game('g2', ['Utah Jazz', 'Denver Nuggets'], '2026-12-03T12:00:00Z');
    const { feed, interests, fetchResults } = load(
      async () => [story],
      async () => [jazz, celtics]
    );
    const { result } = await renderHook(() => feed.useFeed('sports'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(fetchResults).not.toHaveBeenCalled(); // no team followed: no scores asked for
    expect(result.current.ranked.map((r) => r.article.id)).toEqual(['s1']);

    await act(() => interests.toggleFollow('team:Boston Celtics'));
    await waitFor(() => expect(result.current.ranked).toHaveLength(2));
    expect(fetchResults).toHaveBeenCalledWith(THREE_DAYS_AGO, expect.anything());
    // Only the followed team's game, ranked up like any followed story.
    expect(result.current.ranked.map((r) => [r.article.id, r.reason])).toEqual([
      ['g1', 'Because you follow Boston Celtics'],
      ['s1', null],
    ]);
  });

  it('shows the section’s stories when the scores fail to load', async () => {
    const story = article('s1', { category: 'sports' });
    const { feed, interests, fetchResults } = load(
      async () => [story],
      async () => {
        throw new Error('offline');
      }
    );
    await act(() => interests.toggleFollow('team:Boston Celtics'));
    const { result } = await renderHook(() => feed.useFeed('sports'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(fetchResults).toHaveBeenCalled();
    expect(result.current.error).toBeNull();
    expect(result.current.ranked.map((r) => r.article.id)).toEqual(['s1']);
  });

  it('never asks for scores outside Sports', async () => {
    const { feed, interests, fetchResults } = load(async () => []);
    await act(() => interests.toggleFollow('team:Boston Celtics'));
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(fetchResults).not.toHaveBeenCalled();
  });
});

const HOUR = 3600 * 1000;
const ids = (r: { ranked: { article: { id: string } }[] }) => r.ranked.map((x) => x.article.id);

/** A section's feed as an earlier visit kept it on the device, an hour ago unless told. */
const keep = (category: string, feed: Partial<KeptFeed>) =>
  AsyncStorage.setItem(
    `nonews.feed.v1.${category}`,
    JSON.stringify({
      region: null,
      at: NOW - HOUR,
      since: THREE_DAYS_AGO,
      recent: [],
      results: [],
      ...feed,
    })
  );
const keptIds = async (category: string) =>
  (JSON.parse((await AsyncStorage.getItem(`nonews.feed.v1.${category}`))!) as KeptFeed).recent.map(
    (a) => a.id
  );

/** A server answer that arrives when the test says. */
function later() {
  let resolve!: (items: Article[]) => void;
  let reject!: (e: Error) => void;
  const promise = new Promise<Article[]>((res, rej) => ((resolve = res), (reject = rej)));
  return { promise, resolve, reject };
}

describe('useFeed with a kept feed (#108)', () => {
  it('shows the kept stories at once, then replaces them whole with the server’s', async () => {
    const answer = later();
    const { feed } = load(() => answer.promise);
    await keep('decisions', { recent: [article('k1'), article('k2')] });
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await waitFor(() => expect(ids(result.current)).toEqual(['k1', 'k2']));
    expect(result.current).toMatchObject({ loading: false, stale: true, updatedAt: NOW - HOUR });

    await act(async () => answer.resolve([article('n1'), article('k1')]));
    await waitFor(() => expect(result.current.stale).toBe(false));
    expect(ids(result.current)).toEqual(['n1', 'k1']); // k2 left the feed, so it leaves
    expect(result.current.updatedAt).toBe(NOW);
    expect(await keptIds('decisions')).toEqual(['n1', 'k1']); // kept for next time
  });

  it('doesn’t restart the first check when the reader comes back during it (#169)', async () => {
    const answer = later();
    const { feed, fetchFeed } = load(() => answer.promise);
    await keep('decisions', { recent: [article('k1')] });
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await waitFor(() => expect(result.current.checking).toBe(true));
    jest.spyOn(Date, 'now').mockReturnValue(NOW + feed.STALE_AFTER_MS + 1000);
    await act(async () => result.current.revalidate());
    expect(fetchFeed).toHaveBeenCalledTimes(1);
    await act(async () => answer.resolve([article('n1')]));
    await waitFor(() => expect(ids(result.current)).toEqual(['n1']));
  });

  it('waits for the server’s answer before loading older stories', async () => {
    const answer = later();
    const { feed, fetchFeed } = load((w) =>
      w.before ? Promise.resolve(page('p', 2)) : answer.promise
    );
    await keep('decisions', { recent: [article('k1'), article('retracted')] });
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await waitFor(() => expect(ids(result.current)).toEqual(['k1', 'retracted']));
    expect(result.current.checking).toBe(true);
    await act(() => result.current.showEarlier()); // must not cancel the request for the newest
    expect(fetchFeed).toHaveBeenCalledTimes(1);

    await act(async () => answer.resolve([article('k1')]));
    await waitFor(() => expect(result.current.stale).toBe(false));
    expect(ids(result.current)).toEqual(['k1']);
    expect(result.current.checking).toBe(false);
    await act(() => result.current.showEarlier()); // now it can
    expect(result.current.earlier).toHaveLength(2);
  });

  it('keeps showing the kept stories offline, and says the refresh failed', async () => {
    const { feed } = load(async () => {
      throw new Error('Network request failed');
    });
    await keep('good_news', { recent: [article('k1')], at: NOW - 2 * HOUR });
    const { result } = await renderHook(() => feed.useFeed('good_news'));
    await waitFor(() => expect(result.current.error).toBe('Network request failed'));
    expect(ids(result.current)).toEqual(['k1']);
    expect(result.current).toMatchObject({ stale: true, updatedAt: NOW - 2 * HOUR });
  });

  it('drops a story retracted since, on a pull to refresh', async () => {
    let items = [article('a'), article('retracted')];
    const { feed } = load(async () => items);
    const { result } = await renderHook(() => feed.useFeed('deep_dives'));
    await waitFor(() => expect(ids(result.current)).toEqual(['a', 'retracted']));
    items = [article('a')];
    await act(async () => result.current.refresh());
    await waitFor(() => expect(ids(result.current)).toEqual(['a']));
    expect(await keptIds('deep_dives')).toEqual(['a']);
  });

  it('doesn’t show a kept feed more than a day old', async () => {
    const answer = later();
    const { feed } = load(() => answer.promise);
    await keep('decisions', { recent: [article('k1')], at: NOW - 25 * HOUR });
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await act(async () => {}); // let it read the device
    expect(result.current.loading).toBe(true);
    expect(ids(result.current)).toEqual([]);
    await act(async () => answer.resolve([article('n1')]));
    await waitFor(() => expect(ids(result.current)).toEqual(['n1']));
  });

  it('never shows another region’s feed, kept or on screen', async () => {
    const answers: Record<string, ReturnType<typeof later>> = { none: later(), 'us-oh': later() };
    const { feed, interests } = load((w) => answers[w.region ?? 'none'].promise);
    await keep('decisions', { recent: [article('k1')], region: 'us-wa' });
    const { result } = await renderHook(() => feed.useFeed('decisions'));
    await act(async () => {});
    expect(result.current.loading).toBe(true); // kept for Washington, and the reader has none

    await act(async () => answers.none.resolve([article('national')]));
    await waitFor(() => expect(ids(result.current)).toEqual(['national']));
    await act(() => interests.setRegion('us-oh'));
    await waitFor(() => expect(result.current.loading).toBe(true)); // not the old feed meanwhile
    expect(ids(result.current)).toEqual([]);
    await act(async () => answers['us-oh'].resolve([article('ohio', { regions: ['us-oh'] })]));
    await waitFor(() => expect(ids(result.current)).toEqual(['ohio']));
  });

  it('remembers every story a feed showed, so a story page can draw it at once', async () => {
    const { feed, kept } = load(async (w) => (w.before ? [article('older')] : [article('r1')]));
    await keep('sports', { recent: [article('k1')] });
    const { result } = await renderHook(() => feed.useFeed('sports'));
    await waitFor(() => expect(ids(result.current)).toEqual(['r1']));
    await act(() => result.current.showEarlier());
    expect(kept.feedCopy('k1')?.headline).toBe('Headline k1');
    expect(kept.feedCopy('r1')?.headline).toBe('Headline r1');
    expect(kept.feedCopy('older')?.headline).toBe('Headline older');
    expect(kept.feedCopy('never-shown')).toBeUndefined();
  });
});

/** A story listed `hours` ago, as of NOW. */
const listed = (id: string, hours: number, extra: Partial<Article> = {}) =>
  article(id, { published_at: new Date(NOW - hours * HOUR).toISOString(), ...extra });

/** Answers as the server does (backend store.feed): newest first, from `since`, after `before`. */
function serve(stories: () => Article[]) {
  const place = (a: Article) => `${a.published_at}|${a.id}`;
  return async (w: Window) =>
    stories()
      .filter((a) => (!w.since || a.published_at >= w.since) && (!w.before || place(a) < w.before))
      .sort((a, b) => (place(a) < place(b) ? 1 : -1))
      .slice(0, w.limit);
}

describe('useFeed coming back with earlier stories open (#385)', () => {
  // Six days of stories, one every other hour from an hour ago: h1, h3, … The window's 36 end at
  // h71. The first page of earlier stories is h73 to h111.
  const six = Array.from({ length: 72 }, (_, i) => listed(`h${2 * i + 1}`, 2 * i + 1));
  const upTo = (stories: Article[], last: string) =>
    stories.slice(0, stories.findIndex((a) => a.id === last) + 1).map((a) => a.id);
  type Feed = ReturnType<typeof import('./use-feed').useFeed>;
  const shownIds = (f: Feed) => [...ids(f), ...f.earlier.map((a) => a.id)];

  /** A section with `taps` pages of earlier stories open. `server` is what it has and does. */
  async function opened({ stories = six, taps = 1 } = {}) {
    const server = {
      stories,
      answer: undefined as ((w: Window) => Promise<Article[]>) | undefined,
    };
    const answer = serve(() => server.stories);
    const loaded = load((w) => (server.answer ?? answer)(w));
    const { result } = await renderHook(() => loaded.feed.useFeed('decisions'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    for (let i = 0; i < taps; i++) await act(() => result.current.showEarlier());
    const before = loaded.fetchFeed.mock.calls.length;
    return {
      ...loaded,
      result,
      server,
      /** The reader comes back to the section, `hours` after NOW. */
      back: async (hours: number) => {
        jest.spyOn(Date, 'now').mockReturnValue(NOW + hours * HOUR);
        await act(async () => result.current.revalidate());
      },
      /** What was asked for since the last tap. */
      asked: () => loaded.fetchFeed.mock.calls.slice(before),
    };
  }

  it('keeps them, with none missing or twice, though the window has moved on', async () => {
    const { feed, result, server, back } = await opened();
    expect(shownIds(result.current)).toEqual(upTo(six, 'h111'));

    // The next day: the window now starts at h47, and three stories are new.
    server.stories = [listed('n3', -20), listed('n2', -10), listed('n1', -1), ...six];
    await back(26);
    expect(shownIds(result.current)).toEqual(['n3', 'n2', 'n1', ...upTo(six, 'h111')]);
    expect(ids(result.current).at(-1)).toBe('h45');
    expect(result.current.since).toBe(feed.recentSince('decisions', NOW + 26 * HOUR));
    expect(result.current.updatedAt).toBe(NOW + 26 * HOUR);
  });

  it('changes nothing on screen until it has all of them', async () => {
    const { result, server, back, asked } = await opened();
    const shown = shownIds(result.current);
    const earlier = later();
    const answer = serve(() => server.stories);
    server.stories = [listed('new', 0), ...six];
    server.answer = (w) => (w.before ? earlier.promise : answer(w));
    await back(1);
    expect(asked()).toHaveLength(2);
    expect(shownIds(result.current)).toEqual(shown);

    // Nothing cancels it meanwhile: not a tap for older stories, nor coming back again.
    await act(() => result.current.showEarlier());
    await back(2);
    expect(asked()).toHaveLength(2);
    await act(async () => earlier.resolve([listed('h73', 73)]));
    expect(shownIds(result.current)).toEqual(['new', ...upTo(six, 'h71'), 'h73']);
  });

  it('asks the server itself, for as many at a time as it sends', async () => {
    // 125 earlier stories, a minute apart: seven taps, and then nothing is older.
    const old = Array.from({ length: 125 }, (_, i) => listed(`o${i}`, 80 + i / 60));
    const { result, back, asked } = await opened({ stories: old, taps: 7 });
    expect(result.current.earlier).toHaveLength(125);
    expect(result.current.hasEarlier).toBe(false);

    await back(1);
    expect(asked().map(([, w]) => [w.limit, w.before])).toEqual([
      [100, undefined],
      [100, '2026-12-01T13:00:00.000Z'], // nothing is recent: from the window's start
      [100, `${old[99].published_at}|o99`],
    ]);
    expect(asked().every(([, w, options]) => options?.fresh && w.region === null)).toBe(true);
    expect(result.current.earlier.map((a) => a.id)).toEqual(old.map((a) => a.id));
    expect(result.current.hasEarlier).toBe(false); // still nothing older
  });

  it('leaves no gap below a window with more stories than the server sends at once', async () => {
    const busy = Array.from({ length: 130 }, (_, i) => listed(`b${i}`, 1 + i / 2)); // 65 hours
    const { result, back } = await opened({ stories: busy });
    expect(ids(result.current)).toHaveLength(100);
    await back(1);
    expect(shownIds(result.current)).toEqual(upTo(busy, 'b119'));
  });

  it('drops a story retracted since, the oldest one too', async () => {
    const { result, server, back } = await opened();
    server.stories = six.filter((a) => a.id !== 'h91' && a.id !== 'h111');
    await back(1);
    expect(shownIds(result.current)).toEqual(
      upTo(six, 'h109').filter((id) => id !== 'h91') // and h113 doesn't come in its place
    );
  });

  it('shows a story that moved or was corrected once, as it is now', async () => {
    const { result, server, back, kept } = await opened();
    server.stories = [
      listed('h91', 0, { headline: 'Moved up' }),
      ...six
        .filter((a) => a.id !== 'h91')
        .map((a) => (a.id === 'h101' ? { ...a, headline: 'Corrected' } : a)),
    ];
    await back(1);
    expect(shownIds(result.current)).toEqual([
      'h91',
      ...upTo(six, 'h111').filter((id) => id !== 'h91'),
    ]);
    expect(result.current.ranked[0].article.headline).toBe('Moved up');
    expect(result.current.earlier.find((a) => a.id === 'h101')?.headline).toBe('Corrected');
    expect(kept.feedCopy('h101')?.headline).toBe('Corrected'); // the story page's copy too
  });

  it('goes on from there with "Show earlier stories"', async () => {
    const { result, back } = await opened();
    await back(26);
    expect(result.current.hasEarlier).toBe(true);
    await act(() => result.current.showEarlier());
    expect(shownIds(result.current)).toEqual(upTo(six, 'h143')); // the last 16
    expect(result.current.hasEarlier).toBe(false);
  });

  it('keeps on the device only the recent window, with where it starts', async () => {
    const { feed, result, back } = await opened();
    await back(26);
    expect(result.current.earlier[0].id).toBe('h47');
    const raw = (await AsyncStorage.getItem('nonews.feed.v1.decisions'))!;
    const kept = JSON.parse(raw) as KeptFeed;
    expect(kept.since).toBe(feed.recentSince('decisions', NOW + 26 * HOUR));
    expect(kept.recent.map((a) => a.id)).toEqual(upTo(six, 'h45'));
  });

  it.each(['the recent stories', 'the earlier ones'])(
    'leaves everything as it was when %s fail to load',
    async (which) => {
      const { result, server, back } = await opened();
      const { ranked, earlier, since, updatedAt, hasEarlier } = result.current;
      const kept = await AsyncStorage.getItem('nonews.feed.v1.decisions');
      const answer = serve(() => server.stories);
      server.stories = [listed('new', 0), ...six];
      server.answer = async (w) => {
        if (which === 'the earlier ones' && !w.before) return answer(w);
        throw new Error('offline');
      };
      await back(26);
      expect(result.current).toMatchObject({ error: 'offline', since, updatedAt, hasEarlier });
      expect(result.current.ranked).toEqual(ranked);
      expect(result.current.earlier).toEqual(earlier);
      expect(await AsyncStorage.getItem('nonews.feed.v1.decisions')).toBe(kept);

      server.answer = undefined; // and the next time works
      await back(27);
      expect(result.current.error).toBeNull();
      expect(shownIds(result.current)).toEqual(['new', ...upTo(six, 'h111')]);
    }
  );

  it('starts over on a pull to refresh, and in another region', async () => {
    const { result, back, interests } = await opened();
    await back(1);
    expect(result.current.earlier.at(-1)?.id).toBe('h111');
    await act(async () => result.current.refresh());
    expect(result.current).toMatchObject({ earlier: [], hasEarlier: true, refreshing: false });

    await act(() => result.current.showEarlier());
    await back(2);
    expect(result.current.earlier.at(-1)?.id).toBe('h111');
    await act(() => interests.setRegion('us-oh'));
    await waitFor(() => expect(result.current.shownFor).toBe('decisions|us-oh'));
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current).toMatchObject({ earlier: [], hasEarlier: true });
  });
});

describe('withTeamResults', () => {
  it('keeps followed teams’ games, newest first among the stories', () => {
    const { feed } = load(async () => []);
    const story = article('s1', { published_at: '2026-12-03T10:00:00Z' });
    const games = [
      game('g1', ['Boston Celtics', 'New York Knicks'], '2026-12-03T12:00:00Z'),
      game('g2', ['Utah Jazz', 'Denver Nuggets'], '2026-12-03T11:00:00Z'),
      game('g3', ['Chicago Cubs', 'St. Louis Cardinals'], '2026-12-02T11:00:00Z'),
    ];
    const follows: Interests = {
      follow: ['team:Boston Celtics', 'team:Chicago Cubs', 'league:nba'],
      less: [],
      region: null,
      prefer: null,
      introDone: true,
    };
    const merged = feed.withTeamResults([story], games, follows);
    expect(merged.map((a) => a.id)).toEqual(['g1', 's1', 'g3']);
    expect(feed.withTeamResults([story], [], follows)).toEqual([story]);

    // A story NoNews got late sits where the feed lists it, not at its own date (#168).
    const late = article('late', {
      published_at: '2026-11-12T00:00:00+00:00',
      listed_at: '2026-12-03T11:30:00+00:00',
    });
    const withLate = feed.withTeamResults([late, story], games, follows);
    expect(withLate.map((a) => a.id)).toEqual(['g1', 'late', 's1', 'g3']);
  });
});

describe('useFeed and the newest story in any section (#270)', () => {
  const NEWEST = '2026-12-01T09:00:00+00:00';
  const keptNewest = async (category: string) =>
    (JSON.parse((await AsyncStorage.getItem(`nonews.feed.v1.${category}`))!) as KeptFeed).newest;

  it('has what the server said, and keeps it with the feed', async () => {
    const { feed } = load(async () => [article('a')], undefined, NEWEST);
    const { result } = await renderHook(() => feed.useFeed('good_news'));
    await waitFor(() => expect(result.current.newest).toBe(NEWEST));
    expect(await keptNewest('good_news')).toBe(NEWEST);
  });

  it('has the kept feed’s offline', async () => {
    const { feed } = load(async () => {
      throw new Error('Network request failed');
    });
    const newestDay = '2026-12-01';
    await keep('good_news', { recent: [article('k1')], newest: NEWEST, newestDay });
    const { result } = await renderHook(() => feed.useFeed('good_news'));
    await waitFor(() => expect(result.current.error).toBe('Network request failed'));
    expect(result.current.newest).toBe(NEWEST);
    expect(result.current.newestDay).toBe(newestDay);
  });

  it('has none from an API or a kept feed from before', async () => {
    const answer = later();
    const { feed } = load(() => answer.promise);
    await keep('deep_dives', { recent: [article('k1')] });
    const { result } = await renderHook(() => feed.useFeed('deep_dives'));
    await waitFor(() => expect(result.current.stale).toBe(true));
    expect(result.current.newest).toBeNull();
    await act(async () => answer.resolve([article('a')]));
    await waitFor(() => expect(result.current.stale).toBe(false));
    expect(result.current.newest).toBeNull();
    expect(await keptNewest('deep_dives')).toBeNull();
  });
});

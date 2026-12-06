import { act, renderHook, waitFor } from '@testing-library/react-native';

import type { Article, FeedPage, RequestOptions } from '@/lib/api';
import type { Interests } from '@/lib/interests';

import { article } from '../../test/article';
import { fresh } from '../../test/fresh';

// Not on the hour: the window starts three days ago, rounded down to the hour.
const NOW = Date.parse('2026-12-04T12:34:56.789Z');
const THREE_DAYS_AGO = '2026-12-01T12:00:00.000Z';

type Window = { since?: string; before?: string; limit: number; region?: string | null };

function load(
  answer: (w: Window) => Promise<Article[]>,
  scores: () => Promise<Article[]> = async () => []
) {
  const fetchFeed = jest.fn(
    async (_c: string, w: Window, _o?: RequestOptions): Promise<FeedPage> => ({
      items: await answer(w),
      next_cursor: null,
    })
  );
  const fetchResults = jest.fn(async (_since: string, _o?: RequestOptions) => ({
    items: await scores(),
  }));
  const { mod, storage } = fresh(() => {
    jest.doMock('@/lib/api', () => ({
      cursorAfter: jest.requireActual<typeof import('@/lib/api')>('@/lib/api').cursorAfter,
      fetchFeed,
      fetchResults,
    }));
    return {
      feed: require('./use-feed') as typeof import('./use-feed'),
      interests: require('@/lib/interests') as typeof import('@/lib/interests'),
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

beforeEach(() => jest.spyOn(Date, 'now').mockReturnValue(NOW));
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

  it('asks for the same window all hour, so a kept answer can be used again', async () => {
    const { feed } = load(async () => []);
    expect(feed.recentSince(Date.parse('2026-12-04T12:00:00Z'))).toBe(THREE_DAYS_AGO);
    expect(feed.recentSince(Date.parse('2026-12-04T12:59:59.999Z'))).toBe(THREE_DAYS_AGO);
    expect(feed.recentSince(Date.parse('2026-12-04T13:00:00Z'))).toBe('2026-12-01T13:00:00.000Z');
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
  });
});

import { act, renderHook, waitFor } from '@testing-library/react-native';

import type { Article, FeedPage } from '@/lib/api';

import { article } from '../../test/article';
import { fresh } from '../../test/fresh';

const NOW = Date.parse('2026-12-04T12:00:00Z');
const THREE_DAYS_AGO = '2026-12-01T12:00:00.000Z';

type Window = { since?: string; before?: string; limit: number; region?: string | null };

function load(answer: (w: Window) => Promise<Article[]>) {
  const fetchFeed = jest.fn(async (_c: string, w: Window): Promise<FeedPage> => ({
    items: await answer(w),
    next_cursor: null,
  }));
  const { mod } = fresh(() => {
    jest.doMock('@/lib/api', () => ({ fetchFeed }));
    return {
      feed: require('./use-feed') as typeof import('./use-feed'),
      interests: require('@/lib/interests') as typeof import('@/lib/interests'),
    };
  });
  return { ...mod, fetchFeed };
}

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
      { before: '2026-12-02T10:00:00Z', limit: 20, region: null },
      expect.anything()
    );
    expect(result.current.earlier).toHaveLength(20);
    expect(result.current.hasEarlier).toBe(true);

    await act(() => result.current.showEarlier());
    expect(fetchFeed.mock.calls[2][1].before).toBe('2026-11-30T04:00:00Z'); // the oldest so far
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
});

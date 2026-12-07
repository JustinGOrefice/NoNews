import { article } from '../../test/article';
import { fresh } from '../../test/fresh';
import type { KeptFeed } from './kept-feeds';

const NOW = Date.parse('2026-12-04T12:00:00Z');
const HOUR = 3600 * 1000;
const load = () => fresh(() => require('./kept-feeds') as typeof import('./kept-feeds'));
const feed = (extra: Partial<KeptFeed> = {}): KeptFeed => ({
  region: null,
  at: NOW - HOUR,
  since: '2026-12-01T12:00:00.000Z',
  recent: [article('a1')],
  results: [],
  ...extra,
});

describe('kept feeds', () => {
  it('reads a feed kept by an earlier visit, for its region, within a day', async () => {
    const { mod, storage } = load();
    await storage.clear();
    await storage.setItem(mod.keptFeedKey('decisions'), JSON.stringify(feed({ region: 'us-oh' })));
    expect(await mod.readKeptFeed('decisions', null, NOW)).toBeNull(); // another region's
    expect((await mod.readKeptFeed('decisions', 'us-oh', NOW))?.recent[0].id).toBe('a1');
    expect(mod.feedCopy('a1')?.id).toBe('a1');
    expect(
      await mod.readKeptFeed('decisions', 'us-oh', NOW - HOUR + mod.KEPT_FOR_MS)
    ).not.toBeNull();
    expect(
      await mod.readKeptFeed('decisions', 'us-oh', NOW - HOUR + mod.KEPT_FOR_MS + 1)
    ).toBeNull();
    expect(await mod.readKeptFeed('sports', null, NOW)).toBeNull(); // nothing kept
  });

  it('replaces the kept feed whole, on the device too', async () => {
    const { mod, storage } = load();
    await storage.clear();
    mod.keepFeed('good_news', feed({ recent: [article('a1'), article('a2')] }));
    mod.keepFeed('good_news', feed({ recent: [article('a1')], at: NOW }));
    expect((await mod.readKeptFeed('good_news', null, NOW))?.recent.map((a) => a.id)).toEqual([
      'a1',
    ]);
    await new Promise((r) => setTimeout(r, 0));
    const stored = JSON.parse((await storage.getItem(mod.keptFeedKey('good_news')))!) as KeptFeed;
    expect(stored.recent.map((a) => a.id)).toEqual(['a1']);
  });

  it('shows nothing kept when what the device holds can’t be read', async () => {
    const { mod, storage } = load();
    await storage.clear();
    await storage.setItem(mod.keptFeedKey('deep_dives'), '{not json');
    expect(await mod.readKeptFeed('deep_dives', null, NOW)).toBeNull();
  });

  it('says how old the stories are', () => {
    const { mod } = load();
    expect(mod.formatAge(NOW - 30_000, NOW)).toBe('less than a minute ago');
    expect(mod.formatAge(NOW - 60_000, NOW)).toBe('1 minute ago');
    expect(mod.formatAge(NOW - 59 * 60_000, NOW)).toBe('59 minutes ago');
    expect(mod.formatAge(NOW - HOUR, NOW)).toBe('1 hour ago');
    expect(mod.formatAge(NOW - 23.9 * HOUR, NOW)).toBe('23 hours ago');
  });
});

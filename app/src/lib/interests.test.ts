import { act, renderHook, waitFor } from '@testing-library/react-native';

import { article } from '../../test/article';
import { fresh } from '../../test/fresh';
import type { Interests } from './interests';
import {
  citiesIn,
  cityChoices,
  cityOnHoldNote,
  hasInterests,
  interestLabel,
  interestsSummary,
  LONG_READ_REASON,
  rank,
  regionLabel,
  stateOf,
  storyInterests,
  US_ONLY_REASON,
} from './interests';

const none: Interests = { follow: [], less: [], region: null, prefer: null, introDone: true };
const ids = (items: { article: { id: string } }[]) => items.map((r) => r.article.id);

describe('rank', () => {
  it('keeps the server order when the reader has no interests', () => {
    const items = [article('a'), article('b'), article('c')];
    expect(ids(rank(items, none))).toEqual(['a', 'b', 'c']);
    expect(rank(items, none).every((r) => r.reason === null)).toBe(true);
  });

  it('puts substance-5 Decisions first, then followed, then the rest, then see-less', () => {
    const items = [
      article('plain'),
      article('less', { topics: ['health'] }),
      article('followed', { topics: ['space'] }),
      article('big', { substance: 5, topics: ['health'] }),
      article('plain2'),
      article('followed2', { category: 'sports', leagues: ['nba'] }),
    ];
    const reader: Interests = {
      ...none,
      follow: ['topic:space', 'league:nba'],
      less: ['topic:health'],
    };
    const ranked = rank(items, reader);
    expect(ids(ranked)).toEqual(['big', 'followed', 'followed2', 'plain', 'plain2', 'less']);
    expect(ranked[1].reason).toBe('Because you follow Space');
    expect(ranked[2].reason).toBe('Because you follow NBA');
    expect(ranked).toHaveLength(items.length); // nothing is removed
  });

  it('keeps substance-5 first only in Decisions', () => {
    const items = [article('a'), article('b', { category: 'deep_dives', substance: 5 })];
    expect(ids(rank(items, none))).toEqual(['a', 'b']);
  });

  it('moves a story down only when it is only about things the reader sees less of', () => {
    const items = [
      article('mixed', { topics: ['health', 'economy'] }),
      article('only', { topics: ['health'] }),
      article('untagged'),
    ];
    const reader: Interests = { ...none, less: ['topic:health'] };
    expect(ids(rank(items, reader))).toEqual(['mixed', 'untagged', 'only']);
  });

  describe('format preference', () => {
    const long = (id: string, extra = {}) => article(id, { format: 'long', ...extra });
    const quick = (id: string, extra = {}) => article(id, { format: 'quick', ...extra });

    it('puts long reads first within each group, and says why', () => {
      const items = [
        quick('q1'),
        long('l1'),
        article('untagged', { format: null }),
        long('big', { substance: 5 }),
        quick('qbig', { substance: 5 }),
        long('l2'),
      ];
      const ranked = rank(items, { ...none, prefer: 'long' });
      // The top Decisions keep the server's order; long reads lead the rest.
      expect(ids(ranked)).toEqual(['big', 'qbig', 'l1', 'l2', 'q1', 'untagged']);
      expect(ranked.map((r) => r.reason)).toEqual([
        null,
        null,
        LONG_READ_REASON,
        LONG_READ_REASON,
        null,
        null,
      ]);
    });

    it('puts quick updates first without labelling them', () => {
      const ranked = rank([long('l1'), quick('q1'), long('l2'), quick('q2')], {
        ...none,
        prefer: 'quick',
      });
      expect(ids(ranked)).toEqual(['q1', 'q2', 'l1', 'l2']);
      expect(ranked.every((r) => r.reason === null)).toBe(true);
    });

    it('never moves a story out of its group', () => {
      const items = [
        long('plain-long'),
        quick('followed', { topics: ['space'] }),
        long('less-long', { topics: ['health'] }),
      ];
      const reader: Interests = {
        ...none,
        follow: ['topic:space'],
        less: ['topic:health'],
        prefer: 'long',
      };
      const ranked = rank(items, reader);
      expect(ids(ranked)).toEqual(['followed', 'plain-long', 'less-long']);
      expect(ranked[0].reason).toBe('Because you follow Space');
      expect(ranked).toHaveLength(items.length);
    });

    it('keeps the follow reason on a top Decision', () => {
      const ranked = rank([article('big', { substance: 5, topics: ['space'] })], {
        ...none,
        follow: ['topic:space'],
        prefer: 'long',
      });
      expect(ranked[0].reason).toBe('Because you follow Space');
    });

    it('counts as an interest for the intro card', () => {
      expect(hasInterests({ ...none, prefer: 'quick' })).toBe(true);
      expect(hasInterests(none)).toBe(false);
    });
  });

  describe('variety', () => {
    const reader: Interests = { ...none, follow: ['topic:space'], less: ['topic:health'] };
    const space = (id: string) => article(id, { topics: ['space'] });

    it('gives every 4th place after the top Decisions to a story outside the reader’s interests', () => {
      const items = [
        article('o1'),
        space('m1'),
        article('big', { substance: 5 }),
        space('m2'),
        article('o2'),
        space('m3'),
        space('m4'),
        space('m5'),
        space('m6'),
        space('m7'),
        article('o3'),
      ];
      const ranked = rank(items, reader);
      expect(ids(ranked)).toEqual([
        'big',
        'm1',
        'm2',
        'm3',
        'o1',
        'm4',
        'm5',
        'm6',
        'o2',
        'm7',
        'o3',
      ]);
      expect(ranked[4].reason).toBe('Outside your interests');
      expect(ranked[8].reason).toBe('Outside your interests');
      expect(ranked[10].reason).toBeNull(); // after the matched stories run out, no label
      expect(ranked[1].reason).toBe('Because you follow Space');
    });

    it('never pulls up a see-less story', () => {
      const items = ['m1', 'm2', 'm3', 'm4', 'm5'].map(space);
      items.push(article('less', { topics: ['health'] }));
      expect(ids(rank(items, reader))).toEqual(['m1', 'm2', 'm3', 'm4', 'm5', 'less']);
    });

    it('changes nothing when no story matches', () => {
      const items = [article('a'), article('b'), article('c'), article('d'), article('e')];
      const ranked = rank(items, reader);
      expect(ids(ranked)).toEqual(['a', 'b', 'c', 'd', 'e']);
      expect(ranked.every((r) => r.reason === null)).toBe(true);
    });
  });

  it('follows a team from a story', () => {
    const items = [article('a'), article('b', { category: 'sports', teams: ['Boston Celtics'] })];
    const ranked = rank(items, { ...none, follow: ['team:Boston Celtics'] });
    expect(ids(ranked)).toEqual(['b', 'a']);
    expect(ranked[0].reason).toBe('Because you follow Boston Celtics');
  });

  describe('region', () => {
    const items = [
      article('uk', { regions: ['gb'] }),
      article('national', { regions: ['us'] }),
      article('ohio', { regions: ['us-oh'] }),
      article('texas', { regions: ['us-tx'] }),
    ];

    it('gives a state reader their state and national stories, each with the right reason', () => {
      const ranked = rank(items, { ...none, region: 'us-oh' });
      expect(ids(ranked)).toEqual(['national', 'ohio', 'uk', 'texas']);
      expect(ranked[0].reason).toBe('Because you’re in the United States');
      expect(ranked[1].reason).toBe('Because you’re in Ohio');
      expect(ranked[2].reason).toBeNull();
    });

    it('gives a country reader only their country', () => {
      const ranked = rank(items, { ...none, region: 'gb' });
      expect(ids(ranked)).toEqual(['uk', 'national', 'ohio', 'texas']);
      expect(ranked[0].reason).toBe('Because you’re in the United Kingdom');
    });

    describe('a reader outside the United States (#218)', () => {
      const abroad: Interests = { ...none, region: 'gb', less: ['topic:health'] };

      it('puts U.S.-only stories last, with the see-less ones, and says why', () => {
        const ranked = rank(
          [
            article('national', { regions: ['us'] }),
            article('less', { topics: ['health'] }),
            article('world'),
            article('ohio', { regions: ['us-oh'] }),
            article('eu', { regions: ['eu'] }),
            article('uk', { regions: ['gb'] }),
          ],
          abroad
        );
        expect(ids(ranked)).toEqual(['uk', 'world', 'eu', 'national', 'less', 'ohio']);
        expect(ranked.map((r) => r.reason).slice(3)).toEqual([
          US_ONLY_REASON,
          null,
          US_ONLY_REASON,
        ]);
        expect(ranked).toHaveLength(6); // nothing is hidden
      });

      it('moves even a substance-5 Decision down when it is only about the U.S.', () => {
        const items = [
          article('plain'),
          article('big-us', { substance: 5, regions: ['us'] }),
          article('big-world', { substance: 5 }),
        ];
        const ranked = rank(items, abroad);
        expect(ids(ranked)).toEqual(['big-world', 'plain', 'big-us']);
        expect(ranked[2].reason).toBe(US_ONLY_REASON);
      });

      it('keeps U.S. stories that are also about the reader’s country, another place, or what they follow', () => {
        const items = [
          article('plain'),
          article('us-uk', { regions: ['us', 'gb'] }),
          article('us-canada', { regions: ['us', 'ca'] }),
          article('followed', { regions: ['us'], topics: ['space'] }),
          article('big-followed', { substance: 5, regions: ['us'], topics: ['space'] }),
        ];
        const ranked = rank(items, { ...abroad, follow: ['topic:space'] });
        expect(ids(ranked)).toEqual(['big-followed', 'us-uk', 'followed', 'plain', 'us-canada']);
        expect(ranked.every((r) => r.reason !== US_ONLY_REASON)).toBe(true);
      });

      it('counts a U.S. source’s scope as a region', () => {
        const local = article('law', {
          regions: [],
          source: { id: 'openstates-oh', name: 'Ohio laws', kind: 'primary', scope: 'us-oh' },
        });
        expect(rank([local, article('world')], abroad).map((r) => r.reason)).toEqual([
          null,
          US_ONLY_REASON,
        ]);
      });

      it('never gives a U.S.-only story a variety place', () => {
        const items = [
          article('f1', { topics: ['space'] }),
          article('f2', { topics: ['space'] }),
          article('f3', { topics: ['space'] }),
          article('us', { regions: ['us'] }),
          article('f4', { topics: ['space'] }),
        ];
        const ranked = rank(items, { ...abroad, follow: ['topic:space'] });
        expect(ids(ranked)).toEqual(['f1', 'f2', 'f3', 'f4', 'us']);
      });

      it('changes nothing for readers in the U.S. or with no region', () => {
        const items = [article('national', { regions: ['us'] }), article('world')];
        for (const region of [null, 'us', 'us-oh', 'us-oh-columbus']) {
          const ranked = rank(items, { ...none, region });
          expect(ranked.every((r) => r.reason !== US_ONLY_REASON)).toBe(true);
        }
        expect(ids(rank(items, none))).toEqual(['national', 'world']);
      });
    });

    it('gives a city reader their city, state and national stories, closest reason first', () => {
      const city = article('columbus', {
        regions: ['us-oh'],
        source: {
          id: 'columbus-council',
          name: 'Columbus City Council',
          kind: 'primary',
          scope: 'us-oh-columbus',
        },
      });
      const ranked = rank([...items, city], { ...none, region: 'us-oh-columbus' });
      expect(ids(ranked)).toEqual(['national', 'ohio', 'columbus', 'uk', 'texas']);
      expect(ranked.map((r) => r.reason).slice(0, 3)).toEqual([
        'Because you’re in the United States',
        'Because you’re in Ohio',
        'Because you’re in Columbus',
      ]);
    });

    it('prefers a followed interest as the reason', () => {
      const story = article('a', { regions: ['us-oh'], topics: ['housing'] });
      const [r] = rank([story], { ...none, region: 'us-oh', follow: ['topic:housing'] });
      expect(r.reason).toBe('Because you follow Housing');
    });

    it('handles stories classified before regions existed', () => {
      const story = article('old', { regions: undefined, leagues: undefined, teams: undefined });
      expect(rank([story], { ...none, region: 'us' })[0].reason).toBeNull();
    });
  });
});

describe('labels', () => {
  it('names interests and regions', () => {
    expect(interestLabel('topic:public-safety')).toBe('Public safety');
    expect(interestLabel('league:premier-league')).toBe('Premier League');
    expect(interestLabel('team:Ohio State Buckeyes')).toBe('Ohio State Buckeyes');
    expect(interestLabel('topic:unknown')).toBe('unknown');
    expect(regionLabel('us-oh')).toBe('Ohio');
    expect(regionLabel('ca')).toBe('Canada');
    expect(regionLabel('fr')).toBe('FR');
    expect(regionLabel('us-zz')).toBe('US-ZZ');
    expect(regionLabel('us-wa-seattle')).toBe('Seattle');
    expect(regionLabel('us-wa-tacoma')).toBe('US-WA-TACOMA');
  });

  it('offers only the cities the server lists, keeping a reader’s own pick (#283)', () => {
    const offered = new Set(['us-pa-pittsburgh', 'us-il-chicago']);
    expect(cityChoices('us-pa', offered, null)).toEqual([['us-pa-pittsburgh', 'Pittsburgh']]);
    expect(cityChoices('us-pa', offered, 'us-pa-philadelphia')).toEqual([
      ['us-pa-philadelphia', 'Philadelphia'],
      ['us-pa-pittsburgh', 'Pittsburgh'],
    ]);
    expect(cityChoices('us-wa', offered, 'us-wa')).toEqual([]); // Seattle isn't offered
    // Until the server's list is in, only the reader's own city shows.
    expect(cityChoices('us-pa', null, 'us-pa-pittsburgh')).toEqual([
      ['us-pa-pittsburgh', 'Pittsburgh'],
    ]);
    expect(cityChoices('us-pa', null, 'us-pa')).toEqual([]);
  });

  it('tells a reader whose city isn’t offered any more that it gets nothing for now', () => {
    const offered = new Set(['us-il-chicago']);
    expect(cityOnHoldNote('us-wa-seattle', offered)).toBe(
      'No new decisions from Seattle for now: NoNews can’t get its council’s records at the moment.'
    );
    expect(cityOnHoldNote('us-il-chicago', offered)).toBeNull();
    expect(cityOnHoldNote('us-wa', offered)).toBeNull(); // a state, not a city
    expect(cityOnHoldNote(null, offered)).toBeNull();
    expect(cityOnHoldNote('us-wa-seattle', null)).toBeNull(); // the list isn't in: unknown
  });

  it('lists a state’s covered cities by name, and finds the state of a region', () => {
    expect(citiesIn('us-pa')).toEqual([
      ['us-pa-philadelphia', 'Philadelphia'],
      ['us-pa-pittsburgh', 'Pittsburgh'],
    ]);
    expect(citiesIn('us-wy')).toEqual([]);
    expect(stateOf('us-pa-philadelphia')).toBe('us-pa');
    expect(stateOf('us-pa')).toBe('us-pa');
    expect(stateOf('us')).toBeNull();
    expect(stateOf(null)).toBeNull();
  });

  it('lists a story’s interests: topics, then leagues, then teams', () => {
    const story = article('a', { topics: ['health'], leagues: ['nba'], teams: ['Boston Celtics'] });
    expect(storyInterests(story)).toEqual(['topic:health', 'league:nba', 'team:Boston Celtics']);
  });
});

describe('interestsSummary', () => {
  it('says when nothing is picked', () => {
    expect(interestsSummary(none)).toBe('Nothing picked yet.');
  });

  it('names what the reader picked, in the order the screen shows it', () => {
    const reader: Interests = {
      ...none,
      follow: ['topic:space', 'league:nba'],
      region: 'us-oh-columbus',
      prefer: 'long',
      less: ['topic:health'],
    };
    expect(interestsSummary(reader)).toBe(
      'Following Space, NBA · Region: Columbus · Long reads first · Seeing less of Health'
    );
  });

  it('names the first few interests and counts the rest', () => {
    const reader: Interests = {
      ...none,
      follow: ['topic:space', 'topic:science', 'topic:health', 'league:nba', 'league:nfl'],
    };
    expect(interestsSummary(reader)).toBe('Following Space, Science, Health and 2 more');
  });
});

describe('the interests store', () => {
  const KEY = 'nonews.interests.v1';
  const load = () => fresh(() => require('./interests') as typeof import('./interests'));

  it('starts empty, and following and seeing less exclude each other', async () => {
    const { mod, storage } = load();
    await mod.toggleFollow('topic:health');
    await mod.toggleFollow('topic:space');
    await mod.toggleLess('topic:health'); // moves from follow to less
    let saved = JSON.parse((await storage.getItem(KEY))!) as Interests;
    expect(saved.follow).toEqual(['topic:space']);
    expect(saved.less).toEqual(['topic:health']);
    await mod.toggleFollow('topic:health'); // and back
    await mod.toggleLess('topic:space');
    await mod.toggleLess('topic:space'); // undo
    saved = JSON.parse((await storage.getItem(KEY))!) as Interests;
    expect(saved).toMatchObject({ follow: ['topic:health'], less: [] });
    expect(mod.hasInterests(saved)).toBe(true);
    await mod.toggleFollow('topic:health'); // unfollow
    expect(mod.hasInterests(JSON.parse((await storage.getItem(KEY))!))).toBe(false);
  });

  it('remembers the region and the intro card', async () => {
    const { mod, storage } = load();
    await mod.setRegion('us-oh');
    await mod.finishIntro();
    expect(JSON.parse((await storage.getItem(KEY))!)).toMatchObject({
      region: 'us-oh',
      introDone: true,
    });
  });

  it('undoes a change it could not save, so tapping again retries it', async () => {
    const { mod, storage } = load();
    await storage.clear(); // earlier tests' interests are still stored
    const { result } = await renderHook(() => mod.useInterests());
    await waitFor(() => expect(mod.interestsReady()).toBe(true));
    await act(() => mod.toggleFollow('topic:space'));
    jest.spyOn(storage, 'setItem').mockRejectedValueOnce(new Error('disk full'));
    await act(() => expect(mod.toggleFollow('topic:health')).rejects.toThrow('disk full'));
    expect(result.current.follow).toEqual(['topic:space']);
    await act(() => mod.toggleFollow('topic:health')); // the retry follows it, not unfollows
    expect(result.current.follow).toEqual(['topic:space', 'topic:health']);
    expect(JSON.parse((await storage.getItem(KEY))!).follow).toEqual([
      'topic:space',
      'topic:health',
    ]);
  });

  it('keeps a failed change that a later, saved change already includes', async () => {
    const { mod, storage } = load();
    await storage.clear(); // earlier tests' interests are still stored
    const { result } = await renderHook(() => mod.useInterests());
    await waitFor(() => expect(mod.interestsReady()).toBe(true));
    let fail!: (e: Error) => void;
    jest
      .spyOn(storage, 'setItem')
      .mockReturnValueOnce(new Promise<void>((_, reject) => (fail = reject)));
    let first!: Promise<void>;
    await act(() => {
      first = mod.toggleFollow('topic:space');
    });
    await act(() => mod.setRegion('gb')); // saves the follow too
    await act(async () => {
      fail(new Error('disk full'));
      await expect(first).rejects.toThrow('disk full');
    });
    expect(result.current).toMatchObject({ follow: ['topic:space'], region: 'gb' });
    expect(JSON.parse((await storage.getItem(KEY))!)).toMatchObject({
      follow: ['topic:space'],
      region: 'gb',
    });
  });

  it('goes back to what is stored, not to an earlier change that failed too', async () => {
    const { mod, storage } = load();
    await storage.clear();
    const { result } = await renderHook(() => mod.useInterests());
    await waitFor(() => expect(mod.interestsReady()).toBe(true));
    await act(() => mod.setRegion('gb')); // stored
    const fails: ((e: Error) => void)[] = [];
    const hang = () => new Promise<void>((_, reject) => fails.push(reject));
    jest.spyOn(storage, 'setItem').mockReturnValueOnce(hang()).mockReturnValueOnce(hang());
    let a!: Promise<void>, b!: Promise<void>;
    await act(() => {
      a = mod.toggleFollow('topic:space');
      b = mod.toggleFollow('topic:health');
    });
    await act(async () => {
      fails[0](new Error('disk full'));
      await expect(a).rejects.toThrow();
      fails[1](new Error('disk full'));
      await expect(b).rejects.toThrow();
    });
    expect(result.current).toMatchObject({ follow: [], region: 'gb' });
  });

  it('keeps showing an earlier change that is still saving when a later one fails', async () => {
    const { mod, storage } = load();
    await storage.clear();
    const { result } = await renderHook(() => mod.useInterests());
    await waitFor(() => expect(mod.interestsReady()).toBe(true));
    let finish!: () => void;
    // The storage mock's own setItem: spying on it adds to its queue, which this must not use.
    const setItem = (storage.setItem as jest.Mock).getMockImplementation()!;
    jest
      .spyOn(storage, 'setItem')
      .mockImplementationOnce(
        (k, v) => new Promise<void>((done) => (finish = () => void setItem(k, v).then(done)))
      )
      .mockRejectedValueOnce(new Error('disk full'));
    let a!: Promise<void>;
    await act(() => {
      a = mod.toggleFollow('topic:space');
    });
    await act(() => expect(mod.toggleFollow('topic:health')).rejects.toThrow());
    expect(result.current.follow).toEqual(['topic:space']); // still saving, so still shown
    await act(async () => {
      finish();
      await a;
    });
    expect(result.current.follow).toEqual(['topic:space']);
    expect(JSON.parse((await storage.getItem(KEY))!).follow).toEqual(['topic:space']);
  });

  it('keeps a change still saving when a later one fails, so the next tap keeps it', async () => {
    const { mod, storage } = load();
    await storage.clear();
    const { result } = await renderHook(() => mod.useInterests());
    await waitFor(() => expect(mod.interestsReady()).toBe(true));
    let finish!: () => void;
    // The storage mock's own setItem: spying on it adds to its queue, which this must not use.
    const setItem = (storage.setItem as jest.Mock).getMockImplementation()!;
    jest
      .spyOn(storage, 'setItem')
      // Written at once, as AsyncStorage keeps writes in order; only the answer comes late.
      .mockImplementationOnce((k, v) => {
        const written = setItem(k, v);
        return new Promise<void>((done) => (finish = () => void written.then(done)));
      })
      .mockRejectedValueOnce(new Error('disk full'));
    let a!: Promise<void>;
    await act(() => {
      a = mod.toggleFollow('topic:space'); // slow
    });
    await act(() => expect(mod.toggleFollow('topic:science')).rejects.toThrow());
    expect(result.current.follow).toEqual(['topic:space']); // still saving: kept
    await act(() => mod.toggleFollow('topic:health'));
    await act(async () => {
      finish();
      await a;
    });
    expect(result.current.follow).toEqual(['topic:space', 'topic:health']);
    expect(JSON.parse((await storage.getItem(KEY))!).follow).toEqual([
      'topic:space',
      'topic:health',
    ]);
  });

  it('reads what this device stored, for every screen using it', async () => {
    const { mod, storage } = load();
    await storage.setItem(KEY, JSON.stringify({ follow: ['topic:space'], region: 'gb' }));
    expect(mod.interestsReady()).toBe(false); // nothing depends on them before they're read
    const { result } = await renderHook(() => mod.useInterests());
    await waitFor(() => expect(result.current.region).toBe('gb'));
    expect(mod.interestsReady()).toBe(true);
    expect(result.current).toEqual({
      follow: ['topic:space'],
      less: [],
      region: 'gb',
      prefer: null,
      introDone: false,
    });
    await act(() => mod.toggleFollow('topic:health'));
    expect(result.current.follow).toEqual(['topic:space', 'topic:health']);
  });

  it('tells screens it is ready when nothing is stored, though nothing changed', async () => {
    const { mod } = load();
    const { result } = await renderHook(() => {
      mod.useInterests();
      return mod.interestsReady();
    });
    await waitFor(() => expect(result.current).toBe(true));
  });

  it('starts empty when the stored value is unreadable', async () => {
    const { mod, storage } = load();
    await storage.setItem(KEY, '{not json');
    const { result } = await renderHook(() => mod.useInterests());
    await waitFor(() => expect(mod.interestsReady()).toBe(true));
    expect(result.current).toEqual({
      follow: [],
      less: [],
      region: null,
      prefer: null,
      introDone: false,
    });
  });
});

import {
  API_URL,
  type Article,
  barNotes,
  categoryInfo,
  documentLabel,
  cursorAfter,
  fetchArticle,
  fetchBalance,
  fetchCorrections,
  fetchSources,
  formatDate,
  storyDate,
  fetchFeed,
  fetchResults,
  isResult,
  RESULTS_PAGE,
  NotFoundError,
  reportProblem,
  scoreCredit,
  sendCheckin,
  sendSectionFeedback,
  sendStoryFeedback,
  SOURCE_URL,
  sourceUrl,
  waitingForMayor,
} from './api';

function respond(status: number, body: unknown = {}) {
  const fetchMock = jest.fn(async (_url: string, _init?: RequestInit) => ({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  }));
  globalThis.fetch = fetchMock as unknown as typeof fetch;
  return fetchMock;
}

const url = (mock: jest.Mock) => new URL(mock.mock.calls[0][0] as string);

describe('fetchFeed', () => {
  it('asks for the recent window, with the reader’s region for local decisions', async () => {
    const mock = respond(200, { items: [], next_cursor: null });
    await fetchFeed('decisions', {
      since: '2026-12-01T00:00:00.000Z',
      limit: 100,
      region: 'us-oh',
    });
    const u = url(mock);
    expect(`${u.origin}${u.pathname}`).toBe(`${API_URL}/v1/feed/decisions`);
    expect(Object.fromEntries(u.searchParams)).toEqual({
      limit: '100',
      since: '2026-12-01T00:00:00.000Z',
      region: 'us-oh',
    });
  });

  it('asks for an earlier page, without a region when the reader has none', async () => {
    const mock = respond(200, { items: [], next_cursor: null });
    await fetchFeed('sports', { before: '2026-11-28T00:00:00Z', limit: 20, region: null });
    expect(Object.fromEntries(url(mock).searchParams)).toEqual({
      limit: '20',
      before: '2026-11-28T00:00:00Z',
    });
  });

  it('pages with a story’s time and id, so stories sharing a time aren’t skipped', async () => {
    const mock = respond(200, { items: [], next_cursor: null });
    const before = cursorAfter({ published_at: '2026-12-01T00:00:00+00:00', id: 'ab12' });
    expect(before).toBe('2026-12-01T00:00:00+00:00|ab12');
    await fetchFeed('decisions', { before, limit: 20 });
    expect(url(mock).searchParams.get('before')).toBe(before); // survives the query string
  });

  it('pages from where a late story is listed, not its date (#168)', () => {
    const late = { published_at: '2026-11-12T00:00:00+00:00', id: 'ab12' };
    expect(cursorAfter({ ...late, listed_at: '2026-12-03T11:30:00+00:00' })).toBe(
      '2026-12-03T11:30:00+00:00|ab12'
    );
    expect(cursorAfter(late)).toBe('2026-11-12T00:00:00+00:00|ab12'); // kept from before #168
  });

  it('fails on an error status', async () => {
    respond(503);
    await expect(fetchFeed('decisions', { limit: 1 })).rejects.toThrow('Request failed (503)');
    respond(503);
    await expect(fetchFeed('decisions', { limit: 1 })).rejects.not.toBeInstanceOf(NotFoundError);
  });

  it('says when the server has no such thing, apart from other failures', async () => {
    respond(404);
    await expect(fetchArticle('gone')).rejects.toBeInstanceOf(NotFoundError);
  });

  it('may use the device’s kept copy, unless asked for a fresh one', async () => {
    // A fresh request has an address of its own: Expo's fetch on a phone ignores `cache`.
    jest.spyOn(Date, 'now').mockReturnValue(1765055000000);
    const mock = respond(200, { items: [], next_cursor: null });
    const signal = new AbortController().signal;
    await fetchFeed('decisions', { limit: 1 }, { signal });
    await fetchFeed('decisions', { limit: 1 }, { signal, fresh: true });
    await fetchResults('2026-12-01T00:00:00.000Z', { fresh: true });
    await fetchArticle('a1');
    const asked = mock.mock.calls.map(([u]) => new URL(u).searchParams.get('_'));
    expect(asked).toEqual([null, '1765055000000', '1765055000000', null]);
    expect(new URL(mock.mock.calls[1][0]).searchParams.get('limit')).toBe('1'); // the rest stays
    expect(mock.mock.calls.map(([, init]) => init)).toEqual([
      { signal },
      { signal },
      { signal: undefined },
      { signal: undefined },
    ]);
    jest.restoreAllMocks();
  });
});

describe('fetchResults', () => {
  it('asks for every results league, never for teams', async () => {
    const mock = respond(200, { items: [] });
    await fetchResults('2026-12-01T00:00:00.000Z');
    const u = url(mock);
    expect(u.pathname).toBe('/v1/feed/sports/results');
    expect(u.searchParams.getAll('leagues')).toEqual([
      'nba',
      'nfl',
      'mlb',
      'wnba',
      'premier-league',
    ]);
    expect(u.searchParams.get('since')).toBe('2026-12-01T00:00:00.000Z');
    // As many games as the server sends at once, so a busy few days needs one answer at most.
    expect(u.searchParams.get('limit')).toBe(String(RESULTS_PAGE));
    expect([...u.searchParams.keys()].sort()).toEqual([
      'leagues',
      'leagues',
      'leagues',
      'leagues',
      'leagues',
      'limit',
      'since',
    ]);
  });

  it('reads on past a full page, so no followed team’s game is cut off', async () => {
    const game = (id: string) => ({ id }) as unknown as Article;
    const pages = [
      { items: [game('g1'), game('g2')], next_cursor: '2026-12-02T00:30:00+00:00|g2' },
      { items: [game('g3')], next_cursor: null },
    ];
    let answered = 0;
    const mock = jest.fn(async (_url: string, _init?: RequestInit) => {
      const page = pages[answered++];
      return { ok: true, status: 200, json: async () => page };
    });
    globalThis.fetch = mock as unknown as typeof fetch;
    const { items } = await fetchResults('2026-12-01T00:00:00.000Z');
    expect(items.map((g) => g.id)).toEqual(['g1', 'g2', 'g3']);
    const asked = mock.mock.calls.map(([u]) => new URL(u).searchParams);
    expect(asked.map((p) => p.get('before'))).toEqual([null, '2026-12-02T00:30:00+00:00|g2']);
    // The next page asks for the same leagues and window: still no teams.
    expect(asked[1].getAll('leagues')).toEqual(asked[0].getAll('leagues'));
    expect(asked[1].get('since')).toBe('2026-12-01T00:00:00.000Z');
  });

  it('stops after one answer from a server that doesn’t page, and after a few pages', async () => {
    const old = respond(200, { items: [{ id: 'g1' }] });
    await fetchResults('2026-12-01T00:00:00.000Z');
    expect(old).toHaveBeenCalledTimes(1);

    const endless = respond(200, { items: [{ id: 'g1' }], next_cursor: 'x|g1' });
    await fetchResults('2026-12-01T00:00:00.000Z');
    expect(endless).toHaveBeenCalledTimes(5);
  });

  it('tells final scores from stories', () => {
    expect(isResult({ source: { id: 'results-nba', name: 'NBA results', kind: 'results' } })).toBe(
      true
    );
    expect(isResult({ source: { id: 'espn', name: 'ESPN', kind: 'sports_media' } })).toBe(false);
  });

  it('credits each score to its service, in the words its terms ask for', () => {
    const score = (league: string) => ({
      source: { id: `results-${league}`, name: 'Results', kind: 'results' as const, league },
    });
    expect(scoreCredit(score('nba'))).toBe('BALLDONTLIE game data');
    for (const league of ['premier-league', 'champions-league']) {
      expect(scoreCredit(score(league))).toBe(
        'Football data provided by the Football-Data.org API'
      );
    }
    expect(scoreCredit(score('college-football'))).toBe('Data provided by CollegeFootballData.com');
    expect(scoreCredit(score('college-basketball'))).toBe(
      'Data provided by CollegeBasketballData.com'
    );
  });
});

describe('sending', () => {
  it('escapes story ids in paths', async () => {
    const mock = respond(200, {});
    await fetchArticle('a/b');
    expect(mock.mock.calls[0][0]).toBe(`${API_URL}/v1/articles/a%2Fb`);
  });

  it('sends a report with only the reason and note', async () => {
    const mock = respond(201);
    await reportProblem('a1', 'slanted', 'One side only.');
    const [path, init] = mock.mock.calls[0];
    expect(path).toBe(`${API_URL}/v1/articles/a1/reports`);
    expect(init?.method).toBe('POST');
    expect(JSON.parse(init?.body as string)).toEqual({ reason: 'slanted', note: 'One side only.' });
  });

  it.each([
    [429, 'Too many reports from this network. Try again later.'],
    [500, 'Couldn’t send the report (500).'],
  ])('explains a failed report (%i)', async (status, message) => {
    respond(status);
    await expect(reportProblem('a1', 'other', '')).rejects.toThrow(message);
  });

  it('sends feedback and check-ins with nothing about the reader', async () => {
    const mock = respond(201);
    await sendStoryFeedback('a1', { kind: 'not_for_me', reason: 'see_less', tag: 'topic:health' });
    await sendSectionFeedback('good_news', 'too_few');
    await sendCheckin(true);
    const bodies = mock.mock.calls.map(([path, init]) => [path, JSON.parse(init?.body as string)]);
    expect(bodies).toEqual([
      [
        `${API_URL}/v1/articles/a1/feedback`,
        { kind: 'not_for_me', reason: 'see_less', tag: 'topic:health' },
      ],
      [`${API_URL}/v1/feed/good_news/feedback`, { amount: 'too_few' }],
      [`${API_URL}/v1/checkins`, { returning: true }],
    ]);
  });

  it.each([
    [429, 'Too much feedback from this network. Try again later.'],
    [400, 'Couldn’t send that (400).'],
  ])('explains failed feedback (%i)', async (status, message) => {
    respond(status);
    await expect(sendStoryFeedback('a1', { kind: 'useful' })).rejects.toThrow(message);
  });

  it('fails a check-in on an error status', async () => {
    respond(500);
    await expect(sendCheckin(false)).rejects.toThrow('Check-in failed (500)');
  });
});

describe('listings', () => {
  it('fetches the corrections log and the sources', async () => {
    const mock = respond(200, []);
    await expect(fetchCorrections()).resolves.toEqual([]);
    await fetchSources();
    expect(mock.mock.calls.map(([path]) => path)).toEqual([
      `${API_URL}/v1/corrections`,
      `${API_URL}/v1/sources`,
    ]);
  });

  it('fetches the balance counts, or null while they aren’t published', async () => {
    const mock = respond(200, { stories: 3 });
    await expect(fetchBalance()).resolves.toEqual({ stories: 3 });
    expect(mock.mock.calls[0][0]).toBe(`${API_URL}/v1/balance`);
    respond(404);
    await expect(fetchBalance()).resolves.toBeNull();
    respond(500);
    await expect(fetchBalance()).rejects.toThrow('Request failed (500)');
  });

  it('formats dates for readers', () => {
    expect(formatDate('2026-12-04T12:00:00Z')).toMatch(/Dec 4, 2026|4 Dec 2026/);
  });

  it.each([
    ['America/Chicago', /Dec 3|3 Dec/],
    ['Pacific/Auckland', /Dec 4|4 Dec/],
    ['UTC', /Dec 4|4 Dec/],
  ])(
    'shows a plain date on its own day, and any time in the reader’s zone, in %s',
    (zone, lateDay) => {
      // The day the server names for a law signed December 4 (#380).
      expect(formatDate('2026-12-04', zone)).toMatch(/Dec 4, 2026|4 Dec 2026/);
      // A real time stays in the reader's zone: 03:00 UTC is still December 3 in Chicago, and so
      // is midnight UTC (#428).
      expect(formatDate('2026-12-04T03:00:00+00:00', zone)).toMatch(lateDay);
      expect(formatDate('2026-12-04T00:00:00+00:00', zone)).toMatch(lateDay);
    }
  );

  it.each(['America/Los_Angeles', 'America/New_York', 'UTC', 'Pacific/Auckland'])(
    'shows a story on the day the server names, in %s (#380)',
    (zone) => {
      const dec21 = /Dec 21, 2026|21 Dec 2026/;
      // A Federal Register rule, a Knowable story and a 7 pm game in New York.
      for (const time of ['2026-12-21T05:00:00', '2026-12-21T00:00:21', '2026-12-22T00:00:00']) {
        const story = { published_at: `${time}+00:00`, day: '2026-12-21' };
        expect(storyDate(story, zone)).toMatch(dec21);
      }
    }
  );

  it('shows a story’s time in the reader’s zone when the server names no day', () => {
    const late = '2026-12-04T03:00:00+00:00';
    const dec3 = /Dec 3, 2026|3 Dec 2026/;
    expect(storyDate({ published_at: late, day: null }, 'America/Chicago')).toMatch(dec3);
    expect(storyDate({ published_at: late }, 'America/Chicago')).toMatch(dec3); // an older API
    // A story at midnight UTC with no day is a real time, 6 pm the evening before in Chicago
    // (#428). A law kept on the device before #380 shows that day too.
    const midnight = { published_at: '2026-12-04T00:00:00+00:00' };
    expect(storyDate(midnight, 'America/Chicago')).toMatch(dec3);
  });
});

describe('categoryInfo', () => {
  it('finds a story’s section', () => {
    expect(categoryInfo('good_news')?.title).toBe('Good News');
  });

  it('has none for a category the app doesn’t show', () => {
    // "none" is a rejected article's category; "toString" is on every object.
    for (const unknown of ['none', 'local_news', 'toString', '']) {
      expect(categoryInfo(unknown)).toBeUndefined();
    }
  });
});

describe('documentLabel', () => {
  it('names the document a story links to', () => {
    expect(documentLabel('federal_rule')).toBe('Read the rule');
    expect(documentLabel('federal_notice')).toBe('Read the notice');
  });

  it('reads a kind added after this build as a plain document', () => {
    for (const unknown of ['eu_law', 'toString', '']) {
      expect(documentLabel(unknown)).toBe('Read the document');
    }
  });
});

describe('waitingForMayor', () => {
  const noon = new Date('2026-12-16T12:00:00Z');

  it('lasts through the last day of the mayor’s time, in UTC', () => {
    expect(waitingForMayor({ mayor_until: '2026-12-16' }, noon)).toBe(true);
    expect(waitingForMayor({ mayor_until: '2026-12-17' }, noon)).toBe(true);
    expect(waitingForMayor({ mayor_until: '2026-12-15' }, noon)).toBe(false);
    // Still December 16 in UTC, whatever the reader's own zone says.
    expect(waitingForMayor({ mayor_until: '2026-12-16' }, new Date('2026-12-16T23:59:59Z'))).toBe(
      true
    );
  });

  it('is only for a city decision the mayor can veto, while it’s in the feed', () => {
    expect(waitingForMayor({}, noon)).toBe(false);
    expect(waitingForMayor({ mayor_until: null }, noon)).toBe(false);
    expect(waitingForMayor({ mayor_until: '2026-12-16', state: 'published' }, noon)).toBe(true);
    expect(waitingForMayor({ mayor_until: '2026-12-16', state: 'retracted' }, noon)).toBe(false);
  });
});

describe('what “Why is this here?” says of the bar', () => {
  it('gives each section its own numbers', () => {
    expect(barNotes('sports').substance).toContain('scoring 2 or more');
    expect(barNotes('good_news').substance).toContain('scoring 3 or more');
    expect(barNotes('good_news').sensationalism).toContain('scoring 2 or less');
  });

  it('says Decisions have no limit on the source’s tone', () => {
    expect(barNotes('decisions').sensationalism).toContain('no limit');
  });

  it('says nothing of a section it doesn’t know', () => {
    expect(barNotes('new-section')).toEqual({ substance: '', sensationalism: '' });
  });
});

describe('the Source code link (#429)', () => {
  const REPO = 'https://github.com/JustinGOrefice/NoNews';

  it('goes to the commit the build was made from', () => {
    expect(sourceUrl('a20b993')).toBe(`${REPO}/tree/a20b993`);
    const full = 'a20b993805933ed1033e2db70df8854eff2f1cd1';
    expect(sourceUrl(full)).toBe(`${REPO}/tree/${full}`);
    expect(sourceUrl(' A20B993\n')).toBe(`${REPO}/tree/a20b993`);
  });

  it.each([undefined, '', 'main', 'a20b99', 'a20b993/../../x', 'a20b993 b53e370', 'a'.repeat(41)])(
    'goes to the repository for %p, which isn’t a commit id',
    (commit) => expect(sourceUrl(commit)).toBe(REPO)
  );

  it('is the repository in a build given no commit', () => {
    expect(SOURCE_URL).toBe(REPO);
  });
});

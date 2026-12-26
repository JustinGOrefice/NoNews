/**
 * About says NoNews's stories come only from the sources it lists, so it accounts for every one
 * of them and says who sees the ones not everybody does (#381).
 */
import { render, screen } from '@testing-library/react-native';

import AboutScreen from '@/app/(tabs)/about';
import type { Source } from '@/lib/api';
import { US_CITIES, US_STATES } from '@/lib/interests';

jest.mock('expo-router', () => ({
  Link: ({ children }: { children: React.ReactNode }) => children,
  useFocusEffect: (load: () => () => void) => jest.requireActual('react').useEffect(load, [load]),
}));
jest.mock('@/components/digest-settings', () => ({ DigestSettings: () => null }));
jest.mock('@/components/checkin-settings', () => ({ CheckinSettings: () => null }));

const source = (id: string, name: string, extra: Partial<Source> = {}): Source => ({
  id,
  name,
  kind: 'primary',
  homepage: `https://example.org/${id}`,
  scope: null,
  league: null,
  ...extra,
});
const NPR = source('npr-politics', 'NPR Politics', { kind: 'public_broadcaster' });
const CBC = source('cbc-politics', 'CBC News: Politics', { scope: 'ca' });
const GAZETTE = source('ca-gazette', 'Canada Gazette', { scope: 'ca' });
const BBC_UK = source('bbc-news-uk', 'BBC News UK', { scope: 'gb' });
const LEGISLATURES = Object.entries(US_STATES).map(([code, name]) =>
  source(`${code}-legislature`, `${name} Legislature`, { scope: `us-${code}` })
);
const COUNCILS = Object.entries(US_CITIES).map(([scope, name]) =>
  source(`${scope.split('-')[2]}-council`, `${name} City Council`, { scope })
);
const score = (league: string, name: string) =>
  source(`results-${league}`, `${name} results`, { kind: 'results', league });
const SCORES = [
  score('nba', 'NBA'),
  score('nfl', 'NFL'),
  score('mlb', 'MLB'),
  score('wnba', 'WNBA'),
  score('premier-league', 'Premier League'),
];

async function showSources(sources: object[]) {
  globalThis.fetch = jest.fn(async (url: string) => {
    const balance = url.endsWith('/v1/balance');
    return { ok: !balance, status: balance ? 404 : 200, json: async () => sources };
  }) as unknown as typeof fetch;
  await render(<AboutScreen />);
  await screen.findByText('NPR Politics');
}

/** Every line of the source list, from its heading down. */
function listed(): string[] {
  const texts = screen.getAllByText(/./).map((node) => [node.props.children].flat(9).join(''));
  return texts.slice(texts.indexOf('Sources') + 1);
}

it('lists each source under who sees it, with one entry for states, cities and scores', async () => {
  await showSources([NPR, CBC, BBC_UK, ...LEGISLATURES, ...COUNCILS, GAZETTE, ...SCORES]);
  expect(listed()).toEqual([
    'Some are only for readers who pick a place or follow a team in Your interests.',
    'For every reader',
    'NPR Politics',
    'Public broadcaster',
    'For readers in the United Kingdom',
    'BBC News UK',
    'Primary source',
    'For readers in Canada',
    'CBC News: Politics',
    'Primary source',
    'Canada Gazette',
    'Primary source',
    'For readers who pick a U.S. state',
    'State legislatures',
    'Primary source',
    'All 50 states and D.C. Each state’s laws are shown only to its own readers.',
    'Records from Open States',
    'For readers who pick a U.S. city',
    'City councils',
    'Primary source',
    'Baltimore, Boston, Chicago, Columbus, Denver, Fresno, Houston, Kansas City, Louisville, ' +
      'Madison, Mesa, Milwaukee, Nashville, New York City, Newark, Oakland, Philadelphia, ' +
      'Phoenix, Pittsburgh, Richmond, Sacramento, Saint Paul, San José and Seattle.',
    'Each council’s decisions come from the city’s own records and are shown only to that ' +
      'city’s readers.',
    'For readers who follow a team',
    'Final scores',
    'Final score',
    'Each score is shown only to readers who follow one of the teams.',
    'NBA, NFL, MLB and WNBA',
    'BALLDONTLIE game data',
    'Premier League',
    'Football data provided by the Football-Data.org API',
  ]);
});

it('says playoff scores are for every reader, once they are a source (#404)', async () => {
  const playoffs = source('playoffs-nba', 'NBA playoffs', {
    kind: 'results',
    league: 'nba',
    postseason: true,
  });
  await showSources([NPR, ...SCORES, playoffs]);
  const lines = listed();
  expect(lines.slice(lines.indexOf('Final scores') - 1)).toEqual([
    'For every reader, and readers who follow a team',
    'Final scores',
    'Final score',
    'Playoff, knockout and NCAA tournament scores are shown to every reader. Other scores are shown only to ' +
      'readers who follow one of the teams.',
    'NBA, NFL, MLB and WNBA',
    'BALLDONTLIE game data',
    'Premier League',
    'Football data provided by the Football-Data.org API',
  ]);
});

it('names the licence of a source that asks for it, with a link', async () => {
  const licence = { name: 'Open Government Licence v3.0', url: 'https://example.org/ogl' };
  await showSources([NPR, { ...BBC_UK, name: 'legislation.gov.uk', licence }]);
  const lines = listed();
  expect(lines.slice(lines.indexOf('legislation.gov.uk'))).toEqual([
    'legislation.gov.uk',
    'Reused, with changes, under:',
    'Open Government Licence v3.0',
    'Primary source',
  ]);
});

it('shows a list from before #381 as it is, and doesn’t say who sees it', async () => {
  const old = [NPR, CBC].map(({ id, name, kind, homepage }) => ({ id, name, kind, homepage }));
  await showSources(old);
  expect(listed()).toEqual([
    'NPR Politics',
    'Public broadcaster',
    'CBC News: Politics',
    'Primary source',
  ]);
});

it('keeps a row for a source of a place or league this build doesn’t know', async () => {
  await showSources([
    NPR,
    source('fr-parliament', 'Parlement (France)', { scope: 'fr' }),
    source('on-legislature', 'Legislature of Ontario', { scope: 'ca-on' }),
    source('tacoma-council', 'Tacoma City Council', { scope: 'us-wa-tacoma' }),
    source('oh-supreme-court', 'Supreme Court of Ohio', { scope: 'us-oh' }),
    score('la-liga', 'La Liga'),
  ]);
  const lines = listed();
  expect(lines.slice(lines.indexOf('For some readers only'))).toEqual([
    'For some readers only',
    'Parlement (France)',
    'Primary source',
    'Legislature of Ontario',
    'Primary source',
    'Tacoma City Council',
    'Primary source',
    'Supreme Court of Ohio',
    'Primary source',
    'La Liga results',
    'Final score',
  ]);
});

it('names a city council’s licence in the City councils entry (#439)', async () => {
  const licence = { name: 'CC BY-NC-SA 3.0 US', url: 'https://example.org/by-nc-sa' };
  const councils = COUNCILS.map((c) => (c.id === 'mesa-council' ? { ...c, licence } : c));
  await showSources([NPR, ...councils]);
  const lines = listed();
  expect(lines.slice(lines.indexOf('City councils') + 3)).toEqual([
    'Each council’s decisions come from the city’s own records and are shown only to that ' +
      'city’s readers.',
    'Mesa City Council: reused, with changes, under:',
    'CC BY-NC-SA 3.0 US',
  ]);
});

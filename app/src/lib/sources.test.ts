import type { Source } from './api';
import { US_STATES } from './interests';
import { citiesCovered, groupSources, scoreServices, statesCovered } from './sources';

const source = (id: string, extra: Partial<Source> = {}): Source => ({
  id,
  name: id,
  kind: 'primary',
  ...extra,
});
const legislature = (code: string) => source(`${code}-legislature`, { scope: `us-${code}` });

it('puts every source in exactly one group', () => {
  const sources = [
    source('un-news'),
    source('cbc-politics', { scope: 'ca' }),
    source('us-courts', { scope: 'us' }),
    legislature('oh'),
    source('oh-supreme-court', { scope: 'us-oh' }),
    source('columbus-council', { scope: 'us-oh-columbus' }),
    source('columbus-schools', { scope: 'us-oh-columbus' }),
    source('results-nba', { kind: 'results', league: 'nba' }),
    source('results-nhl', { kind: 'results', league: 'nhl' }),
    source('al-legislature', { scope: 'al' }), // Albania's, not Alabama's
  ];
  const groups = groupSources(sources);
  const ids = (list: Source[]) => list.map((s) => s.id);
  expect(ids(groups.everyone)).toEqual(['un-news']);
  expect(groups.countries.map((c) => [c.place, ...ids(c.sources)])).toEqual([
    ['the United States', 'us-courts'],
    ['Canada', 'cbc-politics'],
  ]);
  expect(ids(groups.legislatures)).toEqual(['oh-legislature']);
  expect(ids(groups.councils)).toEqual(['columbus-council']);
  expect(ids(groups.scores)).toEqual(['results-nba']);
  expect(ids(groups.other)).toEqual([
    'oh-supreme-court',
    'columbus-schools',
    'results-nhl',
    'al-legislature',
  ]);
});

it('counts the states instead of assuming all of them', () => {
  const all = Object.keys(US_STATES).map(legislature);
  expect(statesCovered(all)).toBe('All 50 states and D.C.');
  expect(statesCovered(all.filter((s) => s.scope !== 'us-dc'))).toBe('All 50 states.');
  expect(statesCovered(all.filter((s) => s.scope !== 'us-oh'))).toBe('49 states and D.C.');
});

it('names cities in order, and one city alone', () => {
  const council = (scope: string) => source(`${scope}-council`, { scope });
  expect(citiesCovered([council('us-wa-seattle')])).toBe('Seattle.');
  expect(citiesCovered(['us-wa-seattle', 'us-ca-sanjose', 'us-mn-stpaul'].map(council))).toBe(
    'Saint Paul, San José and Seattle.'
  );
});

it('links each scores service to its own site', () => {
  const score = (league: string, homepage: string) =>
    source(`results-${league}`, { kind: 'results', league, homepage });
  expect(
    scoreServices([
      score('nba', 'https://www.balldontlie.io/'),
      score('premier-league', 'https://www.football-data.org/'),
      score('nfl', 'https://www.balldontlie.io/'),
    ])
  ).toEqual([
    {
      credit: 'BALLDONTLIE game data',
      homepage: 'https://www.balldontlie.io/',
      leagues: 'NBA and NFL',
    },
    {
      credit: 'Football data provided by the Football-Data.org API',
      homepage: 'https://www.football-data.org/',
      leagues: 'Premier League',
    },
  ]);
});

it('names a league once when its playoffs are a source of their own (#404)', () => {
  const nba = { kind: 'results' as const, league: 'nba', homepage: 'https://www.balldontlie.io/' };
  expect(
    scoreServices([source('results-nba', nba), source('playoffs-nba', { ...nba, postseason: true })])
  ).toEqual([
    { credit: 'BALLDONTLIE game data', homepage: 'https://www.balldontlie.io/', leagues: 'NBA' },
  ]);
});

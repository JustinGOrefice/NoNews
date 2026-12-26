import type { Source } from './api';
import { US_STATES } from './interests';
import {
  citiesCovered,
  groupSources,
  offeredCities,
  scoreServices,
  statesCovered,
} from './sources';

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

it('offers the cities whose council the server marks as offered, and no other place', () => {
  const offered = offeredCities([
    source('chicago-council', { scope: 'us-il-chicago', offered: true }),
    source('houston-council', { scope: 'us-tx-houston' }), // a list from before the mark
    source('seattle-council', { scope: 'us-wa-seattle', offered: false }), // gets nothing (#283)
    legislature('wa'),
    source('columbus-schools', { scope: 'us-oh-columbus' }),
    source('un-news'),
  ]);
  expect(offered).toEqual(new Set(['us-il-chicago', 'us-tx-houston']));
  expect(offeredCities([]).size).toBe(0);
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
  const nba = { kind: 'results' as const, league: 'nba' };
  const both = [source('results-nba', nba), source('playoffs-nba', { ...nba, postseason: true })];
  expect(scoreServices(both).map((service) => service.leagues)).toEqual(['NBA']);
});

it('lists the Champions League’s knockout scores beside the Premier League’s (#404)', () => {
  const knockout = source('playoffs-champions-league', {
    kind: 'results',
    league: 'champions-league',
    postseason: true,
  });
  const premier = source('results-premier-league', { kind: 'results', league: 'premier-league' });
  expect(groupSources([premier, knockout]).scores).toEqual([premier, knockout]);
  expect(scoreServices([premier, knockout]).map((service) => service.leagues)).toEqual([
    'Premier League and Champions League',
  ]);
});

it('lists the College Football Playoff by its own name and service (#461)', () => {
  const playoff = source('playoffs-college-football', {
    kind: 'results',
    league: 'college-football',
    postseason: true,
    homepage: 'https://collegefootballdata.com/',
  });
  expect(groupSources([playoff]).scores).toEqual([playoff]);
  expect(scoreServices([playoff])).toEqual([
    {
      credit: 'Data provided by CollegeFootballData.com',
      homepage: 'https://collegefootballdata.com/',
      leagues: 'College Football Playoff',
    },
  ]);
});

it('lists the men’s NCAA basketball tournament by its own name and service (#464)', () => {
  const madness = source('playoffs-college-basketball', {
    kind: 'results',
    league: 'college-basketball',
    postseason: true,
    homepage: 'https://collegebasketballdata.com/',
  });
  expect(groupSources([madness]).scores).toEqual([madness]);
  expect(scoreServices([madness])).toEqual([
    {
      credit: 'Data provided by CollegeBasketballData.com',
      homepage: 'https://collegebasketballdata.com/',
      leagues: 'NCAA men’s basketball tournament',
    },
  ]);
});

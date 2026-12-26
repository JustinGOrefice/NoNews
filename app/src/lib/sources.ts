/**
 * The About tab's source list, grouped by who sees each source's stories (#381). The server's
 * list is flat, with a source for every state and city, so those share one entry each.
 */
import {
  CHAMPIONS_LEAGUE,
  COLLEGE_BASKETBALL,
  COLLEGE_FOOTBALL,
  RESULTS_LEAGUES,
  scoreCredit,
  type Source,
} from '@/lib/api';
import {
  COUNTRIES,
  interestLabel,
  placeName,
  regionLabel,
  US_CITIES,
  US_STATES,
} from '@/lib/interests';

export type SourceGroups = {
  /**
   * Shown to every reader. A list from a server before #381, which a phone can keep for a day,
   * doesn't say who sees what: all of it lands here.
   */
  everyone: Source[];
  /** Shown only to one country's readers. `place` reads after "in": "the United Kingdom". */
  countries: { place: string; sources: Source[] }[];
  legislatures: Source[];
  councils: Source[];
  scores: Source[];
  /** Shown only to some readers, in a way added to the server after this build. */
  other: Source[];
};

/** Leagues with scores for every reader only: no regular season to follow, so named for the event. */
const EVENTS: Record<string, string> = {
  [CHAMPIONS_LEAGUE]: 'Champions League',
  [COLLEGE_FOOTBALL]: 'College Football Playoff',
  [COLLEGE_BASKETBALL]: 'NCAA men’s basketball tournament',
};
const SCORE_LEAGUES: readonly string[] = [...RESULTS_LEAGUES, ...Object.keys(EVENTS)];

/** The group a source is in: a country's code, or a key of SourceGroups. */
function groupOf({ id, scope, league }: Source): string {
  if (league) return SCORE_LEAGUES.includes(league) ? 'scores' : 'other';
  if (!scope) return 'everyone';
  if (Object.hasOwn(COUNTRIES, scope)) return scope;
  // By id as well as place: a state's or city's other sources would need a row of their own.
  const state = scope.startsWith('us-') ? scope.slice('us-'.length) : '';
  if (id.endsWith('-legislature') && Object.hasOwn(US_STATES, state)) return 'legislatures';
  if (id.endsWith('-council') && Object.hasOwn(US_CITIES, scope)) return 'councils';
  return 'other';
}

export function groupSources(sources: Source[]): SourceGroups {
  const inGroup = (group: string) => sources.filter((s) => groupOf(s) === group);
  return {
    everyone: inGroup('everyone'),
    countries: Object.keys(COUNTRIES)
      .map((code) => ({ place: placeName(code), sources: inGroup(code) }))
      .filter((country) => country.sources.length > 0),
    legislatures: inGroup('legislatures'),
    councils: inGroup('councils'),
    scores: inGroup('scores'),
    other: inGroup('other'),
  };
}

/**
 * The cities readers are offered, by region code: those whose council the server's list marks as
 * offered. The server marks a city it can't get decisions from for now (#283, #81), so offering
 * it again needs no new build of the app. A list from before then has no mark: all are offered.
 */
export function offeredCities(sources: Source[]): Set<string> {
  return new Set(
    groupSources(sources)
      .councils.filter((s) => s.offered !== false)
      .map((s) => s.scope ?? '')
  );
}

/** "Boston, Chicago and Denver" */
function listNames(names: string[]): string {
  return names.length < 2 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`;
}

/** "All 50 states and D.C.", counted from the list. */
export function statesCovered(legislatures: Source[]): string {
  const states = legislatures.filter((s) => s.scope !== 'us-dc').length;
  const all = states === Object.keys(US_STATES).length - 1; // US_STATES has D.C. too
  const counted = `${all ? 'All ' : ''}${states} states`;
  return states < legislatures.length ? `${counted} and D.C.` : `${counted}.`;
}

/** The councils' cities by name, in order. */
export function citiesCovered(councils: Source[]): string {
  const names = councils.map((s) => regionLabel(s.scope ?? ''));
  return `${listNames(names.sort((a, b) => a.localeCompare(b)))}.`;
}

/** A scores source's league, or the event when that's all the source has. */
function scoreLeague({ league }: Source): string {
  return EVENTS[league ?? ''] ?? interestLabel(`league:${league}`);
}

/** Each scores service, credited in its own words, and the leagues whose scores it sends. */
export function scoreServices(
  scores: Source[]
): { credit: string; homepage?: string; leagues: string }[] {
  const credits = [...new Set(scores.map((source) => scoreCredit({ source })))];
  return credits.map((credit) => {
    const from = scores.filter((source) => scoreCredit({ source }) === credit);
    // A league's regular season and its playoffs are two sources with one name (#404).
    const leagues = [...new Set(from.map(scoreLeague))];
    return { credit, homepage: from[0].homepage, leagues: listNames(leagues) };
  });
}

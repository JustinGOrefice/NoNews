/**
 * Personalization, kept on this device only. A reader follows topics, sports and teams, picks a
 * region, can see less of a topic, and can prefer quick updates or long reads. That only
 * reorders a section: nothing is ever hidden, and the most significant Decisions stay at the top,
 * except U.S.-only ones for a reader in another country (wiki: Personalization).
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useSyncExternalStore } from 'react';

import type { Article, Format } from '@/lib/api';
import { readOnce, readStored } from '@/lib/stored';

// Keep in step with backend/src/nonews/interests.py, the lists the classifier picks from.
export const TOPIC_LABELS: Record<string, string> = {
  economy: 'Economy & business',
  work: 'Jobs & work',
  health: 'Health',
  science: 'Science',
  space: 'Space',
  environment: 'Environment & climate',
  energy: 'Energy',
  technology: 'Technology',
  courts: 'Courts & law',
  elections: 'Elections & voting',
  government: 'Government & budgets',
  security: 'Defense & security',
  immigration: 'Immigration',
  education: 'Education',
  housing: 'Housing',
  transportation: 'Transportation',
  'public-safety': 'Public safety',
  rights: 'Civil rights',
  consumers: 'Consumers & money',
  food: 'Food & farming',
  world: 'World affairs',
  community: 'Communities',
  culture: 'Culture & history',
};

export const LEAGUE_LABELS: Record<string, string> = {
  nfl: 'NFL',
  nba: 'NBA',
  wnba: 'WNBA',
  mlb: 'MLB',
  nhl: 'NHL',
  mls: 'MLS',
  nwsl: 'NWSL',
  'college-football': 'College football',
  'college-basketball': 'College basketball',
  'premier-league': 'Premier League',
  'club-soccer': 'Other club soccer',
  'international-soccer': 'International soccer',
  tennis: 'Tennis',
  golf: 'Golf',
  motorsport: 'Motorsport',
  cricket: 'Cricket',
  rugby: 'Rugby',
  olympics: 'Olympics',
  athletics: 'Track & field',
  cycling: 'Cycling',
  'other-sports': 'Other sports',
};

/**
 * Countries a reader can pick as their region, by ISO code. India and New Zealand have no
 * source of their own for now (#226; RNZ is paused, #404): their readers get the stories shown
 * to everyone.
 */
export const COUNTRIES: Record<string, string> = {
  us: 'United States',
  gb: 'United Kingdom',
  ca: 'Canada',
  au: 'Australia',
  ie: 'Ireland',
  nz: 'New Zealand',
  in: 'India',
};

export const US_STATES: Record<string, string> = {
  al: 'Alabama',
  ak: 'Alaska',
  az: 'Arizona',
  ar: 'Arkansas',
  ca: 'California',
  co: 'Colorado',
  ct: 'Connecticut',
  de: 'Delaware',
  dc: 'District of Columbia',
  fl: 'Florida',
  ga: 'Georgia',
  hi: 'Hawaii',
  id: 'Idaho',
  il: 'Illinois',
  in: 'Indiana',
  ia: 'Iowa',
  ks: 'Kansas',
  ky: 'Kentucky',
  la: 'Louisiana',
  me: 'Maine',
  md: 'Maryland',
  ma: 'Massachusetts',
  mi: 'Michigan',
  mn: 'Minnesota',
  ms: 'Mississippi',
  mo: 'Missouri',
  mt: 'Montana',
  ne: 'Nebraska',
  nv: 'Nevada',
  nh: 'New Hampshire',
  nj: 'New Jersey',
  nm: 'New Mexico',
  ny: 'New York',
  nc: 'North Carolina',
  nd: 'North Dakota',
  oh: 'Ohio',
  ok: 'Oklahoma',
  or: 'Oregon',
  pa: 'Pennsylvania',
  ri: 'Rhode Island',
  sc: 'South Carolina',
  sd: 'South Dakota',
  tn: 'Tennessee',
  tx: 'Texas',
  ut: 'Utah',
  vt: 'Vermont',
  va: 'Virginia',
  wa: 'Washington',
  wv: 'West Virginia',
  wi: 'Wisconsin',
  wy: 'Wyoming',
};

/** An interest: "topic:health", "league:nba" or "team:Boston Celtics". */
export type Interest = `${'topic' | 'league' | 'team'}:${string}`;

export type Interests = {
  follow: Interest[];
  less: Interest[];
  /** A country code ("us") or a U.S. state ("us-oh"); null for none. */
  region: string | null;
  /** Quick updates or long reads first within each group; null for no preference. */
  prefer: Format | null;
  /** The reader closed the "make NoNews yours" card. */
  introDone: boolean;
};

const KEY = 'nonews.interests.v1';
const EMPTY: Interests = { follow: [], less: [], region: null, prefer: null, introDone: false };

let current: Interests = EMPTY;
/** What is on the device: what `load` read, or the newest write that finished. */
let stored: Interests = EMPTY;
/** Writes still in progress, by number. They may yet be stored. */
const pending = new Map<number, Interests>();
/** Writes are numbered as they start: the newest one stored, and the one `current` shows. */
let writes = 0;
let storedWrite = 0;
let shownWrite = 0;
/** Set once the stored interests are read: until then, `current` is empty, not the reader's. */
let ready = false;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

/**
 * Read once. If the device can't be read, the feeds go on with no interests (rather than wait),
 * and a change reads again first (#188).
 */
const load = readOnce(async () => {
  try {
    current = await readStored(KEY, (raw) => ({
      ...EMPTY,
      ...(raw ? (JSON.parse(raw) as Partial<Interests>) : {}),
    }));
    stored = current;
  } finally {
    // Always a new object, so screens re-render and see `ready`.
    current = { ...current };
    ready = true;
    emit();
  }
});

/** Store a change built on what is stored: never on interests that couldn't be read (#188). */
async function update(change: (i: Interests) => Partial<Interests>): Promise<void> {
  await load();
  const next = { ...current, ...change(current) };
  const write = ++writes;
  current = next;
  shownWrite = write;
  pending.set(write, next);
  emit();
  return AsyncStorage.setItem(KEY, JSON.stringify(next)).then(
    () => {
      pending.delete(write);
      if (write < storedWrite) return;
      stored = next;
      storedWrite = write;
      // The screen went back to an older state after a later change failed: this is newer.
      if (shownWrite < write) show(next, write);
    },
    (e: unknown) => {
      pending.delete(write);
      // Not saved: go back, so tapping again retries the change instead of undoing it (#137).
      // A later change saves everything, this one included, so leave that.
      if (shownWrite === write) showNewestNotFailed();
      throw e;
    }
  );
}

/**
 * The newest write that hasn't failed: one still in progress, or else what is stored. Never an
 * earlier write that failed, nor one older than that, which a later tap would then build on and
 * so lose the changes in between.
 */
function showNewestNotFailed() {
  let [state, write] = [stored, storedWrite];
  for (const [w, s] of pending) if (w > write) [state, write] = [s, w];
  show(state, write);
}

function show(state: Interests, write: number) {
  current = state;
  shownWrite = write;
  emit();
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  load().catch(() => {});
  return () => listeners.delete(listener);
}

export function useInterests(): Interests {
  return useSyncExternalStore(
    subscribe,
    () => current,
    () => current
  );
}

/**
 * Whether the stored interests have been read. Before that, `useInterests` gives empty ones, so
 * whatever depends on the reader's interests waits for this (#139).
 */
export function interestsReady(): boolean {
  return ready;
}

/**
 * The reader's region, once the stored interests are read. Throws if they can't be read, so a
 * caller that depends on the region (the check-in's default, #421) waits rather than guesses.
 */
export async function storedRegion(): Promise<string | null> {
  await load();
  return current.region;
}

export function hasInterests(i: Interests): boolean {
  return i.follow.length > 0 || i.less.length > 0 || i.region !== null || i.prefer !== null;
}

const without = (list: Interest[], x: Interest) => list.filter((y) => y !== x);

/** Follow an interest (and stop seeing less of it), or stop following it. */
export function toggleFollow(x: Interest): Promise<void> {
  return update((i) => ({
    follow: i.follow.includes(x) ? without(i.follow, x) : [...i.follow, x],
    less: without(i.less, x),
  }));
}

/** See less of an interest (and stop following it), or undo that. */
export function toggleLess(x: Interest): Promise<void> {
  return update((i) => ({
    less: i.less.includes(x) ? without(i.less, x) : [...i.less, x],
    follow: without(i.follow, x),
  }));
}

export function setRegion(region: string | null): Promise<void> {
  return update(() => ({ region }));
}

export function setPrefer(prefer: Format | null): Promise<void> {
  return update(() => ({ prefer }));
}

export const FORMAT_LABELS: Record<Format, string> = {
  quick: 'Quick updates',
  long: 'Long reads',
};

export function finishIntro(): Promise<void> {
  return update(() => ({ introDone: true }));
}

export function interestLabel(x: Interest): string {
  const [kind, value] = [x.slice(0, x.indexOf(':')), x.slice(x.indexOf(':') + 1)];
  if (kind === 'topic') return TOPIC_LABELS[value] ?? value;
  if (kind === 'league') return LEAGUE_LABELS[value] ?? value;
  return value;
}

export function regionLabel(code: string): string {
  const [country, state, city] = code.split('-');
  if (city) return US_CITIES[code] ?? code.toUpperCase();
  if (state) return US_STATES[state] ?? code.toUpperCase();
  return COUNTRIES[country] ?? code.toUpperCase();
}

/** How many followed interests the summary names before it says "and N more". */
export const SUMMARY_NAMES = 3;

/**
 * One line of what the reader has picked, kept in view at the bottom of the interests screen so
 * each tap shows what it changed (#137).
 */
export function interestsSummary(i: Interests): string {
  const names = (list: Interest[]) => {
    const shown = list.slice(0, SUMMARY_NAMES).map(interestLabel).join(', ');
    const more = list.length - SUMMARY_NAMES;
    return more > 0 ? `${shown} and ${more} more` : shown;
  };
  const parts: string[] = [];
  if (i.follow.length > 0) parts.push(`Following ${names(i.follow)}`);
  if (i.region) parts.push(`Region: ${regionLabel(i.region)}`);
  if (i.prefer) parts.push(`${FORMAT_LABELS[i.prefer]} first`);
  if (i.less.length > 0) parts.push(`Seeing less of ${names(i.less)}`);
  return parts.length > 0 ? parts.join(' · ') : 'Nothing picked yet.';
}

/**
 * Cities whose council decisions NoNews covers, by region code ("us-<state>-<city>"). Must
 * match CITIES in the backend's sources.py (a backend test checks).
 */
export const US_CITIES: Record<string, string> = {
  'us-md-baltimore': 'Baltimore',
  'us-ma-boston': 'Boston',
  'us-il-chicago': 'Chicago',
  'us-oh-columbus': 'Columbus',
  'us-co-denver': 'Denver',
  'us-ca-fresno': 'Fresno',
  'us-tx-houston': 'Houston',
  'us-mo-kansascity': 'Kansas City',
  'us-ky-louisville': 'Louisville',
  'us-wi-madison': 'Madison',
  'us-az-mesa': 'Mesa',
  'us-wi-milwaukee': 'Milwaukee',
  'us-tn-nashville': 'Nashville',
  'us-nj-newark': 'Newark',
  'us-ny-nyc': 'New York City',
  'us-ca-oakland': 'Oakland',
  'us-pa-philadelphia': 'Philadelphia',
  'us-az-phoenix': 'Phoenix',
  'us-pa-pittsburgh': 'Pittsburgh',
  'us-va-richmond': 'Richmond',
  'us-ca-sacramento': 'Sacramento',
  'us-ca-sanjose': 'San José',
  'us-wa-seattle': 'Seattle',
  'us-mn-stpaul': 'Saint Paul',
};

/** The covered cities in a state ("us-pa"), by name. */
export function citiesIn(state: string): [string, string][] {
  return Object.entries(US_CITIES)
    .filter(([code]) => code.startsWith(`${state}-`))
    .sort(([, a], [, b]) => a.localeCompare(b));
}

/**
 * The cities the picker shows in a state, by name: those offered (`offered`, null until the
 * server's list is in), and the reader's own city even when it isn't, so their pick still shows.
 */
export function cityChoices(
  state: string,
  offered: ReadonlySet<string> | null,
  region: string | null
): [string, string][] {
  return citiesIn(state).filter(([code]) => code === region || offered?.has(code) === true);
}

/**
 * Said under Your city when the reader picked a city before NoNews stopped offering it, because
 * it gets no decisions for now (#283, #81). Null otherwise, and while the list isn't in.
 */
export function cityOnHoldNote(
  region: string | null,
  offered: ReadonlySet<string> | null
): string | null {
  if (!region || !Object.hasOwn(US_CITIES, region) || !offered || offered.has(region)) return null;
  return `No new decisions from ${US_CITIES[region]} for now: NoNews can’t get its council’s records at the moment.`;
}

/** The state part of a region code: "us-wa" for "us-wa-seattle" or "us-wa"; else null. */
export function stateOf(region: string | null): string | null {
  const parts = region?.split('-') ?? [];
  return parts.length >= 2 ? `${parts[0]}-${parts[1]}` : null;
}

/** A story's followable interests: its topics, then leagues, then teams. */
export function storyInterests(a: Article): Interest[] {
  return [
    ...a.topics.map((t) => `topic:${t}` as const),
    ...(a.leagues ?? []).map((l) => `league:${l}` as const),
    ...(a.teams ?? []).map((t) => `team:${t}` as const),
  ];
}

/**
 * The reader's region a story is about, or null, the closest first. A state reader also gets
 * national stories, so for "us-oh" a story about Ohio matches "us-oh" and a national one "us".
 * A city reader also gets their state's laws. A city council's decisions are tagged with the
 * state (the classifier knows no cities), so they match the city through their source.
 */
function regionMatch(a: Article, region: string | null): string | null {
  if (!region) return null;
  const regions = [...(a.regions ?? []), ...(a.source.scope ? [a.source.scope] : [])];
  const parts = region.split('-');
  for (let n = parts.length; n > 0; n--) {
    const place = parts.slice(0, n).join('-');
    if (regions.includes(place)) return place;
  }
  return null;
}

/** Countries whose names read with "the": "you’re in the United States". */
const WITH_THE = new Set(['us', 'gb']);

export function placeName(code: string): string {
  return WITH_THE.has(code) ? `the ${regionLabel(code)}` : regionLabel(code);
}

/**
 * Whether a story is only about the United States: every region it has, and its source's scope,
 * is "us" or a U.S. state or city. A story with no regions is about everywhere, so it isn't.
 */
function usOnly(a: Article): boolean {
  const places = [...(a.regions ?? []), ...(a.source.scope ? [a.source.scope] : [])];
  return places.length > 0 && places.every((p) => p === 'us' || p.startsWith('us-'));
}

export type Ranked = { article: Article; reason: string | null };

/** How often a story from outside the reader's interests keeps a place among matched ones. */
export const VARIETY_EVERY = 4;
export const VARIETY_REASON = 'Outside your interests';
export const LONG_READ_REASON = 'Because you prefer long reads';
export const US_ONLY_REASON = 'About the United States';

/** The preferred format first, keeping the order otherwise. Stories not tagged yet count as neither. */
function preferred(group: Ranked[], prefer: Format | null): Ranked[] {
  if (!prefer) return group;
  const matches = (r: Ranked) => r.article.format === prefer;
  return [...group.filter(matches), ...group.filter((r) => !matches(r))];
}

/**
 * Reorder a section's stories, keeping the server's order (newest first) within each group:
 * 1. the most significant Decisions (substance 5), for everyone;
 * 2. stories matching something the reader follows, or their region;
 * 3. everything else;
 * 4. stories only about things the reader sees less of, and, for a reader in another country,
 *    stories only about the United States that match nothing they follow (#218).
 * Within groups 2 to 4, the reader's preferred format (quick updates or long reads) comes first.
 * Variety: while matched stories remain, every 4th place after group 1 goes to the newest story
 * from group 3, so following things can't push everything else out of sight. See-less stories
 * are never pulled up. Nothing is removed. `reason` says why a story is where it is.
 */
/** Why a story matches the reader: something they follow, else their region; null if neither. */
function matchReason(article: Article, tags: Interest[], i: Interests): string | null {
  const followed = tags.find((t) => i.follow.includes(t));
  if (followed) return `Because you follow ${interestLabel(followed)}`;
  const place = regionMatch(article, i.region);
  return place ? `Because you’re in ${placeName(place)}` : null;
}

/** Which group a story goes in (see `rank`), and why. */
function placement(article: Article, i: Interests): { group: number; reason: string | null } {
  const tags = storyInterests(article);
  const reason = matchReason(article, tags, i);
  // A reader outside the U.S. gets U.S.-only stories last, even the most significant ones.
  const abroad = i.region !== null && i.region.split('-')[0] !== 'us';
  if (!reason && abroad && usOnly(article)) return { group: 3, reason: US_ONLY_REASON };
  if (article.category === 'decisions' && article.substance >= 5) return { group: 0, reason };
  if (reason) return { group: 1, reason };
  const group = tags.length > 0 && tags.every((t) => i.less.includes(t)) ? 3 : 2;
  // Most stories are quick, so only long reads say why they moved up.
  const longRead = i.prefer === 'long' && article.format === 'long';
  return { group, reason: longRead ? LONG_READ_REASON : null };
}

export function rank(items: Article[], i: Interests): Ranked[] {
  const groups: Ranked[][] = [[], [], [], []];
  for (const article of items) {
    const { group, reason } = placement(article, i);
    groups[group].push({ article, reason });
  }
  const top = groups[0];
  const [matched, rest, less] = groups.slice(1).map((g) => preferred(g, i.prefer));
  const middle: Ranked[] = [];
  let m = 0;
  let r = 0;
  while (m < matched.length) {
    if ((middle.length + 1) % VARIETY_EVERY === 0 && r < rest.length) {
      middle.push({ article: rest[r++].article, reason: VARIETY_REASON });
    } else {
      middle.push(matched[m++]);
    }
  }
  return [...top, ...middle, ...rest.slice(r), ...less];
}

/**
 * Client for the NoNews backend API (backend/src/nonews/api.py).
 *
 * Set EXPO_PUBLIC_API_URL in app/.env to your computer's LAN address when testing
 * on a phone, e.g. EXPO_PUBLIC_API_URL=http://192.168.1.20:8000
 * EAS builds take it from eas.json: the live server, https://api.nonews.dev.
 */

export const API_URL = (process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000').replace(
  /\/$/,
  ''
);

export type Category = 'decisions' | 'good_news' | 'deep_dives' | 'sports';

export type SourceKind =
  | 'primary'
  | 'public_broadcaster'
  | 'science'
  | 'solutions_journalism'
  | 'nonprofit_media'
  | 'sports_media'
  | 'results';

export type Source = {
  id: string;
  name: string;
  kind: SourceKind | 'unknown';
  homepage?: string;
  /** Local sources only: the region whose readers see them ("us-oh", "us-wa-seattle"). */
  scope?: string | null;
  /** Results sources only: the league of their final scores. */
  league?: string | null;
  /**
   * Results sources only: true for playoff, knockout and NCAA tournament scores, which
   * everyone sees (#404, #464).
   * Missing from an API before then.
   */
  postseason?: boolean;
  /**
   * The outlet it belongs to: "BBC" for BBC Sport, its own name when it's the outlet's only
   * source. Missing from an API before #382, and from stories kept on the device before then.
   */
  outlet?: string;
  /**
   * The open licence its text is reused under, when that licence asks to be named. Null for the
   * rest; missing from an API before #404, and from stories kept on the device before then.
   */
  licence?: { name: string; url: string } | null;
  /**
   * From /v1/sources only: false for a city council that gets no decisions for now (#283, #81),
   * which the city picker doesn't offer. Missing from an API before then, which counts as offered.
   */
  offered?: boolean;
};

/**
 * Another article on the same story, as merged by the backend (merge.py): another outlet's, or
 * one more from the lead's own. otherVersions tells them apart.
 */
export type OtherVersion = {
  id: string;
  source_id: string;
  source: Source;
  url: string;
  published_at: string;
  day?: string | null;
  headline: string;
};

export type DocumentKind =
  | 'federal_rule'
  | 'federal_notice'
  | 'executive_order'
  | 'us_bill'
  | 'federal_court_ruling'
  | 'state_court_ruling'
  | 'state_law'
  | 'national_act';

/**
 * The official document a Decisions story comes from (backend documents.py). A newer backend can
 * send a kind this build doesn't know: documentLabel reads it as a plain document.
 */
export type PrimaryDocument = {
  kind: DocumentKind;
  title: string;
  url: string;
  /** Where it was found, e.g. "the Federal Register". */
  database: string;
};

export const DOCUMENT_LABEL: Record<DocumentKind, string> = {
  federal_rule: 'Read the rule',
  federal_notice: 'Read the notice',
  executive_order: 'Read the executive order',
  us_bill: 'Read the bill',
  federal_court_ruling: 'Read the ruling',
  state_court_ruling: 'Read the ruling',
  state_law: 'Read the law',
  national_act: 'Read the Act',
};

/** The link's label, for a kind this build knows, or a plain one for a kind added later. */
export function documentLabel(kind: string): string {
  return Object.hasOwn(DOCUMENT_LABEL, kind)
    ? DOCUMENT_LABEL[kind as DocumentKind]
    : 'Read the document';
}

/**
 * A change to a story NoNews published. `before` is the wording readers saw until then. A
 * restoration brings a retracted story back: a city decision the mayor vetoed, once the council
 * overrides the veto (#285).
 */
export type Correction = {
  at: string;
  kind: 'source_correction' | 'editor_correction' | 'retraction' | 'restoration';
  note: string;
  before: { headline: string; summary: string; why_it_matters: string };
};

export type CorrectionListing = Correction & {
  article_id: string;
  source_id: string;
  source: Source;
  headline: string;
};

/**
 * Left against right for one side tag (backend balance.public). reported_only: fewer stories
 * with a side than rules.min_sided. review: one side's share is past rules.max_share.
 */
export type BalanceSplit = {
  counts: Record<string, number>;
  sided: number;
  left_share: number | null;
  state: 'reported_only' | 'review' | 'within';
};

/** The 30-day balance counts and each topic's reject rate (Philosophy 2.1 and 2.3). */
export type BalanceReport = {
  since: string;
  window_days: number;
  rules: { min_sided: number; max_share: number };
  stories: number;
  untagged: number;
  national: { decided_by: BalanceSplit; advances: BalanceSplit };
  local: { level: string; decided_by: BalanceSplit; advances: BalanceSplit }[];
  /**
   * Stories from sources only one country's readers get, by that country: each country's
   * split is reviewed past the rule on its own (#218). Missing from a server older than the app.
   */
  other_countries?: { country: string; decided_by: BalanceSplit; advances: BalanceSplit }[];
  spread: {
    bodies: Record<string, number>;
    levels: Record<string, number>;
    countries: Record<string, number>;
  };
  topics: {
    overall_reject_rate: number | null;
    judged: number;
    items: { topic: string; judged: number; published: number }[];
  };
};

/**
 * published: in the feed. retracted: withdrawn by the editor. updating: the source revised it
 * and it's being reclassified. removed: after a revision it no longer meets the policy. A paused
 * source's story is a PausedStory, not an Article.
 */
export type StoryState = 'published' | 'retracted' | 'updating' | 'removed';

/**
 * A story from a source paused while NoNews asks for its permission (#389, #404): hidden, not
 * retracted. The server sends where it was published, when and in which section, and none of
 * NoNews's rewrite, so its page can say why it's hidden (#422). A server before then answers 404.
 */
type PausedFields = 'id' | 'source_id' | 'source' | 'url' | 'published_at' | 'day' | 'category';
export type PausedStory = Pick<Article, PausedFields> & {
  state: 'paused';
  /** Whether the editor had retracted it before its source was paused. */
  retracted: boolean;
};

export function isPaused(story: Article | PausedStory): story is PausedStory {
  return story.state === 'paused';
}

export type Format = 'quick' | 'long';

export type Article = {
  id: string;
  source_id: string;
  source: Source;
  url: string;
  published_at: string;
  /**
   * The day to show it on ("2026-12-21"), when its source gives a date and no time, and for a
   * score the day its league lists the game on. Null when published_at is a real time. Missing
   * from an API before #380, and from stories kept on the device before then.
   */
  day?: string | null;
  /**
   * Where it sits in the feed: published_at, or for a local decision NoNews got more than a day
   * late, when NoNews got it (#168). Missing from stories kept on the device before then.
   */
  listed_at?: string;
  /**
   * The section it was published in: a Category, except on a story page the API has no section
   * for ("none": a story removed before the API kept its section) or that this build doesn't
   * know yet. Look it up with categoryInfo.
   */
  category: string;
  headline: string;
  summary: string;
  why_it_matters: string;
  /** What its source's licence asks to show with the text. Null, or missing, like the licence. */
  credit?: string | null;
  substance: number;
  sensationalism: number;
  topics: string[];
  /** Sports stories: leagues (or sports) and teams. Absent from stories classified before them. */
  leagues?: string[];
  teams?: string[];
  /** Where a decision applies: "us", "us-oh", "gb", "eu". */
  regions?: string[];
  /** Quick update or long read, judged by the tagger after the story is chosen; null until then. */
  format?: Format | null;
  also: OtherVersion[];
  document: PrimaryDocument | null;
  /** The policy version (hash of both policy files) and the model that chose this story. */
  policy_version: string | null;
  classified_by: string | null;
  /** Feed items only: whether the story has a public correction. */
  corrected?: boolean;
  /**
   * City decisions the mayor can still veto: the last day (a date, "2026-12-16") the story says
   * it's waiting for the mayor (#273, backend cities.mayor_until). Null for everything else, and
   * missing from stories kept on the device before then. Read it with waitingForMayor.
   */
  mayor_until?: string | null;
  /** Story pages only. */
  state?: StoryState;
  corrections?: Correction[];
};

const REPO = 'https://github.com/JustinGOrefice/NoNews';
export const POLICY_LINKS = {
  editorial: `${REPO}/blob/main/backend/src/nonews/editorial_policy.md`,
  review: `${REPO}/blob/main/backend/src/nonews/review_policy.md`,
  history: `${REPO}/commits/main/backend/src/nonews/editorial_policy.md`,
  /** The privacy policy (wiki/Privacy.md), also the stores' privacy policy URL (#254). */
  privacy: `${REPO}/wiki/Privacy`,
} as const;
/** A commit id: 7 to 40 hexadecimal digits, as git abbreviates or writes it in full. */
const COMMIT = /^[0-9a-f]{7,40}$/;

/**
 * Where to read the code of a build: the commit it was built from, or the repository's main page
 * when that isn't known or isn't a commit id.
 */
export function sourceUrl(commit: string | undefined): `https://${string}` {
  const id = commit?.trim().toLowerCase();
  return id && COMMIT.test(id) ? `${REPO}/tree/${id}` : REPO;
}

/**
 * NoNews's source code, which the AGPL asks a network service to offer its users (#429): the
 * code this build runs. The web image is given its commit (deploy/compose.yaml), and an EAS build
 * its own (scripts/eas-build-post-install.sh).
 */
export const SOURCE_URL = sourceUrl(process.env.EXPO_PUBLIC_SOURCE_COMMIT);

/**
 * The web version's licences file, written into its build by scripts/write-licences.js. The iOS
 * and Android apps have none: they show the same list on a screen of their own (#429).
 */
export const LICENCES_FILE_URL =
  process.env.EXPO_OS === 'web' && globalThis.location
    ? (`${globalThis.location.origin}/licences.txt` as `${string}:${string}`)
    : null;

/**
 * The feed's quality bar, by section (backend store.BAR; a backend test keeps the two the same).
 * Sensationalism scores the source's wording, and 5 is no limit: a decision is shown however it
 * was reported.
 */
export const FEED_BAR: Record<string, { minSubstance: number; maxSensationalism: number }> = {
  decisions: { minSubstance: 3, maxSensationalism: 5 },
  good_news: { minSubstance: 3, maxSensationalism: 2 },
  deep_dives: { minSubstance: 3, maxSensationalism: 2 },
  sports: { minSubstance: 2, maxSensationalism: 2 },
};

/** What a story's scores had to be, for "Why is this here?". */
export function barNotes(category: string): { substance: string; sensationalism: string } {
  const bar = FEED_BAR[category];
  if (!bar) return { substance: '', sensationalism: '' };
  return {
    substance: ` This section shows stories scoring ${bar.minSubstance} or more.`,
    sensationalism:
      bar.maxSensationalism >= 5
        ? ' This scores the source’s wording, not ours, and this section has no limit.'
        : ` This section shows stories scoring ${bar.maxSensationalism} or less.`,
  };
}

/** Contact for the NoNews editor (Philosophy 2.6). Hidden until set. */
export const EDITOR_EMAIL = process.env.EXPO_PUBLIC_EDITOR_EMAIL || null;

export type FeedPage = {
  items: Article[];
  next_cursor: string | null;
  /**
   * When the newest story in any section was listed, null with none (backend api.py, like
   * /health's last_story). Missing from an API before #270.
   */
  newest_story_at?: string | null;
  /** The day to call it, like a story's `day`. Missing from an API before #380. */
  newest_story_day?: string | null;
};

export type SectionInfo = { title: string; blurb: string };

export const CATEGORY_INFO: Record<Category, SectionInfo> = {
  decisions: {
    title: 'Decisions',
    blurb: 'Laws, rulings, and policies that were actually decided, explained without spin.',
  },
  good_news: {
    title: 'Good News',
    blurb: 'People and communities doing constructive things with real results.',
  },
  deep_dives: {
    title: 'Deep Dives',
    blurb: 'Science, technology, and ideas worth understanding.',
  },
  sports: {
    title: 'Sports',
    blurb:
      'Final scores, from the playoffs, the Champions League’s knockout rounds, the last rounds of the men’s NCAA basketball tournament and the teams you follow. No rumors or hot takes.',
  },
};

/**
 * The note on a city decision published at the council's vote, where the mayor can still veto
 * it (#273). The words are the same for every city and story: no model writes them.
 */
export const MAYOR_NOTE = {
  title: 'Waiting for the mayor',
  text:
    'The council passed this, and the mayor can still veto it. ' +
    'If the mayor does, NoNews will retract this story and say why.',
} as const;

/**
 * Whether a city decision still says it's waiting for the mayor: it's in the feed, and the last
 * day of the mayor's time to veto it hasn't passed. Days are compared in UTC, the zone of the
 * vote's own date.
 */
export function waitingForMayor(
  article: Pick<Article, 'mayor_until' | 'state'>,
  now: Date = new Date()
): boolean {
  if (!article.mayor_until || (article.state ?? 'published') !== 'published') return false;
  return now.toISOString().slice(0, 10) <= article.mayor_until;
}

/** A story's section, or undefined when this build has none for its category. */
export function categoryInfo(category: string): SectionInfo | undefined {
  return Object.hasOwn(CATEGORY_INFO, category) ? CATEGORY_INFO[category as Category] : undefined;
}

export const SOURCE_KIND_LABEL: Record<Source['kind'], string> = {
  primary: 'Primary source',
  public_broadcaster: 'Public broadcaster',
  science: 'Science & research',
  solutions_journalism: 'Solutions journalism',
  nonprofit_media: 'Nonprofit media',
  sports_media: 'Sports media',
  results: 'Final score',
  unknown: 'Source',
};

/**
 * `fresh` skips any copy the device's HTTP cache kept: the API lets it reuse a feed or story for
 * a minute (backend api.py FRESH_FOR_S).
 */
export type RequestOptions = { signal?: AbortSignal; fresh?: boolean };

/**
 * The address with a `_` parameter set to the time, which no cache has an answer for. fetch's
 * `cache` option can't do this on a phone: Expo's fetch ignores it. The API ignores `_`.
 */
function uncached(url: string): string {
  return `${url}${url.includes('?') ? '&' : '?'}_=${Date.now()}`;
}

/**
 * The server answered that there is no such thing: for a story, that it isn't public any more
 * (retracted before readers saw it, or never published). Not a failure to reach the server.
 */
export class NotFoundError extends Error {}

async function getJson<T>(
  path: string,
  { signal, fresh = false }: RequestOptions = {}
): Promise<T> {
  const url = `${API_URL}${path}`;
  const res = await fetch(fresh ? uncached(url) : url, { signal });
  if (res.status === 404) throw new NotFoundError('Request failed (404)');
  if (!res.ok) {
    throw new Error(`Request failed (${res.status})`);
  }
  return (await res.json()) as T;
}

/** Where a story sits in the feed, which is in order of this time (#168). */
export function listedAt(story: Pick<Article, 'published_at' | 'listed_at'>): string {
  return story.listed_at ?? story.published_at;
}

/**
 * The feed cursor for the stories after `story`: its listed time and its id (backend
 * store.cursor_after). Stories often share a time (a day's laws are all stamped midnight), so
 * the time alone would skip the rest of them.
 */
export function cursorAfter(story: Pick<Article, 'published_at' | 'listed_at' | 'id'>): string {
  return `${listedAt(story)}|${story.id}`;
}

/**
 * A section's stories, newest first: those since `since`, or a page of those before `before`
 * (a cursor from `cursorAfter`, or a time). With `region`, local stories from there are included.
 */
export function fetchFeed(
  category: Category,
  window: { since?: string; before?: string; limit: number; region?: string | null },
  options?: RequestOptions
): Promise<FeedPage> {
  const params = new URLSearchParams({ limit: String(window.limit) });
  if (window.since) params.set('since', window.since);
  if (window.before) params.set('before', window.before);
  // Adds local decisions (a state's laws) for readers there.
  if (window.region) params.set('region', window.region);
  return getJson<FeedPage>(`/v1/feed/${category}?${params}`, options);
}

/** Leagues with final scores (backend results.py and football_data.py). */
export const RESULTS_LEAGUES = ['nba', 'nfl', 'mlb', 'wnba', 'premier-league'] as const;

/**
 * The league of the Champions League's knockout scores. They're for every reader, like playoff
 * scores, so nobody asks for them by league, and stories about it are tagged as club soccer.
 */
export const CHAMPIONS_LEAGUE = 'champions-league';
/** The league of the College Football Playoff's scores (#461), for every reader too. */
export const COLLEGE_FOOTBALL = 'college-football';
/** The league of the men's NCAA basketball tournament's scores (#464), for every reader too. */
export const COLLEGE_BASKETBALL = 'college-basketball';

/** The most final scores the server sends in one answer (backend api.py MAX_RESULTS). */
export const RESULTS_PAGE = 200;
/** Far more pages than any few days' games need, so a broken answer can't keep the app asking. */
const RESULTS_MAX_PAGES = 5;

type ResultsPage = {
  items: Article[];
  /** For the games after a full page. An API from before it pages sends none. */
  next_cursor?: string | null;
};

/**
 * Regular-season final scores since `since`, in every results league, newest first. Playoff
 * scores are in the main Sports feed, for every reader (#404). The app keeps only the games of
 * teams the reader follows, so the server never learns which teams those are. A busy few days can
 * hold more games than one answer, so a full page is followed by the next, from its cursor:
 * otherwise a followed team's oldest games would drop out with no sign.
 */
export async function fetchResults(
  since: string,
  options?: RequestOptions
): Promise<{ items: Article[] }> {
  const items: Article[] = [];
  let before: string | null = null;
  for (let page = 0; page < RESULTS_MAX_PAGES; page++) {
    const params = new URLSearchParams({ since, limit: String(RESULTS_PAGE) });
    for (const league of RESULTS_LEAGUES) params.append('leagues', league);
    if (before) params.set('before', before);
    const answer = await getJson<ResultsPage>(`/v1/feed/sports/results?${params}`, options);
    items.push(...answer.items);
    before = answer.next_cursor ?? null;
    if (!before) break;
  }
  return { items };
}

/** The outlet a source belongs to, or its own name from an API or a kept story before #382. */
export function outletName(source: Source): string {
  return source.outlet ?? source.name;
}

/**
 * A story's other versions: those `elsewhere`, from other `outlets` (each counted once), and more
 * articles from the `same` outlet, which don't mean anyone else reported the story (#382).
 */
export function otherVersions({ source, also }: Pick<Article, 'source' | 'also'>): {
  elsewhere: OtherVersion[];
  outlets: number;
  same: OtherVersion[];
} {
  const own = outletName(source);
  const elsewhere = also.filter((v) => outletName(v.source) !== own);
  return {
    elsewhere,
    outlets: new Set(elsewhere.map((v) => outletName(v.source))).size,
    same: also.filter((v) => outletName(v.source) === own),
  };
}

/** A final score from the scores service: no AI chose it or wrote it. */
export function isResult(article: Pick<Article, 'source'>): boolean {
  return article.source.kind === 'results';
}

/**
 * Who a final score is from, credited as the service asks: football-data.org's terms (7.1)
 * require these words wherever its data is shown, and College Football Data's and College
 * Basketball Data's suggest their own.
 */
export function scoreCredit(article: Pick<Article, 'source'>): string {
  switch (article.source.league) {
    case 'premier-league':
    case CHAMPIONS_LEAGUE:
      return 'Football data provided by the Football-Data.org API';
    case COLLEGE_FOOTBALL:
      return 'Data provided by CollegeFootballData.com';
    case COLLEGE_BASKETBALL:
      return 'Data provided by CollegeBasketballData.com';
    default:
      return 'BALLDONTLIE game data';
  }
}

export function fetchArticle(id: string, signal?: AbortSignal): Promise<Article | PausedStory> {
  return getJson<Article | PausedStory>(`/v1/articles/${encodeURIComponent(id)}`, { signal });
}

export type ReportReason =
  'factual_error' | 'slanted' | 'does_not_belong' | 'broken_link' | 'other';

export const REPORT_REASONS: Record<ReportReason, string> = {
  factual_error: 'A fact is wrong',
  slanted: 'It takes a side',
  does_not_belong: 'It shouldn’t be in NoNews',
  broken_link: 'A link is broken',
  other: 'Something else',
};

/** Send a reader's problem report. No account or personal data is sent. */
export async function reportProblem(id: string, reason: ReportReason, note: string): Promise<void> {
  const res = await fetch(`${API_URL}/v1/articles/${encodeURIComponent(id)}/reports`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reason, note }),
  });
  if (res.status === 429) throw new Error('Too many reports from this network. Try again later.');
  if (!res.ok) throw new Error(`Couldn’t send the report (${res.status}).`);
}

export type NotForMeReason = 'see_less' | 'too_minor' | 'not_interesting';

/** Story feedback. `tag` ("topic:health") goes with see_less: the interest to see less of. */
export type StoryFeedback =
  | { kind: 'useful' }
  | { kind: 'not_for_me'; reason: Exclude<NotForMeReason, 'see_less'> }
  | { kind: 'not_for_me'; reason: 'see_less'; tag: string };

export type SectionAmount = 'too_few' | 'about_right' | 'too_many';

export const SECTION_AMOUNTS: Record<SectionAmount, string> = {
  too_few: 'Too few',
  about_right: 'About right',
  too_many: 'Too many',
};

async function postFeedback(path: string, body: object): Promise<void> {
  const res = await fetch(`${API_URL}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (res.status === 429) throw new Error('Too much feedback from this network. Try again later.');
  if (!res.ok) throw new Error(`Couldn’t send that (${res.status}).`);
}

/**
 * "This was useful" or "not for me". Counted anonymously for the editor: it never changes how
 * stories are ranked, and no account or personal data is sent.
 */
export function sendStoryFeedback(id: string, feedback: StoryFeedback): Promise<void> {
  return postFeedback(`/v1/articles/${encodeURIComponent(id)}/feedback`, feedback);
}

/** Whether a section had the right amount of stories. Counted anonymously, like story feedback. */
export function sendSectionFeedback(category: Category, amount: SectionAmount): Promise<void> {
  return postFeedback(`/v1/feed/${category}/feedback`, { amount });
}

/**
 * The weekly check-in that counts returning readers (lib/checkin.ts). Only `returning` is sent:
 * no account, device id or anything about what the reader read.
 */
export async function sendCheckin(returning: boolean): Promise<void> {
  const res = await fetch(`${API_URL}/v1/checkins`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ returning }),
  });
  if (!res.ok) throw new Error(`Check-in failed (${res.status})`);
}

export function fetchCorrections(signal?: AbortSignal): Promise<CorrectionListing[]> {
  return getJson<CorrectionListing[]>('/v1/corrections', { signal });
}

export function fetchSources(signal?: AbortSignal): Promise<Source[]> {
  return getJson<Source[]>('/v1/sources', { signal });
}

/** The ids of the sources paused for now (#422). A server before then answers 404. */
export function fetchPausedSources(signal?: AbortSignal): Promise<string[]> {
  return getJson<string[]>('/v1/sources/paused', { signal });
}

/** The balance counts, or null while the editor hasn't published them yet (the server's 404). */
export async function fetchBalance(signal?: AbortSignal): Promise<BalanceReport | null> {
  try {
    return await getJson<BalanceReport>('/v1/balance', { signal });
  } catch (e) {
    if (e instanceof NotFoundError) return null;
    throw e;
  }
}

/**
 * The day a story is from: the one the server names (story_day.py), else its time's date in the
 * reader's time zone. Only the server knows how each source writes a date with no time, or that a
 * game at midnight UTC was played the evening before in New York (#380).
 */
export function storyDate(story: Pick<Article, 'published_at' | 'day'>, zone?: string): string {
  return formatDate(story.day ?? story.published_at, zone);
}

/** A date with no time, as the server sends a story's day: "2026-12-21". */
export const PLAIN_DATE = /^\d{4}-\d{2}-\d{2}$/;

/**
 * A time's date in the reader's time zone, or a plain date ("2026-12-21") as it is. A time of
 * exactly midnight UTC is a real time like any other: the server names the day of a story whose
 * source sends a date only (story_day.py, #428). Stories kept on the device before #380 have no
 * day, so a law among them can show the day before in the Americas.
 * `zone` is the reader's time zone: the device's unless given.
 */
export function formatDate(iso: string, zone?: string): string {
  return new Date(iso).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    timeZone: PLAIN_DATE.test(iso) ? 'UTC' : zone,
  });
}

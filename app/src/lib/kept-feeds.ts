/**
 * Each section's last feed, kept on this device so a section shows stories at once and refreshes
 * them in the background, and still shows them offline (#108). Like saved stories and interests,
 * this stays on the device: nothing is sent anywhere.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';

import type { Article, Category } from '@/lib/api';

/**
 * A kept feed older than this isn't shown, so the app never opens on old stories as if they were
 * new. A day covers a reader who opens NoNews once a day, as the daily digest suggests.
 */
export const KEPT_FOR_MS = 24 * 3600 * 1000;

export type KeptFeed = {
  /** The reader's region when it was loaded: another region's local stories are never shown. */
  region: string | null;
  /** When the server sent it, in ms. */
  at: number;
  /** Where its recent window starts. */
  since: string;
  recent: Article[];
  /** Sports only: final scores, before keeping followed teams' games. */
  results: Article[];
  /** The server's newest story in any section then (FeedPage). Missing from feeds kept before. */
  newest?: string | null;
  /** The day to call it. Missing from feeds kept before #380. */
  newestDay?: string | null;
};

export const keptFeedKey = (category: Category) => `nonews.feed.v1.${category}`;

const memory = new Map<Category, KeptFeed>();
/** Stories from feeds shown since the app started, by id, for the story page. */
const seen = new Map<string, Article>();

/**
 * The section's kept feed, if it was loaded for this region within KEPT_FOR_MS of `now`. Read
 * from the device once, then from memory.
 */
export async function readKeptFeed(
  category: Category,
  region: string | null,
  now: number
): Promise<KeptFeed | null> {
  if (!memory.has(category)) {
    let stored: KeptFeed | null = null;
    try {
      const raw = await AsyncStorage.getItem(keptFeedKey(category));
      stored = raw ? (JSON.parse(raw) as KeptFeed) : null;
    } catch {
      stored = null;
    }
    // A feed kept while this was reading is newer: keep that one.
    if (stored && !memory.has(category)) memory.set(category, stored);
  }
  const kept = memory.get(category);
  if (!kept || kept.region !== region || now - kept.at > KEPT_FOR_MS) return null;
  remember(kept.recent);
  remember(kept.results);
  return kept;
}

/** Keep a section's feed, replacing the one before: a story that has left the feed leaves. */
export function keepFeed(category: Category, feed: KeptFeed): void {
  memory.set(category, feed);
  remember(feed.recent);
  remember(feed.results);
  // The feed is shown either way: keeping it is only for next time.
  AsyncStorage.setItem(keptFeedKey(category), JSON.stringify(feed)).catch(() => {});
}

/** Remember stories a feed showed, so the story page can draw them at once. */
export function remember(items: Article[]): void {
  for (const a of items) seen.set(a.id, a);
}

/** The feed's copy of a story, if a feed shown since the app started had it. */
export function feedCopy(id: string): Article | undefined {
  return seen.get(id);
}

/** How long ago `at` was, for "These stories are from …". Kept feeds are at most a day old. */
export function formatAge(at: number, now: number): string {
  const minutes = Math.floor((now - at) / 60_000);
  if (minutes < 1) return 'less than a minute ago';
  if (minutes < 60) return minutes === 1 ? '1 minute ago' : `${minutes} minutes ago`;
  const hours = Math.floor(minutes / 60);
  return hours === 1 ? '1 hour ago' : `${hours} hours ago`;
}

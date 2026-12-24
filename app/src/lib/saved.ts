/**
 * Saved stories, kept on this device only. Each saved story keeps a copy of what was shown, so
 * it stays readable even after the backend no longer serves it. Nothing is sent anywhere.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useSyncExternalStore } from 'react';

import type { Article } from '@/lib/api';
import { readOnce, readStored } from '@/lib/stored';

const KEY = 'nonews.saved.v1';

export type SavedStory = Pick<
  Article,
  | 'id'
  | 'source'
  | 'url'
  | 'published_at'
  | 'day'
  | 'category'
  | 'headline'
  | 'summary'
  | 'why_it_matters'
  | 'credit'
> & { saved_at: string };

let saved: SavedStory[] = [];
let stored: SavedStory[] = []; // what the device has: read from it, or the newest write that worked
let writes = 0;
let storedWrite = 0;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

/** Read once. If the device can't be read, Saved shows nothing, and a change reads again. */
const load = readOnce(async () => {
  saved = await readStored(KEY, (raw) => (raw ? (JSON.parse(raw) as SavedStory[]) : []));
  stored = saved;
  emit();
});

async function persist(next: SavedStory[]) {
  const write = ++writes;
  saved = next;
  emit();
  try {
    await AsyncStorage.setItem(KEY, JSON.stringify(next));
  } catch (e) {
    // Not saved: show what the device has, so a story never looks saved (or removed) when it
    // isn't, and tapping again retries. A later change saves everything, this one included.
    if (write === writes) {
      saved = stored;
      emit();
    }
    throw e;
  }
  if (write > storedWrite) {
    stored = next;
    storedWrite = write;
  }
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  load().catch(() => {});
  return () => listeners.delete(listener);
}

/** Saved stories, newest first. Re-renders when any screen saves or removes one. */
export function useSaved(): SavedStory[] {
  return useSyncExternalStore(
    subscribe,
    () => saved,
    () => saved
  );
}

export function isSaved(list: SavedStory[], id: string): boolean {
  return list.some((s) => s.id === id);
}

/** Take a story out of Saved, by id: works for a copy the server no longer has (#187). */
export async function removeSaved(id: string): Promise<void> {
  await load(); // never written over a list that couldn't be read (#188)
  return persist(saved.filter((s) => s.id !== id));
}

export async function toggleSaved(article: Article): Promise<void> {
  await load();
  if (isSaved(saved, article.id)) {
    return persist(saved.filter((s) => s.id !== article.id));
  }
  const { id, source, url, published_at, day, category, headline, summary } = article;
  const { why_it_matters, credit } = article;
  const copy: SavedStory = {
    id,
    source,
    url,
    published_at,
    day,
    category,
    headline,
    summary,
    why_it_matters,
    credit,
    saved_at: new Date().toISOString(),
  };
  return persist([copy, ...saved]);
}

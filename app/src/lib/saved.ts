/**
 * Saved stories, kept on this device only. Each saved story keeps a copy of what was shown, so
 * it stays readable even after the backend no longer serves it. Nothing is sent anywhere.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useSyncExternalStore } from 'react';

import type { Article } from '@/lib/api';

const KEY = 'nonews.saved.v1';

export type SavedStory = Pick<
  Article,
  'id' | 'source' | 'url' | 'published_at' | 'category' | 'headline' | 'summary' | 'why_it_matters'
> & { saved_at: string };

let saved: SavedStory[] = [];
let loaded = false;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

async function load() {
  if (loaded) return;
  loaded = true;
  try {
    const raw = await AsyncStorage.getItem(KEY);
    saved = raw ? (JSON.parse(raw) as SavedStory[]) : [];
  } catch {
    saved = [];
  }
  emit();
}

async function persist(next: SavedStory[]) {
  saved = next;
  emit();
  await AsyncStorage.setItem(KEY, JSON.stringify(next));
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  void load();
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
export function removeSaved(id: string): Promise<void> {
  return persist(saved.filter((s) => s.id !== id));
}

export function toggleSaved(article: Article): Promise<void> {
  if (isSaved(saved, article.id)) {
    return persist(saved.filter((s) => s.id !== article.id));
  }
  const { id, source, url, published_at, category, headline, summary, why_it_matters } = article;
  const copy: SavedStory = {
    id,
    source,
    url,
    published_at,
    category,
    headline,
    summary,
    why_it_matters,
    saved_at: new Date().toISOString(),
  };
  return persist([copy, ...saved]);
}

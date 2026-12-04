/**
 * What this reader has already told NoNews, kept on this device only so they aren't asked twice.
 * The answers themselves go to the backend anonymously, and none of them changes the ranking
 * (wiki: Personalization). "See less" from "not for me" is applied through interests.ts.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useSyncExternalStore } from 'react';

import type { Category } from '@/lib/api';

/** Ask about a section's amount at most once a week. */
export const SECTION_ASK_DAYS = 7;
/** Forget story answers after this long: the feeds only reach back a few days. */
const KEEP_DAYS = 60;
const DAY = 24 * 60 * 60 * 1000;

export type StoryAnswer = 'useful' | 'not_for_me';

type FeedbackState = {
  /** Story id: the answer and when it was given. */
  stories: Record<string, { answer: StoryAnswer; at: string }>;
  /** Section: when the reader last answered "was this the right amount?". */
  sections: Partial<Record<Category, string>>;
};

const KEY = 'nonews.feedback.v1';
const EMPTY: FeedbackState = { stories: {}, sections: {} };

let current: FeedbackState = EMPTY;
let loaded = false;
/** Set once the stored answers are read, so nothing is asked that was already answered. */
let ready = false;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

async function load() {
  if (loaded) return;
  loaded = true;
  try {
    const raw = await AsyncStorage.getItem(KEY);
    current = { ...EMPTY, ...(raw ? (JSON.parse(raw) as Partial<FeedbackState>) : {}) };
  } catch {
    current = { ...EMPTY };
  }
  // Always a new object, so screens re-render and see `ready`.
  ready = true;
  emit();
}

function update(next: FeedbackState): Promise<void> {
  current = next;
  emit();
  return AsyncStorage.setItem(KEY, JSON.stringify(current));
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  void load();
  return () => listeners.delete(listener);
}

export function useFeedback(): FeedbackState {
  return useSyncExternalStore(
    subscribe,
    () => current,
    () => current
  );
}

export function feedbackReady(): boolean {
  return ready;
}

/** Remember a story answer, dropping ones too old to matter. */
export function rememberStory(id: string, answer: StoryAnswer): Promise<void> {
  const now = Date.now();
  const kept = Object.entries(current.stories).filter(
    ([, s]) => now - Date.parse(s.at) < KEEP_DAYS * DAY
  );
  return update({
    ...current,
    stories: { ...Object.fromEntries(kept), [id]: { answer, at: new Date(now).toISOString() } },
  });
}

export function rememberSection(category: Category): Promise<void> {
  return update({
    ...current,
    sections: { ...current.sections, [category]: new Date().toISOString() },
  });
}

/** Whether to ask about this section's amount: not answered in the last week. */
export function shouldAskSection(state: FeedbackState, category: Category): boolean {
  const at = state.sections[category];
  return !at || Date.now() - Date.parse(at) >= SECTION_ASK_DAYS * DAY;
}

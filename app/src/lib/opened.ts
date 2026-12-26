/**
 * Stories the reader has opened, kept on this device only (#257), so a card can show them more
 * quietly on a second visit. They are never hidden, moved or reordered ("reorder, never hide").
 * Only story ids and when each was opened are kept, and nothing is sent anywhere.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useEffect, useSyncExternalStore } from 'react';

import { RECENT_DAYS } from '@/hooks/use-feed';
import { readOnce, readStored } from '@/lib/stored';

const KEY = 'nonews.opened.v1';
const DAY_MS = 24 * 3600 * 1000;

/**
 * How long an opened story is remembered: the longest section's window, plus a margin for one opened
 * near its end or from "Show earlier stories". Older ids are dropped, so the list stays small.
 */
export const OPENED_FOR_MS = (Math.max(...Object.values(RECENT_DAYS)) + 4) * DAY_MS;

/** Story id to when it was last opened, in ms. */
export type Opened = Record<string, number>;

let opened: Opened = {};
let stored: Opened = {}; // what the device has: read from it, or the newest write that worked
let writes = 0;
let storedWrite = 0;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

/** The ids opened within OPENED_FOR_MS of `now`. Anything that isn't a time is dropped. */
export function prune(list: Opened, now: number): Opened {
  const kept: Opened = {};
  for (const [id, at] of Object.entries(list)) {
    if (typeof at === 'number' && now - at <= OPENED_FOR_MS) kept[id] = at;
  }
  return kept;
}

function parse(raw: string | null): Opened {
  const value: unknown = raw ? JSON.parse(raw) : {};
  if (!value || typeof value !== 'object' || Array.isArray(value)) return {};
  return prune(value as Opened, Date.now());
}

/** Read once. If the device can't be read, no story shows as opened, and a change reads again. */
const load = readOnce(async () => {
  opened = await readStored(KEY, parse);
  stored = opened;
  emit();
});

function subscribe(listener: () => void) {
  listeners.add(listener);
  load().catch(() => {});
  return () => listeners.delete(listener);
}

/** Whether the reader has opened this story. Re-renders when it is opened. */
export function useOpened(id: string): boolean {
  const get = () => id in opened;
  return useSyncExternalStore(subscribe, get, get);
}

/** Remember that a story was opened, and drop ids too old to matter. */
export async function markOpened(id: string, now = Date.now()): Promise<void> {
  await load(); // never written over a list that couldn't be read (#188)
  const next = prune({ ...opened, [id]: now }, now);
  const write = ++writes;
  opened = next;
  emit();
  try {
    await AsyncStorage.setItem(KEY, JSON.stringify(next));
  } catch (e) {
    // Not saved: show what the device has, unless a later mark, which saves this one too, came
    // since. Otherwise the story would look opened until the app restarts, then not.
    if (write === writes) {
      opened = stored;
      emit();
    }
    throw e;
  }
  if (write > storedWrite) {
    stored = next;
    storedWrite = write;
  }
}

/** Mark a story opened when its page opens. */
export function useMarkOpened(id: string): void {
  useEffect(() => {
    if (id) markOpened(id).catch(() => {});
  }, [id]);
}

/**
 * The sources paused for now, while NoNews asks for their permission (#389, #404). A story saved
 * from one keeps only its headline and its link to the original (#422): the summary and why it
 * matters are NoNews's rewrite of that source's text. The saved copy itself is left as it was,
 * so it reads in full again once its source is back.
 *
 * The list is kept on this device, so a saved copy opened offline is trimmed too. It's asked for
 * again each time the app starts. A server before #422 has no list: the one kept stays.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useSyncExternalStore } from 'react';

import { fetchPausedSources, outletName, type Source } from '@/lib/api';
import { readOnce, readStored } from '@/lib/stored';

const KEY = 'nonews.paused-sources.v1';

let paused: readonly string[] = [];
let asked: Promise<void> | null = null;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

/** The ids in a list, or none: what's kept or sent might not be a list of ids. */
function ids(list: unknown): string[] {
  return Array.isArray(list) ? list.filter((id): id is string => typeof id === 'string') : [];
}

const load = readOnce(async () => {
  const kept = await readStored(KEY, (raw) => ids(raw ? JSON.parse(raw) : []));
  // A source a story's page found paused while the device was being read stays in the list.
  paused = [...kept, ...paused.filter((id) => !kept.includes(id))];
  emit();
});

function set(next: readonly string[]) {
  if (next.length === paused.length && next.every((id, i) => paused[i] === id)) return;
  paused = next;
  emit();
  AsyncStorage.setItem(KEY, JSON.stringify(next)).catch(() => {}); // asked for again next start
}

/** Ask the server once per run of the app; a failed ask is tried again next time it's needed. */
function ask() {
  asked ??= (async () => {
    const list = fetchPausedSources();
    await load().catch(() => {}); // the server's list replaces the one kept, not the other way
    const answer: unknown = await list;
    if (!Array.isArray(answer)) throw new Error('not a list of sources');
    set(ids(answer));
  })().catch(() => {
    asked = null;
  });
}

/**
 * A story's page found its source paused (the server said so): its saved copy is trimmed at once,
 * even before the list arrives.
 */
export function notePaused(sourceId: string) {
  if (!paused.includes(sourceId)) set([...paused, sourceId]);
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  load().catch(() => {});
  ask();
  return () => listeners.delete(listener);
}

/** The paused sources' ids. Re-renders when the list changes. */
export function usePausedSources(): readonly string[] {
  return useSyncExternalStore(
    subscribe,
    () => paused,
    () => paused
  );
}

/**
 * The story page's banner for a paused source's story (#422). `retracted` is what the server
 * said; a saved copy opened offline doesn't know, so the banner says nothing either way.
 */
export function pausedBanner(source: Source, retracted?: boolean): string {
  const outlet = outletName(source);
  const why = `Paused. NoNews has stopped showing ${outlet}’s stories while it asks for ${outlet}’s permission to rewrite them.`;
  if (retracted === undefined) return `${why} The original is linked below.`;
  return retracted
    ? `${why} NoNews had also retracted this story. The original is linked below.`
    : `${why} This story isn’t retracted: the original is linked below.`;
}

/** What a saved story from a paused source shows in place of its summary (#422). */
export function pausedLine(source: Source): string {
  return `${outletName(source)} is paused while NoNews asks for its permission, so the summary isn’t shown.`;
}

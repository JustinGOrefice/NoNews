/**
 * Weekly returning readers (roadmap item 10). At most once a calendar week (UTC), the app tells
 * the backend whether it also checked in the week before. Nothing else is sent: no id, no time,
 * nothing about what was read. The last week sent is kept on this device.
 *
 * The reader can turn it on or off on the About screen (#421). Until they choose, it is off for a
 * reader whose region is in the UK or the EU, where counting returning readers may need their
 * consent first, and on for a region elsewhere. With no region it is off too: the reader may be in
 * the UK or the EU, and a new install has no region yet (#493).
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useSyncExternalStore } from 'react';

import { sendCheckin } from '@/lib/api';
import { storedRegion, useInterests } from '@/lib/interests';

const KEY = 'nonews.checkin.v1';
/** The reader's choice, "on" or "off". Not set: the default for their region. */
const CHOICE_KEY = 'nonews.checkin-choice.v1';
const DAY = 24 * 60 * 60 * 1000;

/**
 * The UK and the EU's member states, by ISO code. A region's country is the part before the first
 * "-". Of these, a reader can pick only the UK and Ireland for now (interests.ts, COUNTRIES).
 */
// prettier-ignore
export const UK_AND_EU = new Set([
  'gb', 'at', 'be', 'bg', 'hr', 'cy', 'cz', 'dk', 'ee', 'fi', 'fr', 'de', 'gr', 'hu', 'ie', 'it',
  'lv', 'lt', 'lu', 'mt', 'nl', 'pl', 'pt', 'ro', 'sk', 'si', 'es', 'se',
]);

/**
 * Whether the check-in is on for a reader who hasn't chosen: off in the UK and the EU, and until
 * they pick a region.
 */
export function onByDefault(region: string | null): boolean {
  return region !== null && !UK_AND_EU.has(region.split('-')[0]);
}

type Choice = boolean | null;
const CHOICES: Record<string, boolean> = { on: true, off: false };
let choice: Choice = null;
let loading: Promise<Choice> | null = null;
const listeners = new Set<() => void>();

/** The reader's stored choice, read once: true for on, false for off, null if not chosen. */
function loadChoice(): Promise<Choice> {
  loading ??= AsyncStorage.getItem(CHOICE_KEY).then(
    (raw) => {
      choice = CHOICES[raw ?? ''] ?? null;
      listeners.forEach((l) => l());
      return choice;
    },
    (e: unknown) => {
      loading = null; // read again next time
      throw e;
    }
  );
  return loading;
}

/** Turn the weekly check-in on or off. Off, the app sends no check-in at all. */
export async function setCheckins(on: boolean): Promise<void> {
  await AsyncStorage.setItem(CHOICE_KEY, on ? 'on' : 'off');
  choice = on;
  loading = Promise.resolve(on);
  listeners.forEach((l) => l());
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  loadChoice().catch(() => {});
  return () => listeners.delete(listener);
}

/**
 * Whether the check-in is on, whether that's the reader's choice or the default, and whether
 * they have picked a region, which sets the default.
 */
export function useCheckins(): { on: boolean; chosen: boolean; hasRegion: boolean } {
  const chosen = useSyncExternalStore(
    subscribe,
    () => choice,
    () => choice
  );
  const { region } = useInterests();
  return {
    on: chosen ?? onByDefault(region),
    chosen: chosen !== null,
    hasRegion: region !== null,
  };
}

/** The Monday (UTC) that starts the week `when` falls in, as "2026-11-30". */
export function weekStart(when: Date): string {
  const day = new Date(Date.UTC(when.getUTCFullYear(), when.getUTCMonth(), when.getUTCDate()));
  const sinceMonday = (day.getUTCDay() + 6) % 7;
  return new Date(day.getTime() - sinceMonday * DAY).toISOString().slice(0, 10);
}

let inFlight: Promise<void> | null = null;

/**
 * Check in once this week, if not done already and the check-in is on. Called at launch and
 * whenever the app comes back to the foreground. Failures are silent and retried next time.
 */
export function checkIn(now = new Date()): Promise<void> {
  inFlight ??= send(now).finally(() => {
    inFlight = null;
  });
  return inFlight;
}

async function send(now: Date): Promise<void> {
  try {
    // If the choice or the region can't be read, send nothing: off may be the answer.
    const on = (await loadChoice()) ?? onByDefault(await storedRegion());
    if (!on) return;
    const thisWeek = weekStart(now);
    const last = await AsyncStorage.getItem(KEY);
    if (last === thisWeek) return;
    const lastWeek = weekStart(new Date(now.getTime() - 7 * DAY));
    await sendCheckin(last === lastWeek);
    await AsyncStorage.setItem(KEY, thisWeek);
  } catch {
    // Offline, the server is down or the device's storage didn't answer: try again later.
  }
}

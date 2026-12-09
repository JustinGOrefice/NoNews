/**
 * The daily digest: an opt-in local reminder once a day, at a time the reader picks. It is
 * scheduled on this device; no push server, no account, nothing sent anywhere. Off by default.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import {
  AndroidImportance,
  cancelAllScheduledNotificationsAsync,
  cancelScheduledNotificationAsync,
  getAllScheduledNotificationsAsync,
  getPermissionsAsync,
  requestPermissionsAsync,
  SchedulableTriggerInputTypes,
  scheduleNotificationAsync,
  setNotificationChannelAsync,
} from 'expo-notifications';
import { useSyncExternalStore } from 'react';
import { Platform } from 'react-native';

const KEY = 'nonews.digest.v1';
const CHANNEL = 'daily-digest';

export type DigestTime = { hour: number; minute: number };

/** The times offered. A short list keeps the setting simple and needs no native time picker. */
export const DIGEST_TIMES: DigestTime[] = [
  { hour: 7, minute: 0 },
  { hour: 8, minute: 0 },
  { hour: 12, minute: 0 },
  { hour: 18, minute: 0 },
  { hour: 20, minute: 0 },
];

let time: DigestTime | null = null;
let loading: Promise<void> | null = null;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

/** Read the stored time, once; every caller waits for the same read. */
function load(): Promise<void> {
  loading ??= (async () => {
    try {
      const raw = await AsyncStorage.getItem(KEY);
      time = raw ? (JSON.parse(raw) as DigestTime) : null;
    } catch {
      time = null;
    }
    emit();
  })();
  return loading;
}

async function persist(next: DigestTime | null) {
  time = next;
  emit();
  await (next ? AsyncStorage.setItem(KEY, JSON.stringify(next)) : AsyncStorage.removeItem(KEY));
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  void load();
  return () => listeners.delete(listener);
}

/** The digest time, or null when the digest is off. */
export function useDigestTime(): DigestTime | null {
  return useSyncExternalStore(
    subscribe,
    () => time,
    () => time
  );
}

export function sameTime(a: DigestTime | null, b: DigestTime): boolean {
  return a !== null && a.hour === b.hour && a.minute === b.minute;
}

export function formatTime({ hour, minute }: DigestTime): string {
  return new Date(2000, 0, 1, hour, minute).toLocaleTimeString([], {
    hour: 'numeric',
    minute: '2-digit',
  });
}

/**
 * Changes and checks run one at a time. Two quick taps would otherwise both read the same old
 * reminder, and both new ones would stay; a check could clear a time just saved.
 */
let queue: Promise<unknown> = Promise.resolve();
function serial<T>(step: () => Promise<T>): Promise<T> {
  const run = queue.then(step, step);
  queue = run.catch(() => {});
  return run;
}

async function allowed(): Promise<boolean> {
  if (Platform.OS === 'android') {
    // Android 13+ shows the permission prompt only once a channel exists.
    await setNotificationChannelAsync(CHANNEL, {
      name: 'Daily digest',
      description: 'One reminder a day, at the time you picked.',
      importance: AndroidImportance.DEFAULT,
    });
  }
  const current = await getPermissionsAsync();
  if (current.granted) return true;
  if (!current.canAskAgain) return false;
  const asked = await requestPermissionsAsync({
    ios: { allowAlert: true, allowBadge: false, allowSound: false },
  });
  return asked.granted;
}

/**
 * Turn the digest on (or move it) to `next`. Resolves false when the reader has not allowed
 * notifications, so nothing was scheduled.
 */
export function setDigest(next: DigestTime): Promise<boolean> {
  return serial(() => schedule(next));
}

async function schedule(next: DigestTime): Promise<boolean> {
  if (!(await allowed())) return false;
  // The digest is the app's only notification: whatever is scheduled now is the old time. It
  // goes only once the new one is scheduled, so a failure leaves the old one, still shown (#189).
  const old = await getAllScheduledNotificationsAsync();
  await scheduleNotificationAsync({
    content: {
      title: 'Your daily NoNews',
      body: 'What was decided, what went well, and what’s worth understanding.',
    },
    trigger:
      Platform.OS === 'ios'
        ? { type: SchedulableTriggerInputTypes.CALENDAR, repeats: true, ...next }
        : { type: SchedulableTriggerInputTypes.DAILY, channelId: CHANNEL, ...next },
  });
  await persist(next);
  await Promise.all(old.map((n) => cancelScheduledNotificationAsync(n.identifier)));
  return true;
}

/**
 * Whether the digest shown is the digest the device will deliver, checked whenever the setting
 * is shown (#189). A time with nothing scheduled behind it is off. "blocked": a time is set, but
 * notifications are turned off for NoNews in the system settings, so it won't arrive.
 */
export function checkDigest(): Promise<'ok' | 'blocked'> {
  return serial(check);
}

async function check(): Promise<'ok' | 'blocked'> {
  await load();
  if (!time) return 'ok';
  if (!(await getPermissionsAsync()).granted) return 'blocked';
  if ((await getAllScheduledNotificationsAsync()).length === 0) await persist(null);
  return 'ok';
}

export function turnOffDigest(): Promise<void> {
  return serial(async () => {
    await cancelAllScheduledNotificationsAsync();
    await persist(null);
  });
}

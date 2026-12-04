/**
 * Weekly returning readers (roadmap item 10). At most once a calendar week (UTC), the app tells
 * the backend whether it also checked in the week before. Nothing else is sent: no id, no time,
 * nothing about what was read. The last week sent is kept on this device.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';

import { sendCheckin } from '@/lib/api';

const KEY = 'nonews.checkin.v1';
const DAY = 24 * 60 * 60 * 1000;

/** The Monday (UTC) that starts the week `when` falls in, as "2026-11-30". */
export function weekStart(when: Date): string {
  const day = new Date(Date.UTC(when.getUTCFullYear(), when.getUTCMonth(), when.getUTCDate()));
  const sinceMonday = (day.getUTCDay() + 6) % 7;
  return new Date(day.getTime() - sinceMonday * DAY).toISOString().slice(0, 10);
}

let inFlight: Promise<void> | null = null;

/**
 * Check in once this week, if not done already. Called at launch and whenever the app comes back
 * to the foreground. Failures are silent and retried next time.
 */
export function checkIn(now = new Date()): Promise<void> {
  inFlight ??= send(now).finally(() => {
    inFlight = null;
  });
  return inFlight;
}

async function send(now: Date): Promise<void> {
  try {
    const thisWeek = weekStart(now);
    const last = await AsyncStorage.getItem(KEY);
    if (last === thisWeek) return;
    const lastWeek = weekStart(new Date(now.getTime() - 7 * DAY));
    await sendCheckin(last === lastWeek);
    await AsyncStorage.setItem(KEY, thisWeek);
  } catch {
    // Offline or the server is down: try again later.
  }
}

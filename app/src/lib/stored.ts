/**
 * Reading what the app keeps on this device (#188). A change must build on what is stored, so it
 * waits for the first read; a read that fails is tried again, and a change is never written over
 * a list that couldn't be read. Data that is stored but doesn't parse is lost already: it reads
 * as nothing.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';

/** Waits before trying a failed read again: the device's storage usually answers a moment later. */
const RETRY_MS = [100, 500];

export async function readStored<T>(key: string, parse: (raw: string | null) => T): Promise<T> {
  for (let attempt = 0; ; attempt++) {
    let raw: string | null;
    try {
      raw = await AsyncStorage.getItem(key);
    } catch (e) {
      if (attempt >= RETRY_MS.length) throw e;
      await new Promise((resolve) => setTimeout(resolve, RETRY_MS[attempt]));
      continue;
    }
    try {
      return parse(raw);
    } catch {
      return parse(null);
    }
  }
}

/**
 * `read`, run once: every caller waits for the same read. If it fails, the next caller (a change,
 * say) reads again.
 */
export function readOnce(read: () => Promise<void>): () => Promise<void> {
  let reading: Promise<void> | null = null;
  return () =>
    (reading ??= read().catch((e: unknown) => {
      reading = null;
      throw e;
    }));
}

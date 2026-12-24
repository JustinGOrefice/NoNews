/**
 * The country this phone's Region setting names, if it's in COUNTRIES: only read on the device,
 * to suggest a region the reader can accept (#218). Never sent anywhere, never set by itself.
 */
import { getLocales } from 'expo-localization';

import { COUNTRIES } from '@/lib/interests';

export function deviceCountry(): string | null {
  try {
    // The Region setting on iOS and Android; parsed from the browser's language on the web,
    // where it can be missing.
    const code = getLocales()[0]?.regionCode?.toLowerCase();
    return code && Object.hasOwn(COUNTRIES, code) ? code : null;
  } catch {
    return null;
  }
}

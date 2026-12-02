/**
 * Reader support (donations) settings.
 *
 * EXPO_PUBLIC_DONATE_URL: overrides the donation page (default: the NoNews Ko-fi page).
 *   Set it to an empty string to hide the button.
 * EXPO_PUBLIC_DONATE_ON_NATIVE: "true" to also show the button in the iOS and Android apps.
 *   App Store and Google Play rules on donation links to individuals vary by country and are
 *   enforced unevenly, so it stays off on phones unless you turn it on. Re-check both stores'
 *   payment rules before each store submission. The web build always shows it.
 */

function parseDonateUrl(value: string | undefined): `https://${string}` | null {
  if (!value?.startsWith('https://')) return null;
  return value as `https://${string}`;
}

const DEFAULT_DONATE_URL = 'https://ko-fi.com/justino93266';

export const DONATE_URL = parseDonateUrl(process.env.EXPO_PUBLIC_DONATE_URL ?? DEFAULT_DONATE_URL);

export const SHOW_DONATE =
  DONATE_URL !== null &&
  (process.env.EXPO_OS === 'web' || process.env.EXPO_PUBLIC_DONATE_ON_NATIVE === 'true');

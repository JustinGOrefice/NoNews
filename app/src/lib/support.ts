/**
 * Reader support (donations) settings.
 *
 * EXPO_PUBLIC_DONATE_URL: the Ko-fi page, e.g. https://ko-fi.com/nonews. Unset = no button.
 * EXPO_PUBLIC_DONATE_ON_NATIVE: "true" to also show the button in the iOS and Android apps.
 *   App Store and Google Play rules on donation links to individuals vary by country and are
 *   enforced unevenly, so it stays off on phones unless you turn it on. Re-check both stores'
 *   payment rules before each store submission. The web build always shows it.
 */

function parseDonateUrl(value: string | undefined): `https://${string}` | null {
  if (!value?.startsWith('https://')) return null;
  return value as `https://${string}`;
}

export const DONATE_URL = parseDonateUrl(process.env.EXPO_PUBLIC_DONATE_URL);

export const SHOW_DONATE =
  DONATE_URL !== null &&
  (process.env.EXPO_OS === 'web' || process.env.EXPO_PUBLIC_DONATE_ON_NATIVE === 'true');

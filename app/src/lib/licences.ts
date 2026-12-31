/**
 * The licences of the packages the app is built from, built into the iOS and Android apps so
 * that their Open-source licences screen works offline (#429). scripts/write-licences.js writes
 * the file from node_modules after `npm ci` (`npm run licences`); it isn't committed. The web
 * version serves the same list as a file instead (licences.web.ts).
 */
import list from '@/generated/licences.json';

export type PackageLicence = {
  name: string;
  version: string;
  /** The licence id package-lock.json gives, such as MIT. */
  license: string;
  /** The package's licence and notice files, as places in `Licences.texts`. */
  texts: number[];
};

export type Licences = {
  /** THIRD_PARTY_NOTICES.md: code from elsewhere kept in the app's own files. */
  notices: string;
  /** Each licence text once: many packages carry the same one. */
  texts: string[];
  packages: PackageLicence[];
};

/** The list, or null on the web, which links to /licences.txt. */
export const LICENCES: Licences | null = list;

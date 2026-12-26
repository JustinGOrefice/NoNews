// The web version doesn't build the licences list into its script, which every reader loads:
// it serves the same list as a file, /licences.txt, and About links to that (#429).
import type { Licences } from './licences';

export const LICENCES: Licences | null = null;

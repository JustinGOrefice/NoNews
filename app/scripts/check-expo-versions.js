#!/usr/bin/env node
// Fails when a dependency the Expo SDK pins isn't at the version that SDK expects (PR #244:
// Dependabot moved async-storage to 3.x while SDK 58 ships 2.2.0). Those packages hold native
// code built into the app, so they move with the SDK, by `npx expo install --fix`, and never
// one at a time. Offline: it reads the installed SDK's own list, bundledNativeModules.json.
// A package listed under "expo.install.exclude" in package.json is a deliberate exception.
//
// It compares major.minor only. `expo install` lets a second list, Expo's versions API,
// override this one on patches (react-native 0.88.1 there, 0.88.2 here, for SDK 58), so a
// patch can differ either way; a new minor or major (2.2 -> 3.1, 4.7 -> 4.8) is the break.
const path = require('node:path');

const app = path.resolve(__dirname, '..');
const pkg = require(path.join(app, 'package.json'));
const expected = require(path.join(app, 'node_modules/expo/bundledNativeModules.json'));
const sdk = require(path.join(app, 'node_modules/expo/package.json')).version;

const excluded = new Set(pkg.expo?.install?.exclude ?? []);
const declared = { ...pkg.dependencies, ...pkg.devDependencies };
// "~4.30.1" and "4.30.1" are both 4.30; a range Expo writes some other way isn't compared.
const minor = (range) => /^[~^=]?(\d+\.\d+)\.\d+/.exec(range)?.[1];
const wrong = Object.entries(declared).filter(
  ([name, range]) =>
    name in expected &&
    !excluded.has(name) &&
    minor(expected[name]) !== undefined &&
    minor(range) !== minor(expected[name])
);

if (wrong.length > 0) {
  console.error(`These packages aren't at the versions Expo ${sdk} expects:`);
  for (const [name, range] of wrong) {
    console.error(`  ${name}: ${range}, expected ${expected[name]}`);
  }
  console.error(
    'Run `npx expo install --fix` (or close an update PR that moved them on its own). ' +
      'They move with the Expo SDK.'
  );
  process.exit(1);
}
console.log(`Expo-pinned packages match Expo ${sdk}.`);

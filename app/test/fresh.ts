import type AsyncStorageType from '@react-native-async-storage/async-storage';

// The test's own React and React Native: the fresh module must use the same copies as the
// testing library, or its hooks fail.
const shared = { react: require('react'), 'react-native': require('react-native') };

/**
 * Load a module as if the app had just started: fresh module state and its own in-memory device
 * storage.
 */
export function fresh<T>(load: () => T): { mod: T; storage: typeof AsyncStorageType } {
  let out!: { mod: T; storage: typeof AsyncStorageType };
  jest.isolateModules(() => {
    for (const [name, value] of Object.entries(shared)) jest.doMock(name, () => value);
    out = { storage: require('@react-native-async-storage/async-storage'), mod: load() };
  });
  return out;
}

// Runs before each test file. Device storage lives in memory, fresh for each test file.
jest.mock('@react-native-async-storage/async-storage', () =>
  require('@react-native-async-storage/async-storage/jest/async-storage-mock')
);

// The web build's stylesheet (constants/theme.ts imports it): nothing for a component test.
jest.mock('@/global.css', () => ({}));

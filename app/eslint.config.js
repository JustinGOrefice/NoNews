// https://docs.expo.dev/guides/using-eslint/
const { defineConfig } = require('eslint/config');
const expoConfig = require('eslint-config-expo/flat');
const prettierConfig = require('eslint-config-prettier/flat');
const sonarjs = require('eslint-plugin-sonarjs');

module.exports = defineConfig([
  expoConfig,
  // Code smells: cognitive complexity, duplicated strings and branches, dead code.
  sonarjs.configs.recommended,
  {
    rules: {
      complexity: ['error', 12],
      'max-depth': ['error', 4],
      'max-params': ['error', 4],
      'no-console': ['error', { allow: ['warn', 'error'] }],
      eqeqeq: ['error', 'always'],
    },
  },
  // Tests load fresh copies of modules with require() (test/fresh.ts).
  {
    files: ['**/*.test.ts', '**/*.test.tsx', 'test/**', 'jest.setup.ts'],
    rules: { '@typescript-eslint/no-require-imports': 'off' },
  },
  // Must come last: turns off rules that conflict with Prettier formatting.
  prettierConfig,
  {
    ignores: [
      'dist/*',
      '.expo/*',
      'expo-env.d.ts',
      'coverage/*',
      'test-results/*',
      'playwright-report/*',
    ],
  },
]);

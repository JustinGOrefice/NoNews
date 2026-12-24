/**
 * End-to-end tests: the app's web build in a phone-sized browser, against a local backend
 * seeded with known stories (backend/tests/e2e/seed.py). No real API keys, no Claude calls.
 *
 *   npm run e2e
 */
import { defineConfig, devices } from '@playwright/test';

const API_PORT = 8765;
const WEB_PORT = 8766;
const API_URL = `http://127.0.0.1:${API_PORT}`;
const DB = process.env.NONEWS_E2E_DB ?? '/tmp/nonews-e2e.db'; // replaced on each run

export default defineConfig({
  testDir: './e2e',
  // One backend database for every test: run them one at a time.
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    ...devices['Pixel 7'],
    baseURL: `http://127.0.0.1:${WEB_PORT}`,
    trace: 'retain-on-failure',
  },
  webServer: [
    {
      // A fresh database of known stories, then the API on it.
      command: `uv run python -m tests.e2e.seed ${DB} && uv run nonews --db ${DB} serve --host 127.0.0.1 --port ${API_PORT}`,
      cwd: '../backend',
      env: { ...process.env, VIRTUAL_ENV: '' },
      url: `${API_URL}/health`,
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      // The web build, with its licences file, pointed at that API.
      command: `node scripts/write-licences.js && npx expo export --platform web && npx expo serve --port ${WEB_PORT}`,
      env: { ...process.env, EXPO_PUBLIC_API_URL: API_URL },
      url: `http://127.0.0.1:${WEB_PORT}`,
      reuseExistingServer: false,
      timeout: 180_000,
    },
  ],
});

/**
 * When a section can't load, readers are told what they can do, not how the app is set up:
 * the server's address and the setup hint are only for whoever is developing the app.
 */
import { render, screen } from '@testing-library/react-native';

import { FeedScreen } from '@/components/feed-screen';

jest.mock('expo-router', () => ({
  Link: ({ children }: { children: React.ReactNode }) => children,
  useFocusEffect: () => {},
}));

const dev = __DEV__;
const HINT = /EXPO_PUBLIC_API_URL/;
const setDev = (on: boolean) => {
  (globalThis as unknown as { __DEV__: boolean }).__DEV__ = on;
};

beforeEach(() => {
  globalThis.fetch = jest.fn(async () => {
    throw new TypeError('Network request failed');
  }) as unknown as typeof fetch;
});
afterEach(() => setDev(dev));

async function showFailedSection() {
  await render(<FeedScreen category="decisions" />);
  await screen.findByText('Couldn’t reach the NoNews server.');
}

it('tells readers to check their connection, and nothing about the setup', async () => {
  setDev(false);
  await showFailedSection();
  expect(screen.getByText('Check your connection and try again.')).toBeTruthy();
  expect(screen.getByText('Try again')).toBeTruthy();
  expect(screen.queryByText(HINT)).toBeNull();
});

it('also shows the address it tried while developing', async () => {
  setDev(true);
  await showFailedSection();
  expect(screen.getByText('Check your connection and try again.')).toBeTruthy();
  expect(screen.getByText(HINT)).toBeTruthy();
});

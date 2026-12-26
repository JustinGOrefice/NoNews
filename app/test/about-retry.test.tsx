/**
 * About loads its source list and the balance check when it's shown. A tab is never mounted
 * again, so what failed is asked for again each time About is shown, and on "Try again" (#186).
 */
import { act, fireEvent, render, screen } from '@testing-library/react-native';

import AboutScreen from '@/app/(tabs)/about';

/** Each focus of About: call one to show the tab again. */
const mockFocus: (() => () => void)[] = [];

jest.mock('expo-router', () => ({
  Link: ({ children }: { children: React.ReactNode }) => children,
  useFocusEffect: (load: () => () => void) =>
    jest.requireActual('react').useEffect(() => {
      mockFocus.push(load);
      return load();
    }, [load]),
}));
jest.mock('@/components/digest-settings', () => ({ DigestSettings: () => null }));
jest.mock('@/components/checkin-settings', () => ({ CheckinSettings: () => null }));

const SOURCE = { id: 'npr', name: 'NPR', homepage: '', kind: 'public_broadcaster' };
let online = false;
let balanceStatus = 200;
const asked: string[] = [];

beforeEach(() => {
  mockFocus.length = 0;
  asked.length = 0;
  online = false;
  balanceStatus = 200;
  globalThis.fetch = jest.fn(async (url: string) => {
    asked.push(url.replace(/^.*\/v1\//, ''));
    if (!online) throw new TypeError('Network request failed');
    const balance = url.endsWith('/v1/balance');
    const status = balance ? balanceStatus : 200;
    const body = balance ? { stories: 0 } : [SOURCE];
    return { ok: status < 300, status, json: async () => body };
  }) as unknown as typeof fetch;
});

async function showAgain() {
  await act(async () => {
    mockFocus.at(-1)!();
  });
}

it('loads what failed when About is shown again', async () => {
  await render(<AboutScreen />);
  expect(await screen.findByText('Couldn’t load the source list.')).toBeTruthy();
  expect(screen.queryByText('See the balance counts')).toBeNull();
  online = true;
  await showAgain();
  expect(await screen.findByText('NPR')).toBeTruthy();
  expect(await screen.findByText('See the balance counts')).toBeTruthy();
  expect(screen.queryByText('Couldn’t load the source list.')).toBeNull();
  // Loaded now: showing About again asks for nothing.
  const count = asked.length;
  await showAgain();
  expect(asked).toHaveLength(count);
});

it('tries the source list again on request', async () => {
  await render(<AboutScreen />);
  online = true;
  fireEvent.press(await screen.findByText('Try again'));
  expect(await screen.findByText('NPR')).toBeTruthy();
});

it('takes "not published" as an answer, and doesn’t ask again', async () => {
  online = true;
  balanceStatus = 404;
  await render(<AboutScreen />);
  await screen.findByText('NPR');
  await showAgain();
  expect(asked.filter((u) => u === 'balance')).toHaveLength(1);
  expect(screen.queryByText('See the balance counts')).toBeNull();
});

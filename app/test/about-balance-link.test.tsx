/**
 * The About tab's link to the Balance page is the switch readers see (#90): hidden while the
 * server answers 404 (not published) or fails, shown once it serves the counts.
 */
import { render, screen } from '@testing-library/react-native';

import AboutScreen from '@/app/(tabs)/about';

jest.mock('expo-router', () => ({
  Link: ({ children }: { children: React.ReactNode }) => children,
  // Shown once: About's first focus.
  useFocusEffect: (load: () => () => void) => jest.requireActual('react').useEffect(load, [load]),
}));
// Notifications aren't what this test is about.
jest.mock('@/components/digest-settings', () => ({ DigestSettings: () => null }));
jest.mock('@/components/checkin-settings', () => ({ CheckinSettings: () => null }));

const LINK = 'See the balance counts';

/** /v1/sources answers an empty list; /v1/balance answers `balanceStatus`. */
function serve(balanceStatus: number) {
  globalThis.fetch = jest.fn(async (url: string) => {
    const status = url.endsWith('/v1/balance') ? balanceStatus : 200;
    const body = url.endsWith('/v1/balance') ? { stories: 0 } : [];
    return { ok: status >= 200 && status < 300, status, json: async () => body };
  }) as unknown as typeof fetch;
}

async function showAbout() {
  await render(<AboutScreen />);
  // The sources list and the balance check load together; wait for both requests.
  await screen.findByText('See all corrections');
  await new Promise((resolve) => setTimeout(resolve, 0));
}

it('hides the link while the counts aren’t published', async () => {
  serve(404);
  await showAbout();
  expect(screen.queryByText(LINK)).toBeNull();
});

it('shows the link once the server serves the counts', async () => {
  serve(200);
  await render(<AboutScreen />);
  expect(await screen.findByText(LINK)).toBeTruthy();
});

it('hides the link when the server fails', async () => {
  serve(500);
  await showAbout();
  expect(screen.queryByText(LINK)).toBeNull();
});

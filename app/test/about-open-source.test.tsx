/**
 * About links to NoNews's source code, which the AGPL asks a network service to offer its
 * readers (#429). The packages' licences are a file of the web build, so the iOS and Android
 * apps don't link to them yet (the e2e tests check the web version's link).
 */
import { render, screen } from '@testing-library/react-native';

import AboutScreen from '@/app/(tabs)/about';

jest.mock('expo-router', () => ({
  Link: ({ children }: { children: React.ReactNode }) => children,
  useFocusEffect: (load: () => () => void) => jest.requireActual('react').useEffect(load, [load]),
}));
jest.mock('@/components/digest-settings', () => ({ DigestSettings: () => null }));

it('links to the source code, and not to a licences file the app doesn’t have', async () => {
  globalThis.fetch = jest.fn(async () => ({
    ok: false,
    status: 404,
    json: async () => ({}),
  })) as unknown as typeof fetch;
  await render(<AboutScreen />);
  expect(await screen.findByText('Source code')).toBeTruthy();
  expect(screen.queryByText('Open-source licences')).toBeNull();
});

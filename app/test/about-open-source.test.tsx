/**
 * About links to NoNews's source code, which the AGPL asks a network service to offer its
 * readers, and to the packages' licences (#429). On iOS and Android the licences are a screen
 * of the app's own (licences-screen.test.tsx); the e2e tests check the web version's file.
 */
import { render, screen, within } from '@testing-library/react-native';

import AboutScreen from '@/app/(tabs)/about';

jest.mock('expo-router', () => ({
  // Marked with its address, so a test can tell where a link goes.
  Link: ({ children, href }: { children: React.ReactNode; href: string }) => {
    const { View } = jest.requireActual('react-native');
    return <View testID={`link ${href}`}>{children}</View>;
  },
  useFocusEffect: (load: () => () => void) => jest.requireActual('react').useEffect(load, [load]),
}));
jest.mock('@/components/digest-settings', () => ({ DigestSettings: () => null }));
jest.mock('@/components/checkin-settings', () => ({ CheckinSettings: () => null }));

it('links to the source code, and to the licences screen on iOS and Android', async () => {
  globalThis.fetch = jest.fn(async () => ({
    ok: false,
    status: 404,
    json: async () => ({}),
  })) as unknown as typeof fetch;
  await render(<AboutScreen />);
  expect(await screen.findByText('Source code')).toBeTruthy();
  const licences = screen.getByTestId('link /licences');
  expect(within(licences).getByText('Open-source licences')).toBeTruthy();
});

/**
 * The iOS and Android apps show the packages' licences on a screen of their own, from a list
 * built into the app, so it needs no connection (#429). scripts/write-licences.js writes the
 * real list; write-licences.test.ts tests what goes in it.
 */
import { render, screen } from '@testing-library/react-native';

import LicencesScreen from '@/app/licences';

jest.mock('expo-router', () => ({
  Link: ({ children }: { children: React.ReactNode }) => children,
}));
jest.mock('@/lib/licences', () => ({
  LICENCES: {
    notices: '# Third-party notices\n\nCopyright (c) 2015-present 650 Industries, Inc.',
    texts: ['MIT License\n\nCopyright (c) Meta', 'Copyright (c) Sebastian McKenzie'],
    packages: [
      { name: '@babel/core', version: '7.29.0', license: 'MIT', texts: [1] },
      { name: '@babel/runtime', version: '7.28.4', license: 'MIT', texts: [1] },
      { name: 'no-licence', version: '0.1.0', license: 'ISC', texts: [] },
      { name: 'react', version: '19.3.1', license: 'MIT', texts: [0] },
    ],
  },
}));

beforeEach(async () => {
  await render(<LicencesScreen />);
});

it('counts the packages, then gives the app’s own notices', () => {
  expect(screen.getByText(/built on 4 open-source packages/)).toBeTruthy();
  expect(screen.getByText(/650 Industries/)).toBeTruthy();
});

it('names each package with its version and licence, then its licence texts', () => {
  expect(screen.getByText('react 19.3.1 (MIT)')).toBeTruthy();
  expect(screen.getByText(/Copyright \(c\) Meta/)).toBeTruthy();
  // A text several packages share is kept once in the list and shown with each of them.
  expect(screen.getByText('@babel/core 7.29.0 (MIT)')).toBeTruthy();
  expect(screen.getAllByText('Copyright (c) Sebastian McKenzie')).toHaveLength(2);
});

it('says so when a package has no licence file', () => {
  expect(screen.getByText(/package\.json gives its licence as ISC/)).toBeTruthy();
});

/**
 * A reader with no region is offered the one their phone's Region setting names, if NoNews
 * covers it. Only a tap sets it (#218).
 */
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import { fresh } from './fresh';

import { deviceCountry } from '@/lib/device-region';

// What the phone's Region setting says; `mock` lets the factory read it.
let mockRegionCode: string | null = 'GB';
let mockThrows = false;
jest.mock('expo-localization', () => ({
  getLocales: () => {
    if (mockThrows) throw new Error('no locales');
    return [{ languageTag: 'en-GB', regionCode: mockRegionCode }];
  },
}));

jest.mock('expo-router', () => ({
  Link: ({ children }: { children: React.ReactNode }) => children,
  useFocusEffect: () => {},
  router: { canGoBack: () => true, back: jest.fn(), replace: jest.fn() },
}));

const KEY = 'nonews.interests.v1';
const USE_UK = { name: 'Use the United Kingdom as your region' };

beforeEach(() => {
  mockRegionCode = 'GB';
  mockThrows = false;
  // The feed screens can't reach a server here: these tests are about the card above them.
  globalThis.fetch = jest.fn(async () => {
    throw new TypeError('Network request failed');
  }) as unknown as typeof fetch;
});

describe('deviceCountry', () => {
  it('gives a country NoNews covers, as its code', () => {
    expect(deviceCountry()).toBe('gb');
    mockRegionCode = 'IN';
    expect(deviceCountry()).toBe('in');
  });

  it('gives nothing for other countries, a missing region, or an error', () => {
    mockRegionCode = 'FR';
    expect(deviceCountry()).toBeNull();
    mockRegionCode = null; // the web, when the browser's language names no region
    expect(deviceCountry()).toBeNull();
    mockThrows = true;
    expect(deviceCountry()).toBeNull();
  });
});

/** The app as if it had just started: fresh modules and empty device storage. */
async function start<T>(load: () => T) {
  const { mod, storage } = fresh(() => ({
    ...load(),
    store: require('@/lib/interests') as typeof import('@/lib/interests'),
  }));
  await storage.clear();
  return { mod, storage };
}

const feedScreen = () => ({
  Feed: (require('@/components/feed-screen') as typeof import('@/components/feed-screen'))
    .FeedScreen,
});

it('waits until the stored interests are read', async () => {
  const { mod } = await start(() => ({
    Suggestion: (
      require('@/components/region-suggestion') as typeof import('@/components/region-suggestion')
    ).RegionSuggestion,
  }));
  // Nothing has read the stored interests yet, so `null` may not be the reader's region.
  await render(<mod.Suggestion region={null} onUse={jest.fn()} />);
  expect(mod.store.interestsReady()).toBe(false);
  expect(screen.queryByText(/Your phone’s region/)).toBeNull();
});

describe('the intro card', () => {
  it('offers the phone’s region, and a tap sets it', async () => {
    const { mod, storage } = await start(feedScreen);
    await render(<mod.Feed category="decisions" />);
    expect(await screen.findByText('Your phone’s region is the United Kingdom.')).toBeTruthy();

    await fireEvent.press(screen.getByRole('button', USE_UK));

    await waitFor(() => expect(mod.store.interestsReady()).toBe(true));
    await waitFor(async () => expect(JSON.parse((await storage.getItem(KEY))!).region).toBe('gb'));
    // With a region picked, the invitation has done its job.
    expect(screen.queryByText('Make NoNews yours')).toBeNull();
  }, 30_000);

  it('offers nothing it can’t use, and sets nothing by itself', async () => {
    mockRegionCode = 'FR';
    const { mod, storage } = await start(feedScreen);
    await render(<mod.Feed category="decisions" />);
    expect(await screen.findByText('Make NoNews yours')).toBeTruthy();
    expect(screen.queryByText(/Your phone’s region/)).toBeNull();
    expect(await storage.getItem(KEY)).toBeNull();
  });
});

describe('the interests screen', () => {
  const interestsScreen = () => ({
    Screen: (require('@/app/interests') as typeof import('@/app/interests')).default,
  });

  it('offers the phone’s region while none is picked, and a tap picks it', async () => {
    const { mod, storage } = await start(interestsScreen);
    await render(<mod.Screen />);
    await waitFor(() => expect(mod.store.interestsReady()).toBe(true));
    expect(screen.getByRole('radio', { name: 'None', checked: true })).toBeTruthy();
    expect(await storage.getItem(KEY)).toBeNull(); // nothing set until the reader taps

    await fireEvent.press(screen.getByRole('button', USE_UK));

    expect(await screen.findByText('✓ Saved on this device')).toBeTruthy();
    expect(screen.getByRole('radio', { name: 'United Kingdom', checked: true })).toBeTruthy();
    expect(screen.queryByText(/Your phone’s region/)).toBeNull();
    expect(JSON.parse((await storage.getItem(KEY))!).region).toBe('gb');
  });

  it('says nothing once the reader has a region', async () => {
    const { mod } = await start(interestsScreen);
    await mod.store.setRegion('ca');
    await render(<mod.Screen />);
    expect(await screen.findByRole('radio', { name: 'Canada', checked: true })).toBeTruthy();
    expect(screen.queryByText(/Your phone’s region/)).toBeNull();
  });
});

/**
 * On the interests screen, a reader can tell what is picked and that it is saved (#137).
 */
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import { fresh } from './fresh';

jest.mock('expo-router', () => ({
  router: { canGoBack: () => true, back: jest.fn(), replace: jest.fn() },
}));

afterEach(() => jest.restoreAllMocks());

const KEY = 'nonews.interests.v1';

/**
 * The screen as if the app had just started, with nothing picked: its own store, and device
 * storage cleared (it outlives `fresh` within a file). Returns that storage.
 */
async function openScreen() {
  const { mod, storage } = fresh(() => ({
    Screen: (require('@/app/interests') as typeof import('@/app/interests')).default,
    store: require('@/lib/interests') as typeof import('@/lib/interests'),
  }));
  await storage.clear();
  await render(<mod.Screen />);
  await waitFor(() => expect(mod.store.interestsReady()).toBe(true));
  return storage;
}

it('marks a picked topic, says it is saved, and lists it', async () => {
  const storage = await openScreen();
  expect(screen.getByText('Changes save as you tap.')).toBeTruthy();
  expect(screen.getByText('Nothing picked yet.')).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: 'Space' })).not.toBeChecked();

  await fireEvent.press(screen.getByText('Space'));

  expect(await screen.findByText('✓ Saved on this device')).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: 'Space' })).toBeChecked();
  expect(screen.getByText('Following Space')).toBeTruthy();
  expect(JSON.parse((await storage.getItem(KEY))!).follow).toEqual(['topic:space']);
});

it('picks one region at a time', async () => {
  await openScreen();
  await fireEvent.press(screen.getByText('Canada'));
  expect(await screen.findByRole('radio', { name: 'Canada', checked: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'None', checked: false })).toBeTruthy();
  expect(screen.getByText(/Region: Canada/)).toBeTruthy();
});

it('says when a change could not be saved', async () => {
  const warn = jest.spyOn(console, 'warn').mockImplementation(() => {});
  const storage = await openScreen();
  jest.spyOn(storage, 'setItem').mockRejectedValueOnce(new Error('disk full'));
  await fireEvent.press(screen.getByText('Science'));
  expect(await screen.findByText('Couldn’t save your last change. Please try again.')).toBeTruthy();
  expect(warn).toHaveBeenCalledWith('Interests:', expect.any(Error));
  // Not shown as picked, so tapping it again retries instead of undoing it.
  expect(screen.getByRole('checkbox', { name: 'Science' })).not.toBeChecked();
});

it('reports the latest tap, not an earlier write that fails after it', async () => {
  jest.spyOn(console, 'warn').mockImplementation(() => {});
  const storage = await openScreen();
  let fail!: (e: Error) => void;
  jest
    .spyOn(storage, 'setItem')
    .mockReturnValueOnce(new Promise<void>((_, reject) => (fail = reject)));
  await fireEvent.press(screen.getByText('Space')); // its write hangs; test 1 picked it too
  await fireEvent.press(screen.getByText('Ireland')); // saves Space too
  expect(await screen.findByText('✓ Saved on this device')).toBeTruthy();
  await act(async () => fail(new Error('disk full')));
  expect(screen.getByText('✓ Saved on this device')).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: 'Space' })).toBeChecked();
});

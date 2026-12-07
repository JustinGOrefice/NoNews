/**
 * On the interests screen, a reader can tell what is picked and that it is saved (#137).
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { act, fireEvent, render, screen } from '@testing-library/react-native';

import InterestsScreen from '@/app/interests';

jest.mock('expo-router', () => ({
  router: { canGoBack: () => true, back: jest.fn(), replace: jest.fn() },
}));

afterEach(() => jest.restoreAllMocks());

it('marks a picked topic, says it is saved, and lists it', async () => {
  await render(<InterestsScreen />);
  expect(screen.getByText('Changes save as you tap.')).toBeTruthy();
  expect(screen.getByText('Nothing picked yet.')).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: 'Space' })).not.toBeChecked();

  await fireEvent.press(screen.getByText('Space'));

  expect(await screen.findByText('✓ Saved on this device')).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: 'Space' })).toBeChecked();
  expect(screen.getByText('Following Space')).toBeTruthy();
  expect(JSON.parse((await AsyncStorage.getItem('nonews.interests.v1'))!).follow).toEqual([
    'topic:space',
  ]);
});

it('picks one region at a time', async () => {
  await render(<InterestsScreen />);
  await fireEvent.press(screen.getByText('Canada'));
  expect(await screen.findByRole('radio', { name: 'Canada', checked: true })).toBeTruthy();
  expect(screen.getByRole('radio', { name: 'None', checked: false })).toBeTruthy();
  expect(screen.getByText(/Region: Canada/)).toBeTruthy();
});

it('says when a change could not be saved', async () => {
  const warn = jest.spyOn(console, 'warn').mockImplementation(() => {});
  jest.spyOn(AsyncStorage, 'setItem').mockRejectedValueOnce(new Error('disk full'));
  await render(<InterestsScreen />);
  await fireEvent.press(screen.getByText('Science'));
  expect(await screen.findByText('Couldn’t save your last change. Please try again.')).toBeTruthy();
  expect(warn).toHaveBeenCalledWith('Interests:', expect.any(Error));
  // Not shown as picked, so tapping it again retries instead of undoing it.
  expect(screen.getByRole('checkbox', { name: 'Science' })).not.toBeChecked();
});

it('reports the latest tap, not an earlier write that fails after it', async () => {
  jest.spyOn(console, 'warn').mockImplementation(() => {});
  let fail!: (e: Error) => void;
  jest
    .spyOn(AsyncStorage, 'setItem')
    .mockReturnValueOnce(new Promise<void>((_, reject) => (fail = reject)));
  await render(<InterestsScreen />);
  await fireEvent.press(screen.getByText('Health')); // its write hangs
  await fireEvent.press(screen.getByText('Ireland')); // saves Health too
  expect(await screen.findByText('✓ Saved on this device')).toBeTruthy();
  await act(async () => fail(new Error('disk full')));
  expect(screen.getByText('✓ Saved on this device')).toBeTruthy();
  expect(screen.getByRole('checkbox', { name: 'Health' })).toBeChecked();
});

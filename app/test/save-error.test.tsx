/**
 * A tap on Save that the device can't write says so on the article page, so it doesn't look
 * ignored when the star goes back (#428).
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { fireEvent, render, screen } from '@testing-library/react-native';

import ArticleScreen from '@/app/article/[id]';

import { article } from './article';

jest.mock('expo-router', () => ({
  useLocalSearchParams: () => ({ id: 'e1' }),
  Link: ({ children }: { children: React.ReactNode }) => children,
}));
jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

const story = article('e1', { headline: 'Council adopts budget' });
const SAVED_KEY = 'nonews.saved.v1';

beforeEach(async () => {
  await AsyncStorage.clear();
  globalThis.fetch = jest.fn(async () => ({
    ok: true,
    status: 200,
    json: async () => story,
  })) as unknown as typeof fetch;
});

/**
 * Make the device refuse the next write to Saved, and only that one. AsyncStorage's jest mock
 * is already a mock function, so the refusal wraps its own implementation.
 */
function refuseNextSave() {
  const setItem = jest.mocked(AsyncStorage.setItem);
  const original = setItem.getMockImplementation()!;
  setItem.mockImplementation(async (key: string, value: string) => {
    if (key !== SAVED_KEY) return original(key, value);
    setItem.mockImplementation(original);
    throw new Error('disk full');
  });
}

it('says a save failed, and clears the line once a save works', async () => {
  await render(<ArticleScreen />);
  expect(await screen.findByText('Council adopts budget')).toBeTruthy();

  refuseNextSave();
  await fireEvent.press(screen.getByText('☆ Save'));
  expect(await screen.findByText('Couldn’t save this story. Try again.')).toBeTruthy();
  expect(screen.getByText('☆ Save')).toBeTruthy(); // not shown as saved

  await fireEvent.press(screen.getByText('☆ Save'));
  expect(await screen.findByText('★ Saved')).toBeTruthy();
  expect(screen.queryByText('Couldn’t save this story. Try again.')).toBeNull();

  refuseNextSave();
  await fireEvent.press(screen.getByText('★ Saved'));
  expect(await screen.findByText('Couldn’t remove this story from Saved. Try again.')).toBeTruthy();
  expect(screen.getByText('★ Saved')).toBeTruthy(); // still saved on the device
  await fireEvent.press(screen.getByText('★ Saved')); // Saved is kept between tests
});

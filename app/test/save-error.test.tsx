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

afterEach(() => jest.restoreAllMocks());

/** Make the device refuse the next write to Saved, and only that one. */
function refuseNextSave() {
  const setItem = AsyncStorage.setItem.bind(AsyncStorage);
  let refused = false;
  jest.spyOn(AsyncStorage, 'setItem').mockImplementation(async (key: string, value: string) => {
    if (key === SAVED_KEY && !refused) {
      refused = true;
      throw new Error('disk full');
    }
    return setItem(key, value);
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

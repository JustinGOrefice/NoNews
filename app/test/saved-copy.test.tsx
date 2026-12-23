/**
 * A saved story the server can't give (offline, or no longer in NoNews) shows the reader's copy.
 * That copy still links to its source and can leave Saved, as can any story in the list (#187).
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { fireEvent, render, screen, within } from '@testing-library/react-native';
import { openBrowserAsync } from 'expo-web-browser';

import ArticleScreen from '@/app/article/[id]';
import SavedScreen from '@/app/saved';
import { toggleSaved } from '@/lib/saved';

import { article } from './article';

jest.mock('expo-router', () => {
  const { View } = jest.requireActual('react-native');
  return {
    useLocalSearchParams: () => ({ id: 's1' }),
    // Marked, so a test can tell what's inside a link: a press there would open the story.
    Link: ({ children }: { children: React.ReactNode }) => <View testID="link">{children}</View>,
  };
});
jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

const story = article('s1', { headline: 'Council adopts budget', url: 'https://example.org/s1' });

beforeEach(async () => {
  await AsyncStorage.clear();
  globalThis.fetch = jest.fn(async () => ({
    ok: false,
    status: 404,
    json: async () => ({}),
  })) as unknown as typeof fetch;
  await toggleSaved(story);
});

const stored = async () => JSON.parse((await AsyncStorage.getItem('nonews.saved.v1')) ?? '[]');

it('links a saved copy to its source, and can remove it', async () => {
  await render(<ArticleScreen />);
  expect(await screen.findByText(/Showing your saved copy/)).toBeTruthy();
  expect(screen.getByText(/This summary was written by AI/)).toBeTruthy(); // as on the live page
  await fireEvent.press(screen.getByText(`Read the original at ${story.source.name}`));
  expect(openBrowserAsync).toHaveBeenCalledWith('https://example.org/s1', expect.anything());
  await fireEvent.press(screen.getByText('Remove from Saved'));
  expect(await stored()).toEqual([]);
  expect(await screen.findByText('This story is no longer in NoNews.')).toBeTruthy();
});

it('keeps the credit its source’s licence asks for, with a link to the licence', async () => {
  const licence = { name: 'Open Government Licence v3.0', url: 'https://example.org/ogl' };
  const source = { ...story.source, licence };
  await toggleSaved(story); // out, then in again as a story that has a credit
  await toggleSaved({ ...story, source, credit: 'Contains public sector information.' });
  await render(<ArticleScreen />);
  expect(await screen.findByText(/Showing your saved copy/)).toBeTruthy();
  expect(
    screen.getByText(
      'Contains public sector information. Changed by NoNews: the headline and summary are its own.'
    )
  ).toBeTruthy();
  expect(within(screen.getByTestId('link')).getByText(licence.name)).toBeTruthy();
  await fireEvent.press(screen.getByText('Remove from Saved')); // Saved is kept between tests
});

it('removes a story from the Saved list without opening it', async () => {
  await render(<SavedScreen />);
  expect(await screen.findByText('Council adopts budget')).toBeTruthy();
  // Remove sits beside the story's link, not in it: on web a press inside would open the story.
  const link = screen.getByTestId('link');
  expect(within(link).getByText('Council adopts budget')).toBeTruthy();
  expect(within(link).queryByLabelText('Remove “Council adopts budget” from Saved')).toBeNull();
  await fireEvent.press(screen.getByLabelText('Remove “Council adopts budget” from Saved'));
  expect(await stored()).toEqual([]);
  expect(await screen.findByText(/Nothing saved yet/)).toBeTruthy();
});

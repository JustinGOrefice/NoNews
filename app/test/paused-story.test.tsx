/**
 * A story from a paused source (#389, #404) is hidden, not retracted (#422): its page says the
 * source is paused, links to the original and shows none of NoNews's rewrite. A copy a reader
 * saved keeps only its headline, on Saved and on the story's page, and can still leave Saved.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { fireEvent, render, screen, within } from '@testing-library/react-native';
import { openBrowserAsync } from 'expo-web-browser';

import ArticleScreen from '@/app/article/[id]';
import SavedScreen from '@/app/saved';
import type { PausedStory } from '@/lib/api';
import { notePaused } from '@/lib/paused';
import { removeSaved, toggleSaved } from '@/lib/saved';

import { article } from './article';

jest.mock('expo-router', () => {
  const { View } = jest.requireActual('react-native');
  return {
    useLocalSearchParams: () => ({ id: 's1' }),
    Link: ({ children }: { children: React.ReactNode }) => <View testID="link">{children}</View>,
  };
});
jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

const story = article('s1', {
  headline: 'Senate passes farm bill',
  summary: 'NoNews’s rewrite of the story.',
  why_it_matters: 'Farm aid for three years.',
});
const paused: PausedStory = {
  id: 's1',
  source_id: story.source_id,
  source: story.source,
  url: story.url,
  published_at: story.published_at,
  day: null,
  category: 'decisions',
  state: 'paused',
  retracted: false,
};
const BANNER = /^Paused\. NoNews has stopped showing NPR Politics’s stories/;

/** The server: the story's paused answer, the list of paused sources, or neither (offline). */
function serve({ offline = false, retracted = false } = {}) {
  globalThis.fetch = jest.fn(async (url: string) => {
    if (offline) throw new Error('Network request failed');
    const json = url.endsWith('/v1/sources/paused') ? [story.source.id] : { ...paused, retracted };
    return { ok: true, status: 200, json: async () => json };
  }) as unknown as typeof fetch;
}

const stored = async () => JSON.parse((await AsyncStorage.getItem('nonews.saved.v1')) ?? '[]');

beforeEach(() => serve());

it('says the source is paused, links to the original and shows no rewrite', async () => {
  await render(<ArticleScreen />);
  expect(await screen.findByText(BANNER)).toBeTruthy();
  expect(screen.queryByText(/This story is no longer in NoNews/)).toBeNull();
  expect(screen.queryByText(story.headline)).toBeNull(); // the server sends none of it
  expect(screen.queryByText('Why it matters')).toBeNull();
  expect(screen.queryByText('☆ Save')).toBeNull();
  expect(screen.getByText(/This story isn’t retracted/)).toBeTruthy();
  await fireEvent.press(screen.getByText('Read the original at NPR Politics'));
  expect(openBrowserAsync).toHaveBeenCalledWith(story.url, expect.anything());
});

it('never says a story the editor retracted isn’t retracted', async () => {
  serve({ retracted: true });
  await render(<ArticleScreen />);
  expect(await screen.findByText(/NoNews had also retracted this story\./)).toBeTruthy();
  expect(screen.queryByText(/isn’t retracted/)).toBeNull();
});

describe('a saved copy', () => {
  beforeEach(() => toggleSaved(story));
  afterEach(() => removeSaved(story.id)); // Saved is kept between tests

  it('keeps only its headline on Saved, and keeps its text on the device', async () => {
    await render(<SavedScreen />);
    expect(
      await screen.findByText(
        'NPR Politics is paused while NoNews asks for its permission, so the summary isn’t shown.'
      )
    ).toBeTruthy();
    const link = screen.getByTestId('link');
    expect(within(link).getByText(story.headline)).toBeTruthy(); // still opens the story
    expect(screen.queryByText(story.summary)).toBeNull();
    // Left as it was, so it reads in full again once the source is back.
    expect((await stored())[0].summary).toBe(story.summary);
  });

  it('shows its headline on the story’s page, not the rewrite, and can leave Saved', async () => {
    await render(<ArticleScreen />);
    expect(await screen.findByText(BANNER)).toBeTruthy();
    expect(screen.getByText(story.headline)).toBeTruthy();
    expect(screen.queryByText(story.summary)).toBeNull();
    expect(screen.queryByText(story.why_it_matters)).toBeNull();
    await fireEvent.press(screen.getByText('Remove from Saved'));
    expect(await stored()).toEqual([]);
  });

  it('is trimmed offline too, from the list the app already has', async () => {
    notePaused(story.source.id); // as an earlier start of the app kept it (lib/paused.test.ts)
    serve({ offline: true });
    await render(<ArticleScreen />);
    expect(await screen.findByText(BANNER)).toBeTruthy();
    expect(screen.getByText(story.headline)).toBeTruthy();
    expect(screen.queryByText(story.summary)).toBeNull();
    expect(screen.queryByText(/Showing your saved copy/)).toBeNull();
    expect(screen.queryByText(/retracted/)).toBeNull(); // unknown offline: it says neither
  });
});

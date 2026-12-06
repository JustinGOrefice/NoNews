/**
 * A story page can carry a category the app has no section for. A story removed after its
 * source revised it was rejected, and a rejected article's own category is "none". The API now
 * serves the section it was published in, but records made before it kept that can't.
 */
import { fireEvent, render, screen } from '@testing-library/react-native';

import ArticleScreen from '@/app/article/[id]';
import SavedScreen from '@/app/saved';
import type { Article } from '@/lib/api';
import { toggleSaved } from '@/lib/saved';

import { article } from './article';

jest.mock('expo-router', () => ({
  useLocalSearchParams: () => ({ id: 'a1' }),
  Link: ({ children }: { children: React.ReactNode }) => children,
}));
jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

const REMOVED_BANNER = /^No longer in NoNews\./;
const removed = (extra: Partial<Article> = {}) =>
  article('a1', { state: 'removed', corrections: [], ...extra });

/** Render the story page as the API serves this story. */
async function open(story: Article) {
  globalThis.fetch = jest.fn(async () => ({
    ok: true,
    status: 200,
    json: async () => story,
  })) as unknown as typeof fetch;
  await render(<ArticleScreen />);
  await screen.findByText(story.headline);
}

describe('the page of a story removed after its source revised it', () => {
  it('shows the version readers saw, under the section it was published in', async () => {
    await open(removed());
    expect(screen.getByText('DECISIONS')).toBeTruthy();
    expect(screen.getByText(REMOVED_BANNER)).toBeTruthy();
    expect(screen.getByText('Summary.')).toBeTruthy();
    expect(screen.queryByText('Was this useful?')).toBeNull(); // only asked of published stories
  });

  it('still opens when the API has no section for it', async () => {
    await open(removed({ category: 'none' }));
    expect(screen.getByText(REMOVED_BANNER)).toBeTruthy();
    expect(screen.getByText('Summary.')).toBeTruthy();
    expect(screen.queryByText('DECISIONS')).toBeNull();

    await fireEvent.press(screen.getByText(/Why is this here\?/));
    expect(screen.getByText('Substance')).toBeTruthy();
    expect(screen.queryByText('Section')).toBeNull();
  });
});

describe('the saved list', () => {
  it('lists a story saved from such a page', async () => {
    await toggleSaved(removed({ category: 'none' }));
    await toggleSaved(article('a2'));
    await render(<SavedScreen />);
    expect(await screen.findByText('Headline a1')).toBeTruthy();
    expect(screen.getByText(/^NPR Politics · /)).toBeTruthy();
    expect(screen.getByText(/^Decisions · NPR Politics · /)).toBeTruthy();
  });
});

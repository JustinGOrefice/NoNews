/**
 * The story page's Share button (#255): the system share sheet with the headline, a line saying
 * AI wrote it, and the source's link, for published stories with a source page. Shares are never
 * sent to NoNews.
 */
import { fireEvent, render, screen } from '@testing-library/react-native';
import { Share } from 'react-native';

import ArticleScreen from '@/app/article/[id]';
import type { Article } from '@/lib/api';

import { article } from './article';

jest.mock('expo-router', () => ({
  useLocalSearchParams: () => ({ id: 'a1' }),
  Link: ({ children }: { children: React.ReactNode }) => children,
}));
jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

let share: jest.SpyInstance;
let fetchMock: jest.Mock;

beforeEach(() => {
  share = jest
    .spyOn(Share, 'share')
    .mockResolvedValue({ action: Share.sharedAction, activityType: undefined });
});
afterEach(() => jest.restoreAllMocks());

/** Render the story page as the API serves this story. */
async function open(story: Article) {
  fetchMock = jest.fn(async () => ({ ok: true, status: 200, json: async () => story }));
  globalThis.fetch = fetchMock as unknown as typeof fetch;
  await render(<ArticleScreen />);
  await screen.findByText(story.headline);
}

it('shares the headline, the AI line and the link, and tells NoNews nothing', async () => {
  await open(article('a1', { headline: 'Council adopts budget', url: 'https://src.example/a1' }));
  const calls = fetchMock.mock.calls.length; // loading the story
  await fireEvent.press(screen.getByLabelText('Share this story'));
  expect(share).toHaveBeenCalledWith(
    {
      message:
        'Council adopts budget (via NoNews)\nHeadline written by AI. Read the original: https://src.example/a1',
      title: 'Council adopts budget',
    },
    expect.anything()
  );
  expect(fetchMock).toHaveBeenCalledTimes(calls);
});

it('says so when the share sheet fails', async () => {
  share.mockRejectedValueOnce(new Error('no share module'));
  await open(article('a1'));
  await fireEvent.press(screen.getByLabelText('Share this story'));
  expect(await screen.findByText('Couldn’t share this story')).toBeTruthy();
});

it('offers no share for a story that has left NoNews', async () => {
  await open(article('a1', { state: 'retracted', corrections: [] }));
  expect(screen.queryByLabelText('Share this story')).toBeNull();
});

it('offers no share for a final score, which has no source page', async () => {
  await open(article('a1', { source: { id: 'nba', name: 'BALLDONTLIE', kind: 'results' } }));
  expect(screen.queryByLabelText('Share this story')).toBeNull();
});

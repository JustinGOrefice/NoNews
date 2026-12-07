/**
 * A section shows the feed kept on the device when the server can't be reached, and says how
 * old it is. A story page draws the feed's copy at once, then the story itself (#108).
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { render, screen } from '@testing-library/react-native';

import ArticleScreen from '@/app/article/[id]';
import { FeedScreen } from '@/components/feed-screen';
import type { Article } from '@/lib/api';
import { keptFeedKey, remember } from '@/lib/kept-feeds';

import { article } from './article';

let mockId = '';
jest.mock('expo-router', () => ({
  useLocalSearchParams: () => ({ id: mockId }),
  Link: ({ children }: { children: React.ReactNode }) => children,
}));
jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

const HOUR = 3600 * 1000;
const offline = () => {
  globalThis.fetch = jest.fn(async () => {
    throw new TypeError('Network request failed');
  }) as unknown as typeof fetch;
};

describe('a section with a kept feed', () => {
  it('shows its stories offline, and when they’re from', async () => {
    offline();
    await AsyncStorage.setItem(
      keptFeedKey('good_news'),
      JSON.stringify({
        region: null,
        at: Date.now() - 2 * HOUR,
        since: new Date(Date.now() - 72 * HOUR).toISOString(),
        recent: [article('kept1', { category: 'good_news', headline: 'A kept story' })],
        results: [],
      })
    );
    await render(<FeedScreen category="good_news" />);
    expect(await screen.findByText('These stories are from 2 hours ago.')).toBeTruthy();
    expect(screen.getByText('A kept story')).toBeTruthy();
    expect(screen.getByText('Couldn’t reach the NoNews server.')).toBeTruthy();
    expect(screen.getByText('Try again')).toBeTruthy();
    expect(screen.queryByText('Check your connection and try again.')).toBeNull();
  });
});

describe('a story page opened from a feed', () => {
  /** The API's answer for the story, when the test lets it through. */
  function serve() {
    let send!: (story: Article) => void;
    globalThis.fetch = jest.fn(
      () =>
        new Promise((resolve) => {
          send = (story) => resolve({ ok: true, status: 200, json: async () => story });
        })
    ) as unknown as typeof fetch;
    return (story: Article) => send(story);
  }

  it('draws the feed’s copy at once, then the story with its state', async () => {
    mockId = 'f1';
    remember([article('f1', { headline: 'From the feed' })]);
    const send = serve();
    await render(<ArticleScreen />);
    expect(screen.getByText('From the feed')).toBeTruthy(); // no spinner first
    send(article('f1', { headline: 'From the feed', state: 'retracted', corrections: [] }));
    expect(await screen.findByText(/^Retracted\./)).toBeTruthy();
  });

  it('keeps the feed’s copy when the story can’t be loaded, and says so', async () => {
    mockId = 'f2';
    remember([article('f2', { headline: 'Also from the feed' })]);
    offline();
    await render(<ArticleScreen />);
    expect(
      await screen.findByText(
        'Showing the copy from your feed; the latest version couldn’t be loaded.'
      )
    ).toBeTruthy();
    expect(screen.getByText('Also from the feed')).toBeTruthy();
  });
});

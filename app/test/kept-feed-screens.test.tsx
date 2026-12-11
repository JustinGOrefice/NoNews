/**
 * A section shows the feed kept on the device when the server can't be reached, and says how
 * old it is. A story page draws the feed's copy at once, then the story itself (#108).
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { act, fireEvent, render, screen } from '@testing-library/react-native';
import { AppState, type AppStateStatus } from 'react-native';

import ArticleScreen from '@/app/article/[id]';
import { FeedScreen } from '@/components/feed-screen';
import type { Article } from '@/lib/api';
import { keptFeedKey, remember } from '@/lib/kept-feeds';

import { article } from './article';

let mockId = '';
jest.mock('expo-router', () => ({
  useLocalSearchParams: () => ({ id: mockId }),
  Link: ({ children }: { children: React.ReactNode }) => children,
  useFocusEffect: () => {},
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

describe('a section whose reload in the background fails (#169)', () => {
  it('gives the stories’ age as of each failure', async () => {
    const changes: ((state: AppStateStatus) => void)[] = [];
    jest.spyOn(AppState, 'addEventListener').mockImplementation((_type, handler) => {
      changes.push(handler);
      return { remove: () => {} };
    });
    const start = Date.now();
    offline();
    await AsyncStorage.setItem(
      keptFeedKey('decisions'),
      JSON.stringify({
        region: null,
        at: start - 2 * HOUR,
        since: new Date(start - 72 * HOUR).toISOString(),
        recent: [article('kept2', { category: 'decisions', headline: 'Kept a while' })],
        results: [],
      })
    );
    await render(<FeedScreen category="decisions" />);
    expect(await screen.findByText('These stories are from 2 hours ago.')).toBeTruthy();
    const comeBackAfter = async (hours: number) => {
      jest.spyOn(Date, 'now').mockReturnValue(start + hours * HOUR);
      await act(async () => changes.forEach((change) => change('active')));
    };
    await comeBackAfter(1); // fails: 3 hours old now
    expect(await screen.findByText('These stories are from 3 hours ago.')).toBeTruthy();
    await comeBackAfter(25); // overnight, fails again
    expect(await screen.findByText('These stories are from 27 hours ago.')).toBeTruthy();
    jest.restoreAllMocks();
    await AsyncStorage.removeItem(keptFeedKey('decisions'));
  });
});

describe('a section with nothing kept', () => {
  it('shows the error, then a spinner rather than the error while trying again', async () => {
    offline();
    await render(<FeedScreen category="deep_dives" />);
    expect(await screen.findByText('Check your connection and try again.')).toBeTruthy();
    globalThis.fetch = jest.fn(() => new Promise(() => {})) as unknown as typeof fetch; // pending
    await fireEvent.press(screen.getByText('Try again'));
    expect(screen.queryByText('Check your connection and try again.')).toBeNull();
    expect(screen.queryByText('Couldn’t reach the NoNews server.')).toBeNull();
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

  it('drops the feed’s copy when the story is no longer in NoNews', async () => {
    mockId = 'f3';
    remember([article('f3', { headline: 'Pulled since' })]);
    globalThis.fetch = jest.fn(async () => ({
      ok: false,
      status: 404,
      json: async () => ({ detail: 'article not found' }),
    })) as unknown as typeof fetch;
    await render(<ArticleScreen />);
    expect(await screen.findByText('This story is no longer in NoNews.')).toBeTruthy();
    expect(screen.queryByText('Pulled since')).toBeNull();
  });
});

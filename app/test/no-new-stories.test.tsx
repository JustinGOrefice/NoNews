/**
 * A section says when no section has had a new story in days, not only "You're caught up",
 * so a reader can tell a stalled NoNews from a quiet day (#270).
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { render, screen } from '@testing-library/react-native';

import { FeedScreen } from '@/components/feed-screen';
import { keptFeedKey } from '@/lib/kept-feeds';

import { article } from './article';

jest.mock('expo-router', () => ({
  Link: ({ children }: { children: React.ReactNode }) => children,
  useFocusEffect: () => {},
}));
jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

const HOUR = 3600 * 1000;
const NO_NEW = /^No new stories since \S+( \d+)?\.$/;
const EVERY_SECTION = 'That’s in every section, not only this one.';
const FILTER = 'NoNews only shows stories that pass its filter.';
const QUIET = `${FILTER} Quiet days are a feature.`;
const ago = (hours: number) => new Date(Date.now() - hours * HOUR).toISOString();

/**
 * The server answers with one recent story (none when `headline` is null) and, if given, the
 * newest story in any section.
 */
function serve(newest?: string | null, headline: string | null = 'A story') {
  const page = {
    items:
      headline === null
        ? []
        : [article('s1', { category: 'good_news', headline, published_at: ago(1) })],
    next_cursor: null,
    ...(newest === undefined ? {} : { newest_story_at: newest }),
  };
  globalThis.fetch = jest.fn(async () => ({
    ok: true,
    status: 200,
    json: async () => page,
  })) as unknown as typeof fetch;
}

describe('a section when no story has come in for days', () => {
  it('says since when, above the stories, and still that the reader is caught up', async () => {
    serve(ago(3 * 24));
    await render(<FeedScreen category="good_news" />);
    expect(await screen.findByText(NO_NEW)).toBeTruthy();
    expect(screen.getByText(EVERY_SECTION)).toBeTruthy();
    expect(screen.getByText('A story')).toBeTruthy();
    expect(screen.getByText('You’re caught up.')).toBeTruthy();
  });

  it('says it offline too, from the feed kept on the device', async () => {
    globalThis.fetch = jest.fn(async () => {
      throw new TypeError('Network request failed');
    }) as unknown as typeof fetch;
    await AsyncStorage.setItem(
      keptFeedKey('deep_dives'),
      JSON.stringify({
        region: null,
        at: Date.now() - 2 * HOUR,
        since: ago(72),
        recent: [article('kept', { category: 'deep_dives', headline: 'A kept story' })],
        results: [],
        newest: ago(4 * 24),
      })
    );
    await render(<FeedScreen category="deep_dives" />);
    expect(await screen.findByText('These stories are from 2 hours ago.')).toBeTruthy();
    expect(screen.getByText(NO_NEW)).toBeTruthy();
  });

  it('does not claim a stall because a later load failed', async () => {
    // Kept 20 hours ago, when the newest story was 1.5 days old: no line then. Offline now,
    // the newest story is over 2 days old, but only the device knows nothing newer.
    globalThis.fetch = jest.fn(async () => {
      throw new TypeError('Network request failed');
    }) as unknown as typeof fetch;
    await AsyncStorage.setItem(
      keptFeedKey('decisions'),
      JSON.stringify({
        region: null,
        at: Date.now() - 20 * HOUR,
        since: ago(92),
        recent: [article('kept2', { category: 'decisions', headline: 'An older kept story' })],
        results: [],
        newest: ago(20 + 36),
      })
    );
    await render(<FeedScreen category="decisions" />);
    expect(await screen.findByText('An older kept story')).toBeTruthy();
    expect(screen.queryByText(NO_NEW)).toBeNull();
  });
});

describe('a section that says nothing more', () => {
  it.each([
    ['a story came in within two days', ago(30)],
    ['there are no stories at all', null],
    ['the API is from before #270', undefined],
  ])('when %s', async (when, newest) => {
    // Each its own story: the server's answer, not the feed the case before kept.
    serve(newest, `A story, when ${when}`);
    await render(<FeedScreen category="sports" />);
    expect(await screen.findByText(`A story, when ${when}`)).toBeTruthy();
    expect(screen.getByText('You’re caught up.')).toBeTruthy();
    expect(screen.queryByText(NO_NEW)).toBeNull();
    expect(screen.queryByText(EVERY_SECTION)).toBeNull();
  });
});

describe('an empty section', () => {
  it('does not call it a quiet day under the no-new-stories line (#276)', async () => {
    // Waits for the server's empty answer, not the feed a case before kept.
    serve(ago(3 * 24), null);
    await render(<FeedScreen category="good_news" />);
    expect(await screen.findByText('Nothing new in the last 14 days.')).toBeTruthy();
    expect(screen.getByText(NO_NEW)).toBeTruthy();
    expect(screen.getByText(FILTER)).toBeTruthy();
    expect(screen.queryByText(QUIET)).toBeNull();
  });

  it('says quiet days are a feature when stories came in elsewhere', async () => {
    serve(ago(30), null);
    await render(<FeedScreen category="deep_dives" />);
    expect(await screen.findByText(QUIET)).toBeTruthy();
    expect(screen.queryByText(NO_NEW)).toBeNull();
  });

  it('says why Sports is empty, not that it is a quiet day (#404)', async () => {
    serve(ago(30), null);
    await render(<FeedScreen category="sports" />);
    expect(await screen.findByText(/^No sports news outlet/)).toBeTruthy();
    expect(screen.getByText(/Follow a team in Your interests/)).toBeTruthy();
    expect(screen.queryByText(QUIET)).toBeNull();
  });
});

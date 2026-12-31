/**
 * NoNews's AI writes every story's headline and summary, so wherever they're shown they say so,
 * beside the source's name: on a card, a story page and the Saved list. A final score is written
 * from the game data, not by AI, and says nothing of the kind.
 */
import { act, render, screen } from '@testing-library/react-native';

import ArticleScreen from '@/app/article/[id]';
import SavedScreen from '@/app/saved';
import { ArticleCard } from '@/components/article-card';
import type { Article } from '@/lib/api';
import { removeSaved, toggleSaved } from '@/lib/saved';

import { article } from './article';

jest.mock('expo-router', () => ({
  useLocalSearchParams: () => ({ id: 'a1' }),
  Link: ({ children }: { children: React.ReactNode }) => children,
}));
jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

const LABEL = /· Summary by AI$/;

const story = article('a1', { headline: 'Council adopts budget' });
const score = article('a1', {
  category: 'sports',
  headline: 'Boston Celtics beat New York Knicks 112-104',
  source: { id: 'playoffs-nba', name: 'NBA playoffs', kind: 'results', league: 'nba' },
});

/** Render the story page as the API serves this story. */
async function open(shown: Article) {
  globalThis.fetch = jest.fn(async () => ({
    ok: true,
    status: 200,
    json: async () => shown,
  })) as unknown as typeof fetch;
  await render(<ArticleScreen />);
  await screen.findByText(shown.headline);
}

describe('a story’s card', () => {
  it('says the summary is by AI, after the source and date', async () => {
    await render(<ArticleCard article={story} />);
    await act(async () => {});
    expect(screen.getByText(/^NPR Politics · .* · Summary by AI$/)).toBeTruthy();
  });

  it('leaves a final score’s card unlabelled', async () => {
    await render(<ArticleCard article={score} />);
    await act(async () => {});
    expect(screen.queryByText(LABEL)).toBeNull();
  });
});

describe('a story’s page', () => {
  it('says so beside the source, and that AI can get facts wrong', async () => {
    await open(story);
    expect(screen.getByText(LABEL)).toBeTruthy();
    expect(
      screen.getByText(/AI can get facts wrong, so check the original before relying on it\.$/)
    ).toBeTruthy();
  });

  it('leaves a final score’s page unlabelled', async () => {
    await open(score);
    expect(screen.queryByText(LABEL)).toBeNull();
    expect(screen.queryByText(/written by AI/)).toBeNull();
  });
});

describe('the saved list', () => {
  afterEach(() => removeSaved('a1')); // Saved is kept between tests

  it('says the summary is by AI', async () => {
    await toggleSaved(story);
    await render(<SavedScreen />);
    expect(await screen.findByText('Council adopts budget')).toBeTruthy();
    expect(screen.getByText(/^Decisions · NPR Politics · .* · Summary by AI$/)).toBeTruthy();
  });

  it('leaves a saved final score unlabelled', async () => {
    await toggleSaved(score);
    await render(<SavedScreen />);
    expect(await screen.findByText(score.headline)).toBeTruthy();
    expect(screen.queryByText(LABEL)).toBeNull();
  });
});

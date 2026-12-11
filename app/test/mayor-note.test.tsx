/**
 * A city decision is published at the council's vote. Where the mayor can still veto it, its card
 * and its page say it's waiting for the mayor, until the mayor's time has passed (#273).
 */
import { act, render, screen } from '@testing-library/react-native';

import ArticleScreen from '@/app/article/[id]';
import { ArticleCard } from '@/components/article-card';
import { type Article, MAYOR_NOTE } from '@/lib/api';

import { article } from './article';

jest.mock('expo-router', () => ({
  useLocalSearchParams: () => ({ id: 'a1' }),
  Link: ({ children }: { children: React.ReactNode }) => children,
}));
jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

const STILL_WAITING = '2999-01-01';
const TIME_PASSED = '2000-01-01';
const ON_CARD = /· Waiting for the mayor$/;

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

describe('a story’s card', () => {
  it('says the decision is waiting for the mayor', async () => {
    await render(<ArticleCard article={article('a1', { mayor_until: STILL_WAITING })} />);
    await act(async () => {});
    expect(screen.getByText(ON_CARD)).toBeTruthy();
  });

  it.each([
    ['once the mayor’s time has passed', { mayor_until: TIME_PASSED }],
    ['for a decision no mayor can veto', { mayor_until: null }],
    ['for a story kept before the note existed', {}],
  ])('says nothing %s', async (_when, extra) => {
    await render(<ArticleCard article={article('a1', extra)} />);
    await act(async () => {});
    expect(screen.queryByText(ON_CARD)).toBeNull();
  });
});

describe('a story’s page', () => {
  it('carries the note above the summary', async () => {
    await open(article('a1', { state: 'published', mayor_until: STILL_WAITING }));
    expect(screen.getByText(MAYOR_NOTE.title)).toBeTruthy();
    expect(screen.getByText(MAYOR_NOTE.text)).toBeTruthy();
  });

  it('drops the note once the mayor’s time has passed', async () => {
    await open(article('a1', { state: 'published', mayor_until: TIME_PASSED }));
    expect(screen.queryByText(MAYOR_NOTE.title)).toBeNull();
  });

  it('has no note on a story the mayor vetoed', async () => {
    await open(article('a1', { state: 'retracted', mayor_until: STILL_WAITING, corrections: [] }));
    expect(screen.queryByText(MAYOR_NOTE.title)).toBeNull();
    expect(screen.getByText(/^Retracted\./)).toBeTruthy();
  });
});

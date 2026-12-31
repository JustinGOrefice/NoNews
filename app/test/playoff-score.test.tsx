/**
 * A playoff score is shown to every reader, so its story page doesn't say it's there because
 * the reader follows one of the teams (#404).
 */
import { fireEvent, render, screen } from '@testing-library/react-native';

import ArticleScreen from '@/app/article/[id]';
import { WhyHere } from '@/components/why-here';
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

const score = (postseason: boolean) =>
  article('a1', {
    category: 'sports',
    headline: 'Boston Celtics beat New York Knicks 112-104',
    source: {
      id: 'playoffs-nba',
      name: 'NBA playoffs',
      kind: 'results',
      league: 'nba',
      postseason,
    },
  });

const knockout = article('a1', {
  category: 'sports',
  headline: 'Arsenal beat Bayern Munich 4-2 on aggregate',
  source: {
    id: 'playoffs-champions-league',
    name: 'Champions League knockout rounds',
    kind: 'results',
    league: 'champions-league',
    postseason: true,
  },
});

const collegePlayoff = article('a1', {
  category: 'sports',
  headline: 'Ohio State beat Oregon 41-21 in a College Football Playoff quarterfinal',
  source: {
    id: 'playoffs-college-football',
    name: 'College Football Playoff',
    kind: 'results',
    league: 'college-football',
    postseason: true,
  },
});

const madness = article('a1', {
  category: 'sports',
  headline: 'UConn beat Duke 73-72 to reach the Final Four of the men’s NCAA tournament',
  source: {
    id: 'playoffs-college-basketball',
    name: 'NCAA men’s basketball tournament',
    kind: 'results',
    league: 'college-basketball',
    postseason: true,
  },
});

async function open(story: Article) {
  globalThis.fetch = jest.fn(async () => ({
    ok: true,
    status: 200,
    json: async () => story,
  })) as unknown as typeof fetch;
  await render(<ArticleScreen />);
  await screen.findByText(story.headline);
}

it('says a playoff score is shown to every reader', async () => {
  await open(score(true));
  expect(screen.getByText(/^A playoff final score, shown to every reader\./)).toBeTruthy();
  expect(screen.queryByText(/because you follow one of the teams/)).toBeNull();
});

it('still says a regular-season score is there for a followed team', async () => {
  await open(score(false));
  expect(screen.getByText(/^A final score, shown because you follow/)).toBeTruthy();
});

it('“Why is this here?” says a playoff score is for every reader', async () => {
  await render(<WhyHere article={score(true)} />);
  await fireEvent.press(screen.getByRole('button', { name: /Why is this here/ }));
  expect(screen.getByText(/^A playoff final score\. NoNews shows these to every/)).toBeTruthy();
  expect(screen.queryByText(/only to readers who follow one of the teams/)).toBeNull();
});

it('says a Champions League knockout score is for every reader, with its service’s credit', async () => {
  await open(knockout);
  expect(screen.getByText(/^A knockout final score, shown to every reader\./)).toBeTruthy();
  expect(
    screen.getAllByText(/Football data provided by the Football-Data\.org API/).length
  ).toBeGreaterThan(0);
});

it('says a College Football Playoff score is for every reader, with its service’s credit (#461)', async () => {
  await open(collegePlayoff);
  expect(
    screen.getByText(/^A playoff final score, shown to every reader\..*CollegeFootballData\.com\.$/)
  ).toBeTruthy();
});

it('“Why is this here?” gives the policy’s reason for a knockout score', async () => {
  await render(<WhyHere article={knockout} />);
  await fireEvent.press(screen.getByRole('button', { name: /Why is this here/ }));
  expect(screen.getByText(/counts international competitions as significant/)).toBeTruthy();
});

it('says a men’s NCAA tournament score is for every reader, with its service’s credit (#464)', async () => {
  await open(madness);
  expect(
    screen.getByText(
      /^A tournament final score, shown to every reader\..*CollegeBasketballData\.com\.$/
    )
  ).toBeTruthy();
});

it('“Why is this here?” says which of the tournament’s rounds are shown (#464)', async () => {
  await render(<WhyHere article={madness} />);
  await fireEvent.press(screen.getByRole('button', { name: /Why is this here/ }));
  expect(screen.getByText(/^A final score from the last four rounds of the men’s/)).toBeTruthy();
  expect(screen.getByText(/It leaves out the earlier rounds/)).toBeTruthy();
});

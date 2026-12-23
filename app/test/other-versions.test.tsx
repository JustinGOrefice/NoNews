/**
 * Two articles on one story from the same outlet aren't two outlets reporting it (#382). The card
 * counts other outlets only, and the story page lists the outlet's own articles apart.
 */
import { act, render, screen } from '@testing-library/react-native';

import ArticleScreen from '@/app/article/[id]';
import { ArticleCard } from '@/components/article-card';
import type { Article, OtherVersion, Source } from '@/lib/api';

import { article } from './article';

jest.mock('expo-router', () => ({
  useLocalSearchParams: () => ({ id: 'a1' }),
  Link: ({ children }: { children: React.ReactNode }) => children,
}));
jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

const source = (name: string, outlet?: string): Source => ({
  id: name,
  name,
  kind: 'public_broadcaster',
  outlet,
});
const SPORT = source('BBC Sport', 'BBC');
const WORLD = source('BBC News - World', 'BBC');
const NPR_POLITICS = source('NPR Politics', 'NPR');
const NPR_HEALTH = source('NPR Health', 'NPR');
const PBS = source('PBS NewsHour - Politics', 'PBS NewsHour - Politics');

/** A story led by `lead`, with a version from each of the others. */
const story = (lead: Source, ...others: Source[]): Article =>
  article('a1', {
    source: lead,
    also: others.map((s, i): OtherVersion => ({
      id: `v${i}`,
      source_id: s.id,
      source: s,
      url: `https://example.org/v${i}`,
      published_at: '2026-12-03T12:00:00Z',
      headline: `Version ${i}`,
    })),
  });

/** The page's text from top to bottom: headings, and the versions under them. */
async function versionsOnPage(shown: Article): Promise<string[]> {
  globalThis.fetch = jest.fn(async () => ({
    ok: true,
    status: 200,
    json: async () => shown,
  })) as unknown as typeof fetch;
  await render(<ArticleScreen />);
  await screen.findByText(shown.headline);
  return screen
    .queryAllByText(/^(Also reported by|More from .*|Version \d)$/)
    .map((e) => [e.props.children].flat().join(''));
}

describe('a story’s card', () => {
  it.each([
    ['other outlets', story(SPORT, NPR_POLITICS, PBS), /^BBC Sport \+ 2 more · /],
    [
      'an outlet with two versions once',
      story(PBS, NPR_POLITICS, NPR_HEALTH),
      /Politics \+ 1 more/,
    ],
    ['no version from its own outlet', story(SPORT, SPORT, WORLD, PBS), /^BBC Sport \+ 1 more · /],
    ['nothing when they’re all its own outlet’s', story(SPORT, SPORT, WORLD), /^BBC Sport · /],
    // Kept on the device, or from a server, before outlets: by name, the best there is.
    [
      'by source name without outlets',
      story(source('BBC Sport'), source('BBC Sport'), source('NPR Sports')),
      /^BBC Sport \+ 1 more · /,
    ],
  ])('counts %s', async (_what, shown, line) => {
    await render(<ArticleCard article={shown} />);
    await act(async () => {});
    expect(screen.getByText(line)).toBeTruthy();
  });
});

describe('a story’s page', () => {
  it('lists other outlets’ versions, then more from its own', async () => {
    expect(await versionsOnPage(story(SPORT, WORLD, NPR_POLITICS, SPORT))).toEqual([
      'Also reported by',
      'Version 1',
      'More from BBC',
      'Version 0',
      'Version 2',
    ]);
  });

  it('has no heading without versions under it', async () => {
    expect(await versionsOnPage(story(SPORT, WORLD))).toEqual(['More from BBC', 'Version 0']);
    await screen.unmount();
    expect(await versionsOnPage(story(SPORT, PBS))).toEqual(['Also reported by', 'Version 0']);
    await screen.unmount();
    expect(await versionsOnPage(story(SPORT))).toEqual([]);
  });

  it('names the source when the story has no outlet', async () => {
    const kept = story(source('BBC Sport'), source('BBC Sport'));
    expect(await versionsOnPage(kept)).toEqual(['More from BBC Sport', 'Version 0']);
  });
});

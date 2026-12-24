/**
 * Sharing a story (#255): the headline, a line saying AI wrote it, and the source's link, and
 * nothing sent to NoNews.
 */
import { Share } from 'react-native';

import { canShare, shareMessage, shareOnPhone, shareOnWeb, shareStory } from '@/lib/share';

import { article } from '../../test/article';

const story = article('s1', {
  headline: 'Ohio enacts statewide ban',
  url: 'https://src.example/s1',
});
const TEXT = 'Ohio enacts statewide ban (via NoNews)\nHeadline written by AI.';
const MESSAGE = `${TEXT} Read the original: https://src.example/s1`;

let share: jest.SpyInstance;
const fetchMock = jest.fn();

beforeEach(() => {
  share = jest
    .spyOn(Share, 'share')
    .mockResolvedValue({ action: Share.sharedAction, activityType: undefined });
  fetchMock.mockClear();
  globalThis.fetch = fetchMock as unknown as typeof fetch;
});
afterEach(() => {
  jest.restoreAllMocks();
  // Shares are never counted: nothing goes to the server.
  expect(fetchMock).not.toHaveBeenCalled();
});

/** A browser's navigator with only what a test gives it. */
const browser = (parts: Partial<Navigator>) => parts as Navigator;

it('shares the neutral headline and the source’s link', () => {
  expect(shareMessage(story)).toBe(MESSAGE);
});

it('says the headline was written by AI, on its own line', () => {
  expect(shareMessage(story).split('\n')[1]).toBe(
    'Headline written by AI. Read the original: https://src.example/s1'
  );
});

it('shares only published stories with a source page', () => {
  expect(canShare(story)).toBe(true);
  const score = article('r1', { source: { id: 'nba', name: 'BALLDONTLIE', kind: 'results' } });
  expect(canShare(score)).toBe(false);
  expect(canShare(article('s2', { url: '' }))).toBe(false);
  expect(canShare(article('s3', { state: 'retracted' }))).toBe(false);
  expect(canShare(article('s4', { state: 'updating' }))).toBe(false);
  expect(canShare(article('s5', { state: 'published' }))).toBe(true);
});

describe('on a phone', () => {
  it('opens the share sheet with the message', async () => {
    expect(await shareStory(story)).toBe('shared'); // Jest runs as iOS
    expect(share).toHaveBeenCalledWith(
      { message: MESSAGE, title: story.headline },
      expect.objectContaining({ subject: story.headline })
    );
  });

  it('tells a closed sheet and a failure apart', async () => {
    share.mockResolvedValueOnce({ action: Share.dismissedAction, activityType: undefined });
    expect(await shareOnPhone(story)).toBe('dismissed');
    share.mockRejectedValueOnce(new Error('no share module'));
    expect(await shareOnPhone(story)).toBe('failed');
  });
});

describe('on the web', () => {
  it('uses the Web Share API where the browser has it', async () => {
    const webShare = jest.fn(async () => {});
    const writeText = jest.fn(async () => {});
    expect(
      await shareOnWeb(story, browser({ share: webShare, clipboard: { writeText } as never }))
    ).toBe('shared');
    expect(webShare).toHaveBeenCalledWith({
      title: story.headline,
      text: TEXT,
      url: 'https://src.example/s1',
    });
    expect(writeText).not.toHaveBeenCalled();
    expect(share).not.toHaveBeenCalled();
  });

  it('does nothing more when the reader closes the sheet', async () => {
    const abort = Object.assign(new Error('Share canceled'), { name: 'AbortError' });
    const writeText = jest.fn(async () => {});
    const nav = browser({
      share: jest.fn(async () => Promise.reject(abort)),
      clipboard: { writeText } as never,
    });
    expect(await shareOnWeb(story, nav)).toBe('dismissed');
    expect(writeText).not.toHaveBeenCalled();
  });

  it('copies the message when the browser can’t share, or refuses to', async () => {
    const writeText = jest.fn(async () => {});
    expect(await shareOnWeb(story, browser({ clipboard: { writeText } as never }))).toBe('copied');
    expect(writeText).toHaveBeenCalledWith(MESSAGE);

    const refused = Object.assign(new Error('not allowed'), { name: 'NotAllowedError' });
    const nav = browser({
      share: jest.fn(async () => Promise.reject(refused)),
      clipboard: { writeText } as never,
    });
    expect(await shareOnWeb(story, nav)).toBe('copied');
    expect(writeText).toHaveBeenCalledTimes(2);
  });

  it('says so when it can neither share nor copy', async () => {
    expect(await shareOnWeb(story, browser({}))).toBe('failed');
    const writeText = jest.fn(async () => Promise.reject(new Error('denied')));
    expect(await shareOnWeb(story, browser({ clipboard: { writeText } as never }))).toBe('failed');
  });
});

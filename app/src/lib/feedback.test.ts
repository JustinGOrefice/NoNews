import { act, renderHook, waitFor } from '@testing-library/react-native';

import { fresh } from '../../test/fresh';

const KEY = 'nonews.feedback.v1';
const DAY = 24 * 3600 * 1000;
const load = () => fresh(() => require('./feedback') as typeof import('./feedback'));

afterEach(() => jest.useRealTimers());

describe('feedback answers', () => {
  it('asks about a section at most once a week', async () => {
    jest.useFakeTimers({ now: new Date('2026-12-04T12:00:00Z') });
    const { mod } = load();
    const state = { stories: {}, sections: {} };
    expect(mod.shouldAskSection(state, 'sports')).toBe(true);
    await mod.rememberSection('sports');
    const answered = { stories: {}, sections: { sports: new Date().toISOString() } };
    expect(mod.shouldAskSection(answered, 'sports')).toBe(false);
    expect(mod.shouldAskSection(answered, 'decisions')).toBe(true);
    jest.setSystemTime(Date.now() + mod.SECTION_ASK_DAYS * DAY);
    expect(mod.shouldAskSection(answered, 'sports')).toBe(true);
  });

  it('remembers story answers and forgets ones too old to matter', async () => {
    jest.useFakeTimers({ now: new Date('2026-12-04T12:00:00Z') });
    const { mod, storage } = load();
    await storage.setItem(
      KEY,
      JSON.stringify({
        stories: {
          old: { answer: 'useful', at: '2026-09-01T00:00:00Z' },
          recent: { answer: 'not_for_me', at: '2026-12-01T00:00:00Z' },
        },
        sections: {},
      })
    );
    expect(mod.feedbackReady()).toBe(false); // nothing asked before the answers are read
    const { result } = await renderHook(() => mod.useFeedback());
    await waitFor(() => expect(mod.feedbackReady()).toBe(true));
    expect(Object.keys(result.current.stories)).toEqual(['old', 'recent']);
    await act(() => mod.rememberStory('new', 'useful'));
    expect(Object.keys(result.current.stories)).toEqual(['recent', 'new']);
    const stored = JSON.parse((await storage.getItem(KEY))!);
    expect(stored.stories.new).toEqual({ answer: 'useful', at: '2026-12-04T12:00:00.000Z' });
  });

  it('is ready, with nothing remembered, when the stored answers are unreadable', async () => {
    const { mod, storage } = load();
    await storage.setItem(KEY, '{');
    const { result } = await renderHook(() => mod.useFeedback());
    await waitFor(() => expect(mod.feedbackReady()).toBe(true));
    expect(result.current).toEqual({ stories: {}, sections: {} });
  });
});

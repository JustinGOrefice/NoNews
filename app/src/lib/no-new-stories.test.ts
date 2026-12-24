import { noNewStories, QUIET_FOR_MS, sinceDay } from './no-new-stories';

// Thursday, December 10, 2026, mid-afternoon wherever the tests run.
const NOW = new Date(2026, 11, 10, 15, 0).getTime();
const local = (day: number, hour = 9, month = 11, year = 2026) =>
  new Date(year, month, day, hour).toISOString();

describe('noNewStories (#270)', () => {
  it('says nothing while a story came in within two days', () => {
    expect(noNewStories(new Date(NOW - 3600 * 1000).toISOString(), NOW)).toBeNull();
    expect(noNewStories(new Date(NOW - QUIET_FOR_MS).toISOString(), NOW)).toBeNull();
  });

  it('says since when there has been none for longer', () => {
    expect(noNewStories(new Date(NOW - QUIET_FOR_MS - 60_000).toISOString(), NOW)).toBe(
      'No new stories since Tuesday.'
    );
  });

  it('names the day the server gives, not the time’s own (#380)', () => {
    // 7 December's Federal Register: midnight in Washington, still the 6th further west.
    expect(noNewStories('2026-12-07T05:00:00+00:00', NOW, '2026-12-07')).toBe(
      'No new stories since Monday.'
    );
  });

  it('says nothing when the server didn’t say, or said nonsense', () => {
    expect(noNewStories(null, NOW)).toBeNull();
    expect(noNewStories('', NOW)).toBeNull();
    expect(noNewStories('not a time', NOW)).toBeNull();
  });

  it('says nothing of a story dated after now', () => {
    expect(noNewStories(new Date(NOW + 5 * QUIET_FOR_MS).toISOString(), NOW)).toBeNull();
  });
});

describe('sinceDay', () => {
  it('names the weekday within the last week', () => {
    expect(sinceDay(local(8), NOW)).toBe('Tuesday');
    expect(sinceDay(local(4, 23), NOW)).toBe('Friday'); // six days before
  });

  it('gives the date a week or more before, so a weekday isn’t taken for this week’s', () => {
    expect(sinceDay(local(3), NOW)).toMatch(/^(Dec 3|3 Dec)$/);
    expect(sinceDay(local(20, 9, 10), NOW)).toMatch(/^(Nov 20|20 Nov)$/);
  });

  it('adds the year when it was another year', () => {
    expect(sinceDay(local(28, 9, 11, 2025), NOW)).toMatch(/Dec 28, 2025|28 Dec 2025/);
  });

  it('names a plain date’s own day, in any time zone (#380)', () => {
    // The day the server names for a law: Tuesday, December 8.
    expect(sinceDay('2026-12-08', NOW)).toBe('Tuesday');
    expect(sinceDay('2026-12-03', NOW)).toMatch(/^(Dec 3|3 Dec)$/);
  });

  it('reads midnight UTC as a time like any other (#428)', () => {
    const midnight = '2026-12-08T00:00:00+00:00';
    expect(sinceDay(midnight, NOW)).toBe(
      new Date(midnight).toLocaleDateString(undefined, { weekday: 'long' })
    );
  });
});

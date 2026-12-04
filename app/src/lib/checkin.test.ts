import { fresh } from '../../test/fresh';

const KEY = 'nonews.checkin.v1';

function load(send = jest.fn<Promise<void>, [boolean]>(async () => {})) {
  const loaded = fresh(() => {
    jest.doMock('@/lib/api', () => ({ sendCheckin: send }));
    return require('./checkin') as typeof import('./checkin');
  });
  return { ...loaded, send };
}

describe('weekStart', () => {
  it('is the Monday (UTC) that starts the week', () => {
    const { mod } = load();
    expect(mod.weekStart(new Date('2026-12-04T12:00:00Z'))).toBe('2026-11-30'); // Friday
    expect(mod.weekStart(new Date('2026-11-30T00:00:00Z'))).toBe('2026-11-30'); // Monday
    expect(mod.weekStart(new Date('2026-12-06T23:59:59Z'))).toBe('2026-11-30'); // Sunday
    expect(mod.weekStart(new Date('2027-01-01T08:00:00Z'))).toBe('2026-12-28'); // across a year
  });
});

describe('checkIn', () => {
  it('sends once a week, saying whether the reader came back from last week', async () => {
    const { mod, storage, send } = load();
    await mod.checkIn(new Date('2026-12-04T12:00:00Z'));
    expect(send).toHaveBeenLastCalledWith(false); // first week
    await mod.checkIn(new Date('2026-12-05T12:00:00Z'));
    expect(send).toHaveBeenCalledTimes(1); // same week: nothing sent
    await mod.checkIn(new Date('2026-12-08T12:00:00Z'));
    expect(send).toHaveBeenLastCalledWith(true); // the week after
    await mod.checkIn(new Date('2026-12-22T12:00:00Z'));
    expect(send).toHaveBeenLastCalledWith(false); // skipped a week
    expect(await storage.getItem(KEY)).toBe('2026-12-21');
  });

  it('sends once when the app checks in twice at the same moment', async () => {
    const { mod, send } = load();
    const now = new Date('2026-12-04T12:00:00Z');
    await Promise.all([mod.checkIn(now), mod.checkIn(now)]);
    expect(send).toHaveBeenCalledTimes(1);
  });

  it('tries again next time when sending fails', async () => {
    const send = jest.fn<Promise<void>, [boolean]>();
    send.mockRejectedValueOnce(new Error('offline')).mockResolvedValue();
    const { mod, storage } = load(send);
    const now = new Date('2026-12-04T12:00:00Z');
    await expect(mod.checkIn(now)).resolves.toBeUndefined(); // silent
    expect(await storage.getItem(KEY)).toBeNull();
    await mod.checkIn(now);
    expect(send).toHaveBeenCalledTimes(2);
    expect(await storage.getItem(KEY)).toBe('2026-11-30');
  });
});

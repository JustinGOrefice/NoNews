import { renderHook, waitFor } from '@testing-library/react-native';

import { fresh } from '../../test/fresh';

const KEY = 'nonews.checkin.v1';
const CHOICE = 'nonews.checkin-choice.v1';
const INTERESTS = 'nonews.interests.v1';

function load(send = jest.fn<Promise<void>, [boolean]>(async () => {})) {
  const loaded = fresh(() => {
    jest.doMock('@/lib/api', () => ({ sendCheckin: send }));
    const { setRegion } = require('./interests') as typeof import('./interests');
    return { ...(require('./checkin') as typeof import('./checkin')), setRegion };
  });
  return { ...loaded, send };
}

/** The app started by a reader with this region (null: none picked), and their choice if made. */
async function withRegion(
  region: string | null,
  choice?: 'on' | 'off',
  send?: jest.Mock<Promise<void>, [boolean]>
) {
  const loaded = load(send);
  await loaded.storage.setItem(INTERESTS, JSON.stringify({ region }));
  if (choice) await loaded.storage.setItem(CHOICE, choice);
  return loaded;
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
    const { mod, storage, send } = await withRegion('us');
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
    const { mod, send } = await withRegion('us');
    const now = new Date('2026-12-04T12:00:00Z');
    await Promise.all([mod.checkIn(now), mod.checkIn(now)]);
    expect(send).toHaveBeenCalledTimes(1);
  });

  it('tries again next time when sending fails', async () => {
    const send = jest.fn<Promise<void>, [boolean]>();
    send.mockRejectedValueOnce(new Error('offline')).mockResolvedValue();
    const { mod, storage } = await withRegion('us', undefined, send);
    const now = new Date('2026-12-04T12:00:00Z');
    await expect(mod.checkIn(now)).resolves.toBeUndefined(); // silent
    expect(await storage.getItem(KEY)).toBeNull();
    await mod.checkIn(now);
    expect(send).toHaveBeenCalledTimes(2);
    expect(await storage.getItem(KEY)).toBe('2026-11-30');
  });
});

describe('the off switch (#421)', () => {
  const now = new Date('2026-12-04T12:00:00Z');

  it('is off by default in the UK and the EU and with no region, and on elsewhere', () => {
    const { mod } = load();
    for (const region of ['gb', 'ie', 'fr', 'de-by', null]) {
      expect(mod.onByDefault(region)).toBe(false);
    }
    for (const region of ['us', 'us-oh-columbus', 'ca', 'au', 'nz', 'in']) {
      expect(mod.onByDefault(region)).toBe(true);
    }
  });

  it('sends nothing on a new install, until the reader picks a region (#493)', async () => {
    const { mod, storage, send } = load();
    await mod.checkIn(now);
    expect(send).not.toHaveBeenCalled();
    expect(await storage.getItem(KEY)).toBeNull();
    await mod.setRegion('us-oh');
    await mod.checkIn(now);
    expect(send).toHaveBeenCalledTimes(1);
    expect(send).toHaveBeenCalledWith(false); // their first week
  });

  it('sends nothing for a UK or Irish reader who hasn’t turned it on', async () => {
    for (const region of ['gb', 'ie']) {
      const { mod, storage, send } = await withRegion(region);
      await mod.checkIn(now);
      expect(send).not.toHaveBeenCalled();
      expect(await storage.getItem(KEY)).toBeNull();
    }
  });

  it('stops for a reader with no region who was counted before (#493)', async () => {
    const { mod, storage, send } = await withRegion(null);
    await storage.setItem(KEY, '2026-11-23');
    await mod.checkIn(now);
    expect(send).not.toHaveBeenCalled();
    expect(await storage.getItem(KEY)).toBe('2026-11-23');
  });

  it('sends for a reader elsewhere who hasn’t turned it off', async () => {
    const { mod, send } = await withRegion('us-oh');
    await mod.checkIn(now);
    expect(send).toHaveBeenCalledTimes(1);
  });

  it('follows the reader’s own choice over the default', async () => {
    for (const region of ['gb', null]) {
      const on = await withRegion(region, 'on');
      await on.mod.checkIn(now);
      expect(on.send).toHaveBeenCalledTimes(1);
    }
    for (const region of ['us', null]) {
      const off = await withRegion(region, 'off');
      await off.mod.checkIn(now);
      expect(off.send).not.toHaveBeenCalled();
    }
  });

  it('tells the About screen the default and whether a region is picked', async () => {
    for (const [region, on] of [
      [null, false],
      ['gb', false],
      ['us', true],
    ] as const) {
      const { mod } = await withRegion(region);
      const { result } = await renderHook(() => mod.useCheckins());
      const expected = { on, chosen: false, hasRegion: region !== null };
      await waitFor(() => expect(result.current).toEqual(expected));
    }
  });

  it('stops at once when turned off, and keeps the choice', async () => {
    const { mod, storage, send } = await withRegion('us');
    await mod.setCheckins(false);
    await mod.checkIn(now);
    expect(send).not.toHaveBeenCalled();
    expect(await storage.getItem(CHOICE)).toBe('off');
    await mod.setCheckins(true);
    await mod.checkIn(now);
    expect(send).toHaveBeenCalledTimes(1);
  });

  it('sends nothing when the choice can’t be read', async () => {
    const { mod, storage, send } = await withRegion('us');
    const read = storage.getItem.bind(storage);
    jest.spyOn(storage, 'getItem').mockImplementation(async (key: string) => {
      if (key === CHOICE) throw new Error('storage unavailable');
      return read(key);
    });
    await expect(mod.checkIn(now)).resolves.toBeUndefined();
    expect(send).not.toHaveBeenCalled();
  });
});

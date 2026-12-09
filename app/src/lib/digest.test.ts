import { act, renderHook } from '@testing-library/react-native';
import { Platform } from 'react-native';

import { fresh } from '../../test/fresh';

const KEY = 'nonews.digest.v1';

function load(
  permission: { granted: boolean; canAskAgain: boolean },
  askAnswer = false,
  scheduled: { identifier: string }[] = []
) {
  const notifications = {
    AndroidImportance: { DEFAULT: 3 },
    SchedulableTriggerInputTypes: { CALENDAR: 'calendar', DAILY: 'daily' },
    getPermissionsAsync: jest.fn(async () => permission),
    requestPermissionsAsync: jest.fn(async () => ({ granted: askAnswer })),
    cancelAllScheduledNotificationsAsync: jest.fn(async () => {}),
    cancelScheduledNotificationAsync: jest.fn(async (_id: string) => {}),
    getAllScheduledNotificationsAsync: jest.fn(async () => scheduled),
    scheduleNotificationAsync: jest.fn(async () => 'new'),
    setNotificationChannelAsync: jest.fn(async () => null),
  };
  const loaded = fresh(() => {
    jest.doMock('expo-notifications', () => notifications);
    return require('./digest') as typeof import('./digest');
  });
  return { ...loaded, notifications };
}

const EIGHT = { hour: 8, minute: 0 };

describe('the daily digest', () => {
  it('is off by default', async () => {
    const { mod } = load({ granted: true, canAskAgain: true });
    const { result } = await renderHook(() => mod.useDigestTime());
    await act(async () => {});
    expect(result.current).toBeNull();
  });

  it('schedules one daily reminder on iOS, replacing any earlier time', async () => {
    const { mod, storage, notifications } = load({ granted: true, canAskAgain: true }, false, [
      { identifier: 'old' },
    ]);
    const { result } = await renderHook(() => mod.useDigestTime());
    await act(async () => {
      expect(await mod.setDigest(EIGHT)).toBe(true);
    });
    // The old one goes, once the new one is scheduled, and only the old one.
    expect(notifications.cancelScheduledNotificationAsync.mock.calls).toEqual([['old']]);
    expect(notifications.scheduleNotificationAsync).toHaveBeenCalledWith(
      expect.objectContaining({
        trigger: { type: 'calendar', repeats: true, hour: 8, minute: 0 },
      })
    );
    expect(notifications.setNotificationChannelAsync).not.toHaveBeenCalled();
    expect(result.current).toEqual(EIGHT);
    expect(JSON.parse((await storage.getItem(KEY))!)).toEqual(EIGHT);
  });

  it('creates the channel first on Android, then schedules a daily trigger', async () => {
    jest.replaceProperty(Platform, 'OS', 'android');
    const { mod, notifications } = load({ granted: false, canAskAgain: true }, true);
    expect(await mod.setDigest({ hour: 20, minute: 0 })).toBe(true);
    expect(notifications.setNotificationChannelAsync).toHaveBeenCalledWith(
      'daily-digest',
      expect.anything()
    );
    expect(notifications.requestPermissionsAsync).toHaveBeenCalled();
    expect(notifications.scheduleNotificationAsync).toHaveBeenCalledWith(
      expect.objectContaining({
        trigger: { type: 'daily', channelId: 'daily-digest', hour: 20, minute: 0 },
      })
    );
    jest.restoreAllMocks();
  });

  it('schedules nothing when the reader says no, or said no before', async () => {
    const asked = load({ granted: false, canAskAgain: true }, false);
    expect(await asked.mod.setDigest(EIGHT)).toBe(false);
    expect(asked.notifications.scheduleNotificationAsync).not.toHaveBeenCalled();
    expect(await asked.storage.getItem(KEY)).toBeNull();

    const refused = load({ granted: false, canAskAgain: false });
    expect(await refused.mod.setDigest(EIGHT)).toBe(false);
    expect(refused.notifications.requestPermissionsAsync).not.toHaveBeenCalled();
  });

  it('leaves one reminder, the last time picked, after two quick taps', async () => {
    const { mod, notifications } = load({ granted: true, canAskAgain: true });
    // A device's scheduled list: scheduling adds, cancelling removes.
    let scheduled = [{ identifier: 'old' }];
    let n = 0;
    notifications.getAllScheduledNotificationsAsync.mockImplementation(async () => [...scheduled]);
    notifications.scheduleNotificationAsync.mockImplementation(async () => {
      const identifier = `r${++n}`;
      scheduled = [...scheduled, { identifier }];
      return identifier;
    });
    notifications.cancelScheduledNotificationAsync.mockImplementation(async (id: string) => {
      scheduled = scheduled.filter((r) => r.identifier !== id);
    });
    await Promise.all([mod.setDigest({ hour: 7, minute: 0 }), mod.setDigest(EIGHT)]);
    expect(scheduled).toEqual([{ identifier: 'r2' }]);
  });

  it('keeps the old reminder, and the time shown, when the new one can’t be scheduled', async () => {
    const { mod, storage, notifications } = load({ granted: true, canAskAgain: true }, false, [
      { identifier: 'seven' },
    ]);
    await storage.setItem(KEY, JSON.stringify({ hour: 7, minute: 0 }));
    const { result } = await renderHook(() => mod.useDigestTime());
    await act(async () => {});
    notifications.scheduleNotificationAsync.mockRejectedValueOnce(new Error('failed'));
    await act(async () => {
      await expect(mod.setDigest(EIGHT)).rejects.toThrow('failed');
    });
    expect(notifications.cancelScheduledNotificationAsync).not.toHaveBeenCalled();
    expect(notifications.cancelAllScheduledNotificationsAsync).not.toHaveBeenCalled();
    expect(result.current).toEqual({ hour: 7, minute: 0 });
  });

  it('shows the digest off when nothing is scheduled behind it', async () => {
    const { mod, storage } = load({ granted: true, canAskAgain: true }, false, []);
    await storage.setItem(KEY, JSON.stringify({ hour: 7, minute: 0 }));
    const { result } = await renderHook(() => mod.useDigestTime());
    await act(async () => {
      expect(await mod.checkDigest()).toBe('ok');
    });
    expect(result.current).toBeNull();
    expect(await storage.getItem(KEY)).toBeNull();
  });

  it('says a reminder won’t arrive while notifications are off, and keeps its time', async () => {
    const { mod, storage } = load({ granted: false, canAskAgain: false }, false, [
      { identifier: 'seven' },
    ]);
    await storage.setItem(KEY, JSON.stringify({ hour: 7, minute: 0 }));
    expect(await mod.checkDigest()).toBe('blocked');
    expect(JSON.parse((await storage.getItem(KEY))!)).toEqual({ hour: 7, minute: 0 });
    const off = load({ granted: false, canAskAgain: false });
    expect(await off.mod.checkDigest()).toBe('ok'); // no digest, nothing to say
  });

  it('turns off: clears the reminder and forgets the time', async () => {
    const { mod, storage, notifications } = load({ granted: true, canAskAgain: true });
    await mod.setDigest(EIGHT);
    await mod.turnOffDigest();
    expect(notifications.cancelAllScheduledNotificationsAsync).toHaveBeenCalledTimes(1);
    expect(await storage.getItem(KEY)).toBeNull();
  });

  it('remembers the time across launches', async () => {
    const { mod, storage } = load({ granted: true, canAskAgain: true });
    await storage.setItem(KEY, JSON.stringify({ hour: 7, minute: 0 }));
    const { result } = await renderHook(() => mod.useDigestTime());
    await act(async () => {});
    expect(result.current).toEqual({ hour: 7, minute: 0 });
    expect(mod.sameTime(result.current, { hour: 7, minute: 0 })).toBe(true);
    expect(mod.sameTime(null, EIGHT)).toBe(false);
    expect(mod.formatTime({ hour: 18, minute: 0 })).toMatch(/6:00\s?PM|18:00/);
  });
});

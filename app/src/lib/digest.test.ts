import { act, renderHook } from '@testing-library/react-native';
import { Platform } from 'react-native';

import { fresh } from '../../test/fresh';

const KEY = 'nonews.digest.v1';

function load(permission: { granted: boolean; canAskAgain: boolean }, askAnswer = false) {
  const notifications = {
    AndroidImportance: { DEFAULT: 3 },
    SchedulableTriggerInputTypes: { CALENDAR: 'calendar', DAILY: 'daily' },
    getPermissionsAsync: jest.fn(async () => permission),
    requestPermissionsAsync: jest.fn(async () => ({ granted: askAnswer })),
    cancelAllScheduledNotificationsAsync: jest.fn(async () => {}),
    scheduleNotificationAsync: jest.fn(async () => 'id'),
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
    const { mod, storage, notifications } = load({ granted: true, canAskAgain: true });
    const { result } = await renderHook(() => mod.useDigestTime());
    await act(async () => {
      expect(await mod.setDigest(EIGHT)).toBe(true);
    });
    expect(notifications.cancelAllScheduledNotificationsAsync).toHaveBeenCalled();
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

  it('turns off: clears the reminder and forgets the time', async () => {
    const { mod, storage, notifications } = load({ granted: true, canAskAgain: true });
    await mod.setDigest(EIGHT);
    await mod.turnOffDigest();
    expect(notifications.cancelAllScheduledNotificationsAsync).toHaveBeenCalledTimes(2);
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

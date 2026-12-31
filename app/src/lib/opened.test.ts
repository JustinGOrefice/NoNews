import { act, renderHook, waitFor } from '@testing-library/react-native';

import { fresh } from '../../test/fresh';
import type { Opened } from './opened';

const KEY = 'nonews.opened.v1';
const DAY = 24 * 3600 * 1000;
const load = () => fresh(() => require('./opened') as typeof import('./opened'));

describe('opened stories', () => {
  it('remembers each story opened, with when, and only on the device', async () => {
    const { mod, storage } = load();
    const now = Date.parse('2026-12-10T12:00:00Z');
    await mod.markOpened('a', now - 1000);
    await mod.markOpened('b', now);
    expect(JSON.parse((await storage.getItem(KEY))!)).toEqual({ a: now - 1000, b: now });
    await mod.markOpened('a', now + 1000); // opened again: remembered from then
    expect(JSON.parse((await storage.getItem(KEY))!)).toEqual({ a: now + 1000, b: now });
  });

  it('drops ids older than the feed’s window plus a margin', async () => {
    const { mod, storage } = load();
    expect(mod.OPENED_FOR_MS).toBeGreaterThan(14 * DAY); // longer than Good News goes back
    const now = Date.now();
    await storage.setItem(
      KEY,
      JSON.stringify({ old: now - mod.OPENED_FOR_MS - DAY, recent: now - DAY, bad: 'x' })
    );
    await mod.markOpened('new', now);
    expect(JSON.parse((await storage.getItem(KEY))!)).toEqual({ recent: now - DAY, new: now });
  });

  it('prunes by when a story was opened', async () => {
    const { mod } = load();
    const now = 100 * DAY;
    const list: Opened = { edge: now - mod.OPENED_FOR_MS, past: now - mod.OPENED_FOR_MS - 1 };
    expect(mod.prune(list, now)).toEqual({ edge: now - mod.OPENED_FOR_MS });
  });

  it('shows stories opened before, and updates every card when one is opened', async () => {
    const { mod, storage } = load();
    await storage.setItem(KEY, JSON.stringify({ old: Date.now() - DAY }));
    const { result } = await renderHook(() => [mod.useOpened('old'), mod.useOpened('new')]);
    await waitFor(() => expect(result.current).toEqual([true, false]));
    await act(() => mod.markOpened('new'));
    expect(result.current).toEqual([true, true]);
  });

  it('undoes a mark it could not write: a story never looks opened when it isn’t', async () => {
    const { mod, storage } = load();
    const { result } = await renderHook(() => [mod.useOpened('a'), mod.useOpened('b')]);
    await act(() => mod.markOpened('a'));
    jest.spyOn(storage, 'setItem').mockRejectedValueOnce(new Error('disk full'));
    await act(() => expect(mod.markOpened('b')).rejects.toThrow('disk full'));
    expect(result.current).toEqual([true, false]);
    await act(() => mod.markOpened('b'));
    expect(result.current).toEqual([true, true]);
    expect(Object.keys(JSON.parse((await storage.getItem(KEY))!))).toEqual(['a', 'b']);
  });

  it('marks a story opened when its page opens', async () => {
    const { mod, storage } = load();
    await renderHook(() => mod.useMarkOpened('page'));
    await waitFor(async () => expect(await storage.getItem(KEY)).toContain('"page"'));
  });

  it('starts empty when the stored list is unreadable', async () => {
    for (const raw of ['nope', '[1,2]', 'null']) {
      const { mod, storage } = load();
      await storage.setItem(KEY, raw);
      const { result } = await renderHook(() => mod.useOpened('0'));
      await act(async () => {});
      expect(result.current).toBe(false);
      await mod.markOpened('a');
      expect(Object.keys(JSON.parse((await storage.getItem(KEY))!))).toEqual(['a']);
    }
  });
});

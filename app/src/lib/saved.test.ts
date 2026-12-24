import { act, renderHook, waitFor } from '@testing-library/react-native';

import { article } from '../../test/article';
import { fresh } from '../../test/fresh';
import type { SavedStory } from './saved';

const KEY = 'nonews.saved.v1';
const load = () => fresh(() => require('./saved') as typeof import('./saved'));

describe('saved stories', () => {
  it('keeps a copy of what was shown, newest first, and removes on a second tap', async () => {
    const { mod, storage } = load();
    await mod.toggleSaved(article('a', { summary: 'First.', day: '2026-12-03' }));
    await mod.toggleSaved(article('b'));
    let saved = JSON.parse((await storage.getItem(KEY))!) as SavedStory[];
    expect(saved.map((s) => s.id)).toEqual(['b', 'a']);
    expect(saved[1]).toMatchObject({ id: 'a', summary: 'First.', url: 'https://example.org/a' });
    expect(saved[1].day).toBe('2026-12-03');
    expect(Date.parse(saved[1].saved_at)).not.toBeNaN();
    expect(saved[1]).not.toHaveProperty('substance'); // only what's needed to show it again
    await mod.toggleSaved(article('a'));
    saved = JSON.parse((await storage.getItem(KEY))!) as SavedStory[];
    expect(saved.map((s) => s.id)).toEqual(['b']);
    expect(mod.isSaved(saved, 'b')).toBe(true);
    expect(mod.isSaved(saved, 'a')).toBe(false);
  });

  it('shows stories saved before, and updates every screen when one is saved', async () => {
    const { mod, storage } = load();
    const old: SavedStory = { ...article('old'), saved_at: '2026-11-01T00:00:00Z' };
    await storage.setItem(KEY, JSON.stringify([old]));
    const { result } = await renderHook(() => mod.useSaved());
    await waitFor(() => expect(result.current.map((s) => s.id)).toEqual(['old']));
    await act(() => mod.toggleSaved(article('new')));
    expect(result.current.map((s) => s.id)).toEqual(['new', 'old']);
  });

  it('undoes a save it could not write, so a story never looks saved when it isn’t', async () => {
    const { mod, storage } = load();
    const { result } = await renderHook(() => mod.useSaved());
    await act(() => mod.toggleSaved(article('a')));
    jest.spyOn(storage, 'setItem').mockRejectedValueOnce(new Error('disk full'));
    await act(() => expect(mod.toggleSaved(article('b'))).rejects.toThrow('disk full'));
    expect(result.current.map((s) => s.id)).toEqual(['a']);
    await act(() => mod.toggleSaved(article('b'))); // tapping again saves it
    expect(result.current.map((s) => s.id)).toEqual(['b', 'a']);
    jest.spyOn(storage, 'setItem').mockRejectedValueOnce(new Error('disk full'));
    await act(() => expect(mod.removeSaved('a')).rejects.toThrow('disk full'));
    expect(result.current.map((s) => s.id)).toEqual(['b', 'a']); // still saved on the device
    const saved = JSON.parse((await storage.getItem(KEY))!) as SavedStory[];
    expect(saved.map((s) => s.id)).toEqual(['b', 'a']);
  });

  it('keeps a failed save that a later, written change already includes', async () => {
    const { mod, storage } = load();
    const { result } = await renderHook(() => mod.useSaved());
    let fail!: (e: Error) => void;
    jest
      .spyOn(storage, 'setItem')
      .mockReturnValueOnce(new Promise<void>((_, reject) => (fail = reject)));
    let first!: Promise<void>;
    await act(() => {
      first = mod.toggleSaved(article('a'));
    });
    await act(() => mod.toggleSaved(article('b'))); // writes a too
    await act(async () => {
      fail(new Error('disk full'));
      await expect(first).rejects.toThrow('disk full');
    });
    expect(result.current.map((s) => s.id)).toEqual(['b', 'a']);
  });

  it('starts empty when the stored list is unreadable', async () => {
    const { mod, storage } = load();
    await storage.setItem(KEY, 'nope');
    const { result } = await renderHook(() => mod.useSaved());
    await act(async () => {});
    expect(result.current).toEqual([]);
  });
});

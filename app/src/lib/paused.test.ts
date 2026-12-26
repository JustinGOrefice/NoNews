import { act, renderHook, waitFor } from '@testing-library/react-native';

import { fresh } from '../../test/fresh';
import type { Source } from './api';

const KEY = 'nonews.paused-sources.v1';
const load = () => fresh(() => require('./paused') as typeof import('./paused'));

/** The server's answer to every request. */
function serve(answer: { status?: number; json?: unknown } | Error) {
  globalThis.fetch = jest.fn(async () => {
    if (answer instanceof Error) throw answer;
    const status = answer.status ?? 200;
    return { ok: status < 400, status, json: async () => answer.json };
  }) as unknown as typeof fetch;
}

describe('paused sources (#422)', () => {
  it('asks the server for the list and keeps it on the device', async () => {
    serve({ json: ['bbc-news', 'npr-politics'] });
    const { mod, storage } = load();
    const { result } = await renderHook(() => mod.usePausedSources());
    await waitFor(() => expect(result.current).toEqual(['bbc-news', 'npr-politics']));
    await waitFor(async () =>
      expect(JSON.parse((await storage.getItem(KEY))!)).toEqual(['bbc-news', 'npr-politics'])
    );
    expect(globalThis.fetch).toHaveBeenCalledWith(
      expect.stringMatching(/\/v1\/sources\/paused$/),
      expect.anything()
    );
  });

  it('uses the list kept on the device when the server can’t be reached', async () => {
    serve(new Error('offline'));
    const { mod, storage } = load();
    await storage.setItem(KEY, JSON.stringify(['npr-politics']));
    const { result } = await renderHook(() => mod.usePausedSources());
    await waitFor(() => expect(result.current).toEqual(['npr-politics']));
  });

  it('keeps the list when the server has none (a server before #422)', async () => {
    serve({ status: 404 });
    const { mod, storage } = load();
    await storage.setItem(KEY, JSON.stringify(['npr-politics']));
    const { result } = await renderHook(() => mod.usePausedSources());
    await waitFor(() => expect(result.current).toEqual(['npr-politics']));
  });

  it('ignores an answer that isn’t a list of ids', async () => {
    serve({ json: { items: [] } });
    const { mod, storage } = load();
    await storage.setItem(KEY, JSON.stringify(['npr-politics', 7]));
    const { result } = await renderHook(() => mod.usePausedSources());
    await waitFor(() => expect(result.current).toEqual(['npr-politics']));
  });

  it('adds a source a story’s page found paused, at once', async () => {
    serve(new Error('offline'));
    const { mod, storage } = load();
    const { result } = await renderHook(() => mod.usePausedSources());
    await act(async () => mod.notePaused('bbc-news'));
    expect(result.current).toEqual(['bbc-news']);
    await act(async () => mod.notePaused('bbc-news')); // once
    expect(result.current).toEqual(['bbc-news']);
    await waitFor(async () =>
      expect(JSON.parse((await storage.getItem(KEY))!)).toEqual(['bbc-news'])
    );
  });

  it('says why, naming the outlet', () => {
    const { mod } = load();
    const source: Source = {
      id: 'bbc-sport',
      name: 'BBC Sport',
      kind: 'public_broadcaster',
      outlet: 'BBC',
    };
    expect(mod.pausedLine(source)).toBe(
      'BBC is paused while NoNews asks for its permission, so the summary isn’t shown.'
    );
    expect(mod.pausedBanner(source)).toMatch(/^Paused\. NoNews has stopped showing BBC’s stories/);
    expect(mod.pausedBanner(source, false)).toMatch(/This story isn’t retracted/);
    expect(mod.pausedBanner(source, true)).toMatch(/NoNews had also retracted this story\./);
    expect(mod.pausedBanner(source)).not.toMatch(/retracted/);
  });
});

/**
 * A change made before the first read of the device, or after a read failed, must not replace
 * what is stored (#188): saved stories, interests and story answers alike.
 */
import { article } from '../../test/article';
import { fresh } from '../../test/fresh';

const SAVED = 'nonews.saved.v1';
const INTERESTS = 'nonews.interests.v1';
const FEEDBACK = 'nonews.feedback.v1';
const old = { ...article('old'), saved_at: '2026-11-01T00:00:00Z' };

const saved = () => fresh(() => require('./saved') as typeof import('./saved'));

it('keeps the saved stories when one is saved before they are read', async () => {
  const { mod, storage } = saved();
  await storage.setItem(SAVED, JSON.stringify([old]));
  await mod.toggleSaved(article('new')); // nothing has read the list yet
  const stored = JSON.parse((await storage.getItem(SAVED))!);
  expect(stored.map((s: { id: string }) => s.id)).toEqual(['new', 'old']);
});

it('reads again when a read fails, and keeps what was stored', async () => {
  const { mod, storage } = saved();
  await storage.setItem(SAVED, JSON.stringify([old]));
  jest.spyOn(storage, 'getItem').mockRejectedValueOnce(new Error('busy'));
  await mod.toggleSaved(article('new'));
  const stored = JSON.parse((await storage.getItem(SAVED))!);
  expect(stored.map((s: { id: string }) => s.id)).toEqual(['new', 'old']);
});

it('writes nothing over a list it can’t read', async () => {
  const { mod, storage } = saved();
  await storage.setItem(SAVED, JSON.stringify([old]));
  const getItem = storage.getItem;
  storage.getItem = jest.fn(async () => {
    throw new Error('broken');
  });
  const write = jest.spyOn(storage, 'setItem');
  write.mockClear(); // the storage mock's own calls so far: the setup above
  await expect(mod.toggleSaved(article('new'))).rejects.toThrow('broken');
  await expect(mod.removeSaved('old')).rejects.toThrow('broken');
  expect(write).not.toHaveBeenCalled();
  storage.getItem = getItem;
  // Readable again: the next change builds on the stored list.
  await mod.toggleSaved(article('new'));
  const stored = JSON.parse((await storage.getItem(SAVED))!);
  expect(stored.map((s: { id: string }) => s.id)).toEqual(['new', 'old']);
}, 10000);

it('keeps the interests when one is changed before they are read', async () => {
  const { mod, storage } = fresh(() => require('./interests') as typeof import('./interests'));
  await storage.setItem(INTERESTS, JSON.stringify({ follow: ['topic:space'], region: 'us-oh' }));
  await mod.toggleFollow('league:nba');
  const stored = JSON.parse((await storage.getItem(INTERESTS))!);
  expect(stored.follow).toEqual(['topic:space', 'league:nba']);
  expect(stored.region).toBe('us-oh');
});

it('keeps the story answers when one is given before they are read', async () => {
  const { mod, storage } = fresh(() => require('./feedback') as typeof import('./feedback'));
  const at = new Date().toISOString();
  await storage.setItem(FEEDBACK, JSON.stringify({ stories: { a: { answer: 'useful', at } } }));
  await mod.rememberStory('b', 'not_for_me');
  const stored = JSON.parse((await storage.getItem(FEEDBACK))!);
  expect(Object.keys(stored.stories)).toEqual(['a', 'b']);
});

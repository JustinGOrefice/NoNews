/**
 * A city decision the mayor vetoed is retracted. If the council overrides the veto, the story
 * comes back with both notes on its page, so readers see what happened (#285).
 */
import { render, screen } from '@testing-library/react-native';

import ArticleScreen from '@/app/article/[id]';
import { CorrectionNote } from '@/components/correction-note';
import { type Article, type Correction } from '@/lib/api';

import { article } from './article';

jest.mock('expo-router', () => ({
  useLocalSearchParams: () => ({ id: 'a1' }),
  Link: ({ children }: { children: React.ReactNode }) => children,
}));
jest.mock('expo-web-browser', () => ({
  openBrowserAsync: jest.fn(),
  WebBrowserPresentationStyle: { AUTOMATIC: 'automatic' },
}));

const BEFORE = { headline: 'Seattle caps rent increases', summary: 'S.', why_it_matters: 'W.' };
const VETOED: Correction = {
  at: '2026-12-08T00:00:00+00:00',
  kind: 'retraction',
  note: 'The mayor vetoed this after the council passed it.',
  before: BEFORE,
};
const OVERRIDDEN: Correction = {
  at: '2026-12-15T00:00:00+00:00',
  kind: 'restoration',
  note: 'The council overrode the mayor’s veto, so this decision stands.',
  before: BEFORE,
};

/** Render the story page as the API serves this story. */
async function open(story: Article) {
  globalThis.fetch = jest.fn(async () => ({
    ok: true,
    status: 200,
    json: async () => story,
  })) as unknown as typeof fetch;
  await render(<ArticleScreen />);
  await screen.findByText(story.headline);
}

describe('a restored story’s page', () => {
  it('is a published story again, with the veto and the override noted', async () => {
    await open(article('a1', { state: 'published', corrections: [VETOED, OVERRIDDEN] }));
    expect(screen.queryByText(/^Retracted\./)).toBeNull(); // no banner: it's back in the feed
    expect(screen.getByText(/^Retracted · /)).toBeTruthy();
    expect(screen.getByText(VETOED.note)).toBeTruthy();
    expect(screen.getByText(/^Restored · /)).toBeTruthy();
    expect(screen.getByText(OVERRIDDEN.note)).toBeTruthy();
  });
});

describe('a restoration’s note', () => {
  it('offers no earlier wording: the story came back as it was', async () => {
    await render(<CorrectionNote correction={OVERRIDDEN} />);
    expect(screen.getByText(/^Restored · /)).toBeTruthy();
    expect(screen.queryByText(/the earlier wording$/)).toBeNull();
  });

  it('still offers it on a correction', async () => {
    await render(<CorrectionNote correction={{ ...OVERRIDDEN, kind: 'editor_correction' }} />);
    expect(screen.getByText(/the earlier wording$/)).toBeTruthy();
  });
});

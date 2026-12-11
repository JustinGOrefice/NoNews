/**
 * The Balance page (#90): it says so plainly while the counts aren't published, and once they
 * are, shows the national split with what it means, local splits apart, and topics.
 */
import { render, screen } from '@testing-library/react-native';

import BalanceScreen from '@/app/balance';
import type { BalanceReport } from '@/lib/api';

function serve(status: number, body: unknown = {}) {
  globalThis.fetch = jest.fn(async () => ({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  })) as unknown as typeof fetch;
}

const REPORT: BalanceReport = {
  since: '2026-11-07T12:00:00+00:00',
  window_days: 30,
  rules: { min_sided: 20, max_share: 0.6 },
  stories: 22,
  untagged: 1,
  national: {
    decided_by: {
      counts: { left: 13, none: 1, right: 7 },
      sided: 20,
      left_share: 0.65,
      state: 'review',
    },
    advances: {
      counts: { left: 13, neither: 8 },
      sided: 13,
      left_share: 1,
      state: 'reported_only',
    },
  },
  local: [
    {
      level: 'city',
      decided_by: { counts: { left: 1 }, sided: 1, left_share: 1, state: 'reported_only' },
      advances: { counts: { neither: 1 }, sided: 0, left_share: null, state: 'reported_only' },
    },
  ],
  other_countries: [
    {
      country: 'ca',
      decided_by: { counts: { left: 3 }, sided: 3, left_share: 1, state: 'reported_only' },
      advances: { counts: { neither: 3 }, sided: 0, left_share: null, state: 'reported_only' },
    },
    {
      country: 'ie',
      decided_by: {
        counts: { left: 2, right: 22 },
        sided: 24,
        left_share: 2 / 24,
        state: 'review',
      },
      advances: {
        counts: { left: 10, right: 12 },
        sided: 22,
        left_share: 10 / 22,
        state: 'within',
      },
    },
  ],
  spread: {
    bodies: { legislature: 14, government: 7 },
    levels: { national: 21, city: 1 },
    countries: { us: 15, gb: 7 },
  },
  topics: {
    overall_reject_rate: 0.25,
    judged: 24,
    items: [{ topic: 'economy', judged: 2, published: 1 }],
  },
};

it('says the counts aren’t published while the server has none', async () => {
  serve(404);
  await render(<BalanceScreen />);
  expect(await screen.findByText('The balance counts aren’t published yet.')).toBeTruthy();
});

it('shows the national split with what it means, local splits apart, and topics', async () => {
  serve(200, REPORT);
  await render(<BalanceScreen />);
  expect(
    await screen.findByText('Who decided: Left 13 · Right 7 (65% left) · 1 with no side')
  ).toBeTruthy();
  expect(screen.getByText('Past 60/40: the editor is reviewing NoNews’s sources.')).toBeTruthy();
  // Once for the national split, twice for Canada's own sources further down.
  expect(
    screen.getAllByText('Fewer than 20 stories with a side: shown, but too few to act on.')
  ).toHaveLength(3);
  expect(screen.getByText('State and city decisions')).toBeTruthy();
  expect(screen.getByText('Who decided: Left 1 · Right 0 (100% left)')).toBeTruthy();
  expect(screen.getByText('By country: United States 15 · United Kingdom 7')).toBeTruthy();
  expect(screen.getByText('Economy & business: 2 judged, 1 published, 50% rejected')).toBeTruthy();
  expect(screen.getByText(/Still waiting to be counted: 1./)).toBeTruthy();
});

it('shows other countries’ own sources apart from the national split', async () => {
  serve(200, REPORT);
  await render(<BalanceScreen />);
  expect(await screen.findByText('Other countries’ own sources')).toBeTruthy();
  expect(screen.getByText('Canada')).toBeTruthy();
  expect(screen.getByText('Who decided: Left 3 · Right 0 (100% left)')).toBeTruthy();
});

it('holds each country to the same rule on its own', async () => {
  serve(200, REPORT);
  await render(<BalanceScreen />);
  expect(await screen.findByText('Ireland')).toBeTruthy();
  expect(screen.getByText('Who decided: Left 2 · Right 22 (8% left)')).toBeTruthy();
  expect(
    screen.getByText('Past 60/40: the editor is reviewing NoNews’s sources for this country.')
  ).toBeTruthy();
  expect(screen.getByText('Whose cause it advances: Left 10 · Right 12 (45% left)')).toBeTruthy();
  expect(screen.getByText('Within 60/40.')).toBeTruthy();
  // The split every reader's stories are reviewed by keeps its own note.
  expect(screen.getByText('Past 60/40: the editor is reviewing NoNews’s sources.')).toBeTruthy();
});

it('shows no card for them when an older server sends none', async () => {
  serve(200, { ...REPORT, other_countries: undefined });
  await render(<BalanceScreen />);
  expect(await screen.findByText('State and city decisions')).toBeTruthy();
  expect(screen.queryByText('Other countries’ own sources')).toBeNull();
});

it('says when it couldn’t load', async () => {
  serve(500);
  await render(<BalanceScreen />);
  expect(await screen.findByText('Couldn’t load the balance counts.')).toBeTruthy();
});

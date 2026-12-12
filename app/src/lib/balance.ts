/**
 * Wording for the Balance page (Philosophy 2.1 and 2.3): the server sends totals, and this says
 * them in plain words. Kept apart from the screen so the wording can be tested on its own.
 */
import type { BalanceReport, BalanceSplit } from '@/lib/api';
import { regionLabel, TOPIC_LABELS } from '@/lib/interests';

export const BODY_LABELS: Record<string, string> = {
  government: 'Governments and agencies',
  legislature: 'Legislatures and councils',
  court: 'Courts',
  independent: 'Independent bodies',
  international: 'International bodies',
  voters: 'Voters (election results)',
  other: 'Other',
};

export const LEVEL_LABELS: Record<string, string> = {
  national: 'National',
  international: 'International',
  'state or province': 'State or province',
  city: 'City',
  'not stated': 'Not stated',
};

export function percent(share: number): string {
  return `${Math.round(share * 100)}%`;
}

/** "60/40", from the server's rule. */
export function ruleLabel(maxShare: number): string {
  const most = Math.round(maxShare * 100);
  return `${most}/${100 - most}`;
}

/** "Left 13 · Right 7 (65% left)", then the stories with no side, if any. */
export function splitLine(s: BalanceSplit): string {
  const left = s.counts.left ?? 0;
  const right = s.counts.right ?? 0;
  const share = s.left_share === null ? '' : ` (${percent(s.left_share)} left)`;
  const unsided = Object.entries(s.counts)
    .filter(([side]) => side !== 'left' && side !== 'right')
    .reduce((n, [, count]) => n + count, 0);
  const rest = unsided ? ` · ${unsided} with no side` : '';
  return `Left ${left} · Right ${right}${share}${rest}`;
}

/**
 * What the split means under the rules: too few to act on, within them, or under review.
 * `sources` names what the review looks at: all of NoNews's sources, or one country's (#218).
 */
export function stateNote(
  s: BalanceSplit,
  rules: BalanceReport['rules'],
  sources = 'NoNews’s sources'
): string {
  if (s.state === 'reported_only') {
    return `Fewer than ${rules.min_sided} stories with a side: shown, but too few to act on.`;
  }
  if (s.state === 'review') {
    return `Past ${ruleLabel(rules.max_share)}: the editor is reviewing ${sources}.`;
  }
  return `Within ${ruleLabel(rules.max_share)}.`;
}

/**
 * "Health: 12 judged, 4 published, 67% rejected", one line per topic, alphabetical by the name
 * readers see ("Jobs & work" for `work`), so the order can't be read as a ranking.
 */
export function topicLines(topics: BalanceReport['topics']): string[] {
  return topics.items
    .map((t) => ({ ...t, name: TOPIC_LABELS[t.topic] ?? t.topic }))
    .sort((a, b) => a.name.localeCompare(b.name))
    .map((t) => {
      const rejected = percent(1 - t.published / t.judged);
      return `${t.name}: ${t.judged} judged, ${t.published} published, ${rejected} rejected`;
    });
}

/** "Courts 4 · Legislatures and councils 2", most first, as the server sends them. */
export function countsLine(counts: Record<string, number>, label: (key: string) => string): string {
  return (
    Object.entries(counts)
      .map(([key, n]) => `${label(key)} ${n}`)
      .join(' · ') || 'None yet'
  );
}

export const bodyLabel = (key: string) => BODY_LABELS[key] ?? key;
export const levelLabel = (key: string) => LEVEL_LABELS[key] ?? key;
export const countryLabel = (code: string) => regionLabel(code);

import type { Article } from '@/lib/api';

/** A feed story with harmless defaults; tests override what they check. */
export function article(id: string, extra: Partial<Article> = {}): Article {
  return {
    id,
    source_id: 'npr-politics',
    source: { id: 'npr-politics', name: 'NPR Politics', kind: 'public_broadcaster' },
    url: `https://example.org/${id}`,
    published_at: '2026-12-03T12:00:00Z',
    category: 'decisions',
    headline: `Headline ${id}`,
    summary: 'Summary.',
    why_it_matters: 'Why.',
    substance: 4,
    sensationalism: 1,
    topics: [],
    leagues: [],
    teams: [],
    regions: [],
    also: [],
    document: null,
    policy_version: 'abc',
    classified_by: 'claude-opus-5-5',
    ...extra,
  };
}

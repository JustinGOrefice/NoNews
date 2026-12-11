import type { BalanceSplit } from './api';
import {
  bodyLabel,
  countryLabel,
  countsLine,
  ruleLabel,
  splitLine,
  stateNote,
  topicLines,
} from './balance';

const RULES = { min_sided: 20, max_share: 0.6 };

function split(counts: Record<string, number>, state: BalanceSplit['state']): BalanceSplit {
  const sided = (counts.left ?? 0) + (counts.right ?? 0);
  return { counts, sided, left_share: sided ? (counts.left ?? 0) / sided : null, state };
}

describe('splits', () => {
  it('says the sides, the left share and the stories with no side', () => {
    expect(splitLine(split({ left: 13, none: 2, right: 7, both: 1 }, 'review'))).toBe(
      'Left 13 · Right 7 (65% left) · 3 with no side'
    );
    expect(splitLine(split({ neither: 4 }, 'reported_only'))).toBe(
      'Left 0 · Right 0 · 4 with no side'
    );
  });

  it('says what the split means under the rules', () => {
    expect(ruleLabel(0.6)).toBe('60/40');
    expect(stateNote(split({ left: 3 }, 'reported_only'), RULES)).toBe(
      'Fewer than 20 stories with a side: shown, but too few to act on.'
    );
    expect(stateNote(split({ left: 13, right: 7 }, 'review'), RULES)).toBe(
      'Past 60/40: the editor is reviewing NoNews’s sources.'
    );
    expect(stateNote(split({ left: 12, right: 8 }, 'within'), RULES)).toBe('Within 60/40.');
  });

  it('names one country’s sources when the review is that country’s', () => {
    expect(
      stateNote(split({ left: 13, right: 7 }, 'review'), RULES, 'NoNews’s sources for this country')
    ).toBe('Past 60/40: the editor is reviewing NoNews’s sources for this country.');
  });
});

describe('topics and spread', () => {
  it('names each topic with what was judged, published and rejected', () => {
    const topics = {
      overall_reject_rate: 0.5,
      judged: 10,
      items: [
        { topic: 'economy', judged: 4, published: 3 },
        { topic: 'public-safety', judged: 3, published: 0 },
        { topic: 'made-up', judged: 1, published: 1 },
      ],
    };
    expect(topicLines(topics)).toEqual([
      'Economy & business: 4 judged, 3 published, 25% rejected',
      'made-up: 1 judged, 1 published, 0% rejected',
      'Public safety: 3 judged, 0 published, 100% rejected',
    ]);
  });

  it('lists topics alphabetically by the name readers see, not the server’s slug', () => {
    // The server sends slugs in order; "work" is "Jobs & work", which comes before "World".
    const items = ['rights', 'security', 'work', 'world'].map((topic) => ({
      topic,
      judged: 1,
      published: 1,
    }));
    const names = topicLines({ overall_reject_rate: 0, judged: 4, items }).map(
      (line) => line.split(':')[0]
    );
    expect(names).toEqual([...names].sort((a, b) => a.localeCompare(b)));
    expect(names.indexOf('Jobs & work')).toBeLessThan(
      names.findIndex((n) => n.startsWith('World'))
    );
  });

  it('labels bodies, levels and countries, keeping the server’s order', () => {
    expect(countsLine({ court: 4, legislature: 2 }, bodyLabel)).toBe(
      'Courts 4 · Legislatures and councils 2'
    );
    expect(countsLine({ us: 15, gb: 7 }, countryLabel)).toBe('United States 15 · United Kingdom 7');
    expect(countsLine({}, bodyLabel)).toBe('None yet');
    expect(countsLine({ voters: 3 }, bodyLabel)).toBe('Voters (election results) 3');
  });
});

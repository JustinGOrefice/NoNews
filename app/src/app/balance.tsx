import { useEffect, useState } from 'react';
import { ActivityIndicator, ScrollView, StyleSheet, View } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { MaxContentWidth, Spacing } from '@/constants/theme';
import { usePageTitle } from '@/hooks/use-page-title';
import { useTheme } from '@/hooks/use-theme';
import { type BalanceReport, type BalanceSplit, fetchBalance, formatDate } from '@/lib/api';
import {
  bodyLabel,
  countryLabel,
  countsLine,
  levelLabel,
  percent,
  ruleLabel,
  splitLine,
  stateNote,
  topicLines,
} from '@/lib/balance';

/** A country's own sources: what its review looks at (#218). */
const COUNTRY_SOURCES = 'NoNews’s sources for this country';

/**
 * The 30-day balance counts and each topic's reject rate (Philosophy 2.1 and 2.3). About links
 * here only once the editor has published them; until then the server answers 404.
 */
export default function BalanceScreen() {
  usePageTitle('Balance');
  const theme = useTheme();
  // undefined: loading. null: not published.
  const [report, setReport] = useState<BalanceReport | null | undefined>(undefined);
  const [error, setError] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    fetchBalance(controller.signal)
      .then(setReport)
      .catch(() => {
        if (!controller.signal.aborted) setError(true);
      });
    return () => controller.abort();
  }, []);

  return (
    <ThemedView style={styles.flex}>
      <ScrollView contentContainerStyle={styles.content}>
        <ThemedText type="small" themeColor="textSecondary">
          NoNews counts whose decisions it publishes and whose causes they advance, so you can check
          that coverage of each side is roughly even. A story’s wording can be neutral while the
          choice of stories isn’t.
        </ThemedText>
        {error && <ThemedText type="small">Couldn’t load the balance counts.</ThemedText>}
        {!error && report === undefined && <ActivityIndicator color={theme.textSecondary} />}
        {report === null && (
          <ThemedText type="small">The balance counts aren’t published yet.</ThemedText>
        )}
        {report && <Counts report={report} />}
      </ScrollView>
    </ThemedView>
  );
}

function Counts({ report: r }: { report: BalanceReport }) {
  const rule = ruleLabel(r.rules.max_share);
  const otherCountries = r.other_countries ?? [];
  return (
    <>
      <ThemedText type="small" themeColor="textSecondary">
        The last {r.window_days} days, since {formatDate(r.since)}: {r.stories} published Decisions
        and Good News stories.
        {r.untagged > 0 && ` Still waiting to be counted: ${r.untagged}.`}
      </ThemedText>

      <ThemedView type="backgroundElement" style={styles.card}>
        <ThemedText type="smallBold">National and international stories</ThemedText>
        <Split title="Who decided" split={r.national.decided_by} rules={r.rules} />
        <Split title="Whose cause it advances" split={r.national.advances} rules={r.rules} />
      </ThemedView>

      <View style={styles.section}>
        <ThemedText type="smallBold">How the sides are counted</ThemedText>
        <ThemedText type="small">
          Who decided is the side of whoever controls the body that decided: a government’s agencies
          have the governing party’s side, whichever way they rule. Courts, central banks,
          independent regulators, companies and charities have no side. Nor do election results: the
          voters decided them, whichever party won. Whose cause it advances counts only issues that
          divide left and right; most decisions advance neither.
        </ThemedText>
        <ThemedText type="small">
          If either split goes past {rule}, the editor reviews NoNews’s sources first, then how
          stories are ordered. A story the policy rejects is never let in to even the count. With
          fewer than {r.rules.min_sided} stories with a side, a split is shown but not acted on:
          small numbers swing too much.
        </ThemedText>
      </View>

      {r.local.length > 0 && (
        <ThemedView type="backgroundElement" style={styles.card}>
          <ThemedText type="smallBold">State and city decisions</ThemedText>
          <ThemedText type="small" themeColor="textSecondary">
            A legislature or council takes the side of the party that controls it. These splits are
            shown but never acted on: most big cities are run by one party, so they follow which
            places NoNews covers.
          </ThemedText>
          {r.local.map((l) => (
            <View key={l.level} style={styles.split}>
              <ThemedText type="smallBold">{levelLabel(l.level)}</ThemedText>
              <ThemedText type="small">Who decided: {splitLine(l.decided_by)}</ThemedText>
              <ThemedText type="small">Whose cause it advances: {splitLine(l.advances)}</ThemedText>
            </View>
          ))}
        </ThemedView>
      )}

      {otherCountries.length > 0 && (
        <ThemedView type="backgroundElement" style={styles.card}>
          <ThemedText type="smallBold">Other countries’ own sources</ThemedText>
          <ThemedText type="small" themeColor="textSecondary">
            Some sources, such as a parliament’s new laws, are shown only to readers in that
            country. They aren’t part of the split above. Each country’s split is held to the same{' '}
            {rule} rule on its own: past it, the editor reviews that country’s sources. A country’s
            split also follows who governs it.
          </ThemedText>
          {otherCountries.map((c) => (
            <View key={c.country} style={styles.split}>
              <ThemedText type="smallBold">{countryLabel(c.country)}</ThemedText>
              <Split
                title="Who decided"
                split={c.decided_by}
                rules={r.rules}
                sources={COUNTRY_SOURCES}
              />
              <Split
                title="Whose cause it advances"
                split={c.advances}
                rules={r.rules}
                sources={COUNTRY_SOURCES}
              />
            </View>
          ))}
        </ThemedView>
      )}

      <View style={styles.section}>
        <ThemedText type="smallBold">Where the decisions come from</ThemedText>
        <ThemedText type="small" themeColor="textSecondary">
          Counted to show the spread, not as targets.
        </ThemedText>
        <ThemedText type="small">
          By who decided: {countsLine(r.spread.bodies, bodyLabel)}
        </ThemedText>
        <ThemedText type="small">By level: {countsLine(r.spread.levels, levelLabel)}</ThemedText>
        <ThemedText type="small">
          By country: {countsLine(r.spread.countries, countryLabel)}
        </ThemedText>
      </View>

      <View style={styles.section}>
        <ThemedText type="smallBold">What gets rejected, by topic</ThemedText>
        {r.topics.overall_reject_rate === null ? (
          <ThemedText type="small">No judged stories in this window yet.</ThemedText>
        ) : (
          <>
            <ThemedText type="small" themeColor="textSecondary">
              Of {r.topics.judged} stories the policy judged,{' '}
              {percent(r.topics.overall_reject_rate)} were rejected. Some topics are rejected more
              often because of the policy itself: coverage of some subjects is more often
              sensational or opinion. A large gap is a reason for the editor to look.
            </ThemedText>
            {topicLines(r.topics).map((line) => (
              <ThemedText key={line} type="small">
                {line}
              </ThemedText>
            ))}
          </>
        )}
      </View>
    </>
  );
}

function Split({
  title,
  split,
  rules,
  sources,
}: {
  title: string;
  split: BalanceSplit;
  rules: BalanceReport['rules'];
  /** What a review looks at, when it isn't all of NoNews's sources. */
  sources?: string;
}) {
  return (
    <View style={styles.split}>
      <ThemedText type="small">
        {title}: {splitLine(split)}
      </ThemedText>
      <ThemedText type="small" themeColor="textSecondary">
        {stateNote(split, rules, sources)}
      </ThemedText>
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  content: {
    padding: Spacing.three,
    paddingBottom: Spacing.six,
    gap: Spacing.three,
    width: '100%',
    maxWidth: MaxContentWidth,
    alignSelf: 'center',
  },
  card: { padding: Spacing.three, borderRadius: Spacing.three, gap: Spacing.two },
  section: { gap: Spacing.two },
  split: { gap: Spacing.half },
});

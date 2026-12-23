import { Link, useFocusEffect } from 'expo-router';
import { useCallback, useRef, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { SourceKindPill } from '@/components/article-card';
import { DigestSettings } from '@/components/digest-settings';
import { ExternalLink } from '@/components/external-link';
import { SupportCard } from '@/components/support-card';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { BottomTabInset, MaxContentWidth, Spacing } from '@/constants/theme';
import { usePageTitle } from '@/hooks/use-page-title';
import { EDITOR_EMAIL, fetchBalance, fetchSources, POLICY_LINKS, type Source } from '@/lib/api';
import { useSaved } from '@/lib/saved';

const PRINCIPLES = [
  [
    'What gets in',
    'Decisions that were actually made, people doing good with real results, deep dives into ideas worth understanding, and sports told straight.',
  ],
  [
    'What stays out',
    'Celebrities, feuds, outrage, horse-race politics, opinion pieces, rumors, betting, and clickbait.',
  ],
  [
    'No sides',
    'Headlines and summaries are rewritten in plain, neutral language using only facts from the source. We describe what was decided, not whether it was good.',
  ],
  [
    'Trusted sources only',
    'Stories come only from the sources listed below: primary documents, public broadcasters, and science outlets. Every story links to the original.',
  ],
] as const;

export default function AboutScreen() {
  usePageTitle('About');
  const [sources, setSources] = useState<Source[] | null>(null);
  const [sourcesFailed, setSourcesFailed] = useState(false);
  // The link to the balance counts shows only once the editor has published them (#90).
  const [balancePublished, setBalancePublished] = useState(false);
  const saved = useSaved();
  // What hasn't loaded yet. A tab is never mounted again, so it's asked for again whenever
  // About is shown and on "Try again", not only once (#186).
  const missing = useRef({ sources: true, balance: true });

  const load = useCallback(() => {
    const controller = new AbortController();
    if (missing.current.sources) {
      setSourcesFailed(false);
      fetchSources(controller.signal)
        .then((list) => {
          missing.current.sources = false;
          setSources(list);
        })
        .catch(() => setSourcesFailed(!controller.signal.aborted));
    }
    if (missing.current.balance) {
      fetchBalance(controller.signal)
        .then((report) => {
          missing.current.balance = false; // published or not (404): an answer either way
          setBalancePublished(report !== null);
        })
        .catch(() => {}); // unknown: no link for now, and ask again next time
    }
    return () => controller.abort();
  }, []);
  useFocusEffect(load);

  return (
    <ThemedView style={styles.flex}>
      <SafeAreaView edges={['top']} style={styles.flex}>
        {/* automatic: iOS keeps the end clear of the tab bar (see BottomTabInset). */}
        <ScrollView
          contentInsetAdjustmentBehavior="automatic"
          contentContainerStyle={styles.content}>
          <ThemedText type="subtitle">About NoNews</ThemedText>
          <ThemedText themeColor="textSecondary">
            News that matters, without the noise. Fewer stories, chosen with care.
          </ThemedText>

          <Link href="/saved" asChild>
            <Pressable style={({ pressed }) => pressed && styles.pressed}>
              <ThemedView type="backgroundElement" style={styles.commitment}>
                <ThemedText type="smallBold">
                  Saved stories{saved.length > 0 ? ` (${saved.length})` : ''}
                </ThemedText>
                <ThemedText type="small" themeColor="textSecondary">
                  Kept on this device only.
                </ThemedText>
              </ThemedView>
            </Pressable>
          </Link>

          <Link href="/interests" asChild>
            <Pressable style={({ pressed }) => pressed && styles.pressed}>
              <ThemedView type="backgroundElement" style={styles.commitment}>
                <ThemedText type="smallBold">Your interests</ThemedText>
                <ThemedText type="small" themeColor="textSecondary">
                  Topics, sports and region you see first. Nothing is hidden.
                </ThemedText>
              </ThemedView>
            </Pressable>
          </Link>

          <DigestSettings />

          {PRINCIPLES.map(([title, body]) => (
            <View key={title} style={styles.section}>
              <ThemedText type="smallBold">{title}</ThemedText>
              <ThemedText type="small">{body}</ThemedText>
            </View>
          ))}

          <ThemedView type="backgroundElement" style={styles.commitment}>
            <ThemedText type="smallBold">NoNews never optimizes for engagement.</ThemedText>
            <ThemedText type="small">
              No streaks, no “breaking” badges, no endless feed, and no ranking by what keeps you
              scrolling. Stories are ordered by date, the topics you choose, and substance. We count
              whether readers come back each week, “this was useful” and “not for me” taps, whether
              a section had the right amount, and reported problems, never time spent in the app.
              Those counts are anonymous and never change which stories you see first. To count
              returning readers, once a week the app sends only whether it was also opened the week
              before. The only notification is the daily digest, and only if you turn it on.
            </ThemedText>
          </ThemedView>

          <View style={styles.section}>
            <ThemedText type="smallBold">Accountability</ThemedText>
            <ThemedText type="small">
              An AI model applies the public editorial policy; each story’s “Why is this here?”
              shows how it was chosen. A person, the NoNews editor, owns the policy, the source list
              and every reported problem. Corrections are published, never made silently.
            </ThemedText>
            <Link href="/corrections" asChild>
              <Pressable>
                <ThemedText type="linkPrimary">See all corrections</ThemedText>
              </Pressable>
            </Link>
            {balancePublished && (
              <Link href="/balance" asChild>
                <Pressable>
                  <ThemedText type="linkPrimary">See the balance counts</ThemedText>
                </Pressable>
              </Link>
            )}
            <ExternalLink href={POLICY_LINKS.privacy}>
              <ThemedText type="linkPrimary">Privacy policy</ThemedText>
            </ExternalLink>
            {EDITOR_EMAIL && (
              <ExternalLink href={`mailto:${EDITOR_EMAIL}`}>
                <ThemedText type="linkPrimary">Contact the NoNews editor</ThemedText>
              </ExternalLink>
            )}
          </View>

          <SupportCard />

          <ThemedText type="smallBold" style={styles.sourcesHeading}>
            Sources
          </ThemedText>
          {sources === null && !sourcesFailed && (
            <ThemedText type="small" themeColor="textSecondary">
              Loading…
            </ThemedText>
          )}
          {sources === null && sourcesFailed && (
            <View style={styles.row}>
              <ThemedText type="small" themeColor="textSecondary">
                Couldn’t load the source list.
              </ThemedText>
              <Pressable onPress={() => load()} accessibilityRole="button">
                <ThemedText type="linkPrimary">Try again</ThemedText>
              </Pressable>
            </View>
          )}
          {sources?.map((s) => (
            <ThemedView key={s.id} type="backgroundElement" style={styles.sourceRow}>
              <View style={styles.flex}>
                {s.homepage ? (
                  <ExternalLink href={s.homepage as `${string}:${string}`}>
                    <ThemedText type="linkPrimary">{s.name}</ThemedText>
                  </ExternalLink>
                ) : (
                  <ThemedText type="small">{s.name}</ThemedText>
                )}
              </View>
              <SourceKindPill kind={s.kind} />
            </ThemedView>
          ))}
        </ScrollView>
      </SafeAreaView>
    </ThemedView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  content: {
    padding: Spacing.three,
    paddingBottom: BottomTabInset + Spacing.four,
    gap: Spacing.three,
    width: '100%',
    maxWidth: MaxContentWidth,
    alignSelf: 'center',
  },
  section: { gap: Spacing.one },
  pressed: { opacity: 0.75 },
  commitment: { borderRadius: Spacing.three, padding: Spacing.three, gap: Spacing.one },
  sourcesHeading: { marginTop: Spacing.two },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.two, alignItems: 'baseline' },
  sourceRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.two,
    borderRadius: Spacing.three,
    paddingHorizontal: Spacing.three,
    paddingVertical: Spacing.two,
  },
});

import { useEffect, useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { SourceKindPill } from '@/components/article-card';
import { ExternalLink } from '@/components/external-link';
import { SupportCard } from '@/components/support-card';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { BottomTabInset, MaxContentWidth, Spacing } from '@/constants/theme';
import { fetchSources, type Source } from '@/lib/api';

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
  const [sources, setSources] = useState<Source[] | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetchSources(controller.signal)
      .then(setSources)
      .catch(() => setSources([]));
    return () => controller.abort();
  }, []);

  return (
    <ThemedView style={styles.flex}>
      <SafeAreaView edges={['top']} style={styles.flex}>
        <ScrollView contentContainerStyle={styles.content}>
          <ThemedText type="subtitle">About NoNews</ThemedText>
          <ThemedText themeColor="textSecondary">
            News that matters, without the noise. Fewer stories, chosen with care.
          </ThemedText>

          {PRINCIPLES.map(([title, body]) => (
            <View key={title} style={styles.section}>
              <ThemedText type="smallBold">{title}</ThemedText>
              <ThemedText type="small">{body}</ThemedText>
            </View>
          ))}

          <SupportCard />

          <ThemedText type="smallBold" style={styles.sourcesHeading}>
            Sources
          </ThemedText>
          {sources === null && (
            <ThemedText type="small" themeColor="textSecondary">
              Loading…
            </ThemedText>
          )}
          {sources?.length === 0 && (
            <ThemedText type="small" themeColor="textSecondary">
              Couldn’t load the source list.
            </ThemedText>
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
  sourcesHeading: { marginTop: Spacing.two },
  sourceRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.two,
    borderRadius: Spacing.three,
    paddingHorizontal: Spacing.three,
    paddingVertical: Spacing.two,
  },
});

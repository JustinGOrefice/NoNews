import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { ExternalLink } from '@/components/external-link';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Spacing } from '@/constants/theme';
import {
  type Article,
  barNotes,
  categoryInfo,
  CHAMPIONS_LEAGUE,
  COLLEGE_BASKETBALL,
  isResult,
  POLICY_LINKS,
  scoreCredit,
} from '@/lib/api';

/** How the story was chosen: by the editorial policy, or as a final score (#404 for playoffs). */
function chosenNote(article: Article, result: boolean): string {
  if (!result) {
    return 'An AI model applies NoNews’s public editorial policy to every story from the allowlisted sources. It chose this one and wrote the neutral summary from the source’s own text.';
  }
  if (article.source.league === CHAMPIONS_LEAGUE) {
    return 'A knockout final score. NoNews shows these to every reader, since its editorial policy counts international competitions as significant. It comes straight from the game data: no AI chose it or wrote it.';
  }
  if (article.source.league === COLLEGE_BASKETBALL) {
    return 'A final score from the last four rounds of the men’s NCAA tournament. NoNews shows these to every reader, since its editorial policy counts postseason games as significant. It leaves out the earlier rounds, which have too many games to show everyone. It comes straight from the game data: no AI chose it or wrote it.';
  }
  return article.source.postseason
    ? 'A playoff final score. NoNews shows these to every reader, since its editorial policy counts every postseason game as significant. It comes straight from the game data: no AI chose it or wrote it.'
    : 'A regular-season final score. NoNews shows these only to readers who follow one of the teams, so the Sports section stays short for everyone else. It comes straight from the game data: no AI chose it or wrote it.';
}

/** "Why is this here?": how NoNews chose this story, so readers can check it (Philosophy 2.5). */
export function WhyHere({ article }: { article: Article }) {
  const [open, setOpen] = useState(false);
  const section = categoryInfo(article.category);
  const sectionRow: [string, string][] = section
    ? [['Section', `${section.title}: ${section.blurb}`]]
    : [];
  const bar = barNotes(article.category);
  const result = isResult(article);
  const rows: [string, string][] = result
    ? [...sectionRow, ['Score from', scoreCredit(article)]]
    : [
        ...sectionRow,
        ['Substance', `${article.substance} of 5.${bar.substance}`],
        ['Sensationalism', `${article.sensationalism} of 5.${bar.sensationalism}`],
        ...(article.format
          ? [
              [
                'Format',
                article.format === 'long'
                  ? 'Long read, as judged from its headline and summary'
                  : 'Quick update, as judged from its headline and summary',
              ] as [string, string],
            ]
          : []),
        ['Chosen by', article.classified_by ?? 'Unknown model'],
        ['Policy version', article.policy_version ?? 'Unknown'],
      ];

  return (
    <ThemedView type="backgroundElement" style={styles.box}>
      <Pressable
        onPress={() => setOpen(!open)}
        accessibilityRole="button"
        accessibilityState={{ expanded: open }}>
        <ThemedText type="smallBold">{open ? '▾' : '▸'} Why is this here?</ThemedText>
      </Pressable>
      {open && (
        <View style={styles.body}>
          <ThemedText type="small">{chosenNote(article, result)}</ThemedText>
          {rows.map(([label, value]) => (
            <View key={label} style={styles.row}>
              <ThemedText type="small" themeColor="textSecondary" style={styles.label}>
                {label}
              </ThemedText>
              <ThemedText type="small" style={styles.value}>
                {value}
              </ThemedText>
            </View>
          ))}
          <View style={styles.links}>
            <ExternalLink href={POLICY_LINKS.editorial}>
              <ThemedText type="linkPrimary">Editorial policy</ThemedText>
            </ExternalLink>
            <ExternalLink href={POLICY_LINKS.review}>
              <ThemedText type="linkPrimary">Balance standards</ThemedText>
            </ExternalLink>
            <ExternalLink href={POLICY_LINKS.history}>
              <ThemedText type="linkPrimary">Policy history</ThemedText>
            </ExternalLink>
          </View>
        </View>
      )}
    </ThemedView>
  );
}

const styles = StyleSheet.create({
  box: { borderRadius: Spacing.three, padding: Spacing.three, gap: Spacing.two },
  body: { gap: Spacing.two },
  row: { flexDirection: 'row', gap: Spacing.two },
  label: { width: 110 },
  value: { flex: 1 },
  links: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.three },
});

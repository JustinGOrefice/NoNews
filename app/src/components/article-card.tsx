import { Link } from 'expo-router';
import { Pressable, StyleSheet, View } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Spacing } from '@/constants/theme';
import {
  type Article,
  isResult,
  storyDate,
  MAYOR_NOTE,
  otherVersions,
  SOURCE_KIND_LABEL,
  waitingForMayor,
} from '@/lib/api';
import { interestLabel, storyInterests } from '@/lib/interests';
import { useOpened } from '@/lib/opened';

/**
 * `reason` says why personalization placed the story ("Because you follow Health", "Outside your
 * interests"). A story the reader has opened stays where it is, more quietly: its headline in the
 * secondary color and "Read" after the date, so it isn't shown by color alone (#257). A city
 * decision the mayor can still veto says so after the date (#273). "+ 2 more" counts the other
 * outlets that reported the story, not more articles from its own (#382). "Summary by AI" says
 * the headline and summary are NoNews's own, not the outlet's.
 */
export function ArticleCard({ article, reason }: { article: Article; reason?: string | null }) {
  const opened = useOpened(article.id);
  const { outlets } = otherVersions(article);
  return (
    <Link href={{ pathname: '/article/[id]', params: { id: article.id } }} asChild>
      <Pressable style={({ pressed }) => pressed && styles.pressed}>
        <ThemedView type="backgroundElement" style={styles.card}>
          <ThemedText type="small" themeColor="textSecondary">
            {article.source.name}
            {outlets > 0 && ` + ${outlets} more`} · {storyDate(article)}
            {aiNote(article)}
            {article.corrected && ' · Corrected'}
            {waitingForMayor(article) && ` · ${MAYOR_NOTE.title}`}
            {opened && ' · Read'}
          </ThemedText>
          <ThemedText style={styles.headline} themeColor={opened ? 'textSecondary' : undefined}>
            {article.headline}
          </ThemedText>
          <ThemedText type="small" numberOfLines={3}>
            {article.summary}
          </ThemedText>
          <View style={styles.footer}>
            <SourceKindPill kind={article.source.kind} />
            {storyInterests(article)
              .slice(0, 2)
              .map((t) => (
                <ThemedText key={t} type="small" themeColor="textSecondary">
                  {interestLabel(t)}
                </ThemedText>
              ))}
          </View>
          {reason && (
            <ThemedText type="small" themeColor="textSecondary">
              {reason}
            </ThemedText>
          )}
        </ThemedView>
      </Pressable>
    </Link>
  );
}

/**
 * The label on text NoNews wrote: an AI model rewrites every story's headline and summary from
 * the source's own text, except a final score's, which is written from the game data.
 */
export const AI_LABEL = 'Summary by AI';

/** " · Summary by AI", for the line that names a story's source, or nothing for a final score. */
export function aiNote(article: Pick<Article, 'source'>): string {
  return isResult(article) ? '' : ` · ${AI_LABEL}`;
}

export function SourceKindPill({ kind }: { kind: Article['source']['kind'] }) {
  return (
    <ThemedView type="backgroundSelected" style={styles.pill}>
      <ThemedText type="smallBold" style={styles.pillText}>
        {SOURCE_KIND_LABEL[kind]}
      </ThemedText>
    </ThemedView>
  );
}

const styles = StyleSheet.create({
  card: {
    borderRadius: Spacing.three,
    padding: Spacing.three,
    gap: Spacing.two,
  },
  headline: {
    fontSize: 19,
    lineHeight: 25,
    fontWeight: 700,
  },
  footer: {
    flexDirection: 'row',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: Spacing.two,
    marginTop: Spacing.one,
  },
  pill: {
    borderRadius: Spacing.two,
    paddingHorizontal: Spacing.two,
    paddingVertical: Spacing.half,
  },
  pillText: {
    fontSize: 12,
    lineHeight: 16,
  },
  pressed: {
    opacity: 0.75,
  },
});

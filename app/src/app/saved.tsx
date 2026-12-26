import { Link } from 'expo-router';
import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { AI_LABEL } from '@/components/article-card';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { MaxContentWidth, Spacing } from '@/constants/theme';
import { usePageTitle } from '@/hooks/use-page-title';
import { categoryInfo, isResult, storyDate } from '@/lib/api';
import { pausedLine, usePausedSources } from '@/lib/paused';
import { removeSaved, useSaved } from '@/lib/saved';

/**
 * Stories saved on this device, newest first. One from a paused source shows its headline, as a
 * link, and not NoNews's summary of it (#422).
 */
export default function SavedScreen() {
  usePageTitle('Saved stories');
  const saved = useSaved();
  const paused = usePausedSources();
  return (
    <ThemedView style={styles.flex}>
      <ScrollView contentContainerStyle={styles.content}>
        <ThemedText type="small" themeColor="textSecondary">
          Saved stories stay on this device. NoNews doesn’t see what you save.
        </ThemedText>
        {saved.length === 0 && (
          <ThemedText type="small">
            Nothing saved yet. Use “Save” on any story to keep it here.
          </ThemedText>
        )}
        {saved.map((s) => (
          <ThemedView key={s.id} type="backgroundElement" style={styles.card}>
            <Link href={{ pathname: '/article/[id]', params: { id: s.id } }} asChild>
              <Pressable style={({ pressed }) => [styles.story, pressed && styles.pressed]}>
                <ThemedText type="small" themeColor="textSecondary">
                  {[
                    categoryInfo(s.category)?.title,
                    s.source.name,
                    storyDate(s),
                    !isResult(s) && AI_LABEL,
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                </ThemedText>
                <ThemedText type="smallBold">{s.headline}</ThemedText>
                {paused.includes(s.source.id) ? (
                  <ThemedText type="small" themeColor="textSecondary">
                    {pausedLine(s.source)}
                  </ThemedText>
                ) : (
                  <ThemedText type="small" numberOfLines={2}>
                    {s.summary}
                  </ThemedText>
                )}
              </Pressable>
            </Link>
            {/* Outside the link: a story that can't be loaded can still be removed (#187). */}
            <View style={styles.actions}>
              <Pressable
                onPress={() => removeSaved(s.id).catch(() => {})}
                accessibilityRole="button"
                accessibilityLabel={`Remove “${s.headline}” from Saved`}
                hitSlop={8}>
                <ThemedText type="small" themeColor="textSecondary">
                  Remove
                </ThemedText>
              </Pressable>
            </View>
          </ThemedView>
        ))}
      </ScrollView>
    </ThemedView>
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
  card: { borderRadius: Spacing.three, padding: Spacing.three, gap: Spacing.two },
  story: { gap: Spacing.one },
  actions: { flexDirection: 'row', justifyContent: 'flex-end' },
  pressed: { opacity: 0.75 },
});

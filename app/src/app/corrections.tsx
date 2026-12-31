import { Link } from 'expo-router';
import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet } from 'react-native';

import { CorrectionNote } from '@/components/correction-note';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { MaxContentWidth, Spacing } from '@/constants/theme';
import { usePageTitle } from '@/hooks/use-page-title';
import { useTheme } from '@/hooks/use-theme';
import { type CorrectionListing, fetchCorrections } from '@/lib/api';

/** Every public correction and retraction, newest first (Philosophy 2.5). */
export default function CorrectionsScreen() {
  usePageTitle('Corrections');
  const theme = useTheme();
  const [items, setItems] = useState<CorrectionListing[] | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    fetchCorrections(controller.signal)
      .then(setItems)
      .catch(() => {
        if (!controller.signal.aborted) setError(true);
      });
    return () => controller.abort();
  }, []);

  return (
    <ThemedView style={styles.flex}>
      <ScrollView contentContainerStyle={styles.content}>
        <ThemedText type="small" themeColor="textSecondary">
          When a source corrects a story, or NoNews gets something wrong, the change is listed here
          with the earlier wording. Nothing is updated or removed silently. The headlines and
          summaries are NoNews’s own, written by AI.
        </ThemedText>
        {error && <ThemedText type="small">Couldn’t load corrections.</ThemedText>}
        {!error && items === null && <ActivityIndicator color={theme.textSecondary} />}
        {items?.length === 0 && <ThemedText type="small">No corrections so far.</ThemedText>}
        {items?.map((c) => (
          <Link
            key={`${c.article_id}-${c.kind}-${c.at}`}
            href={{ pathname: '/article/[id]', params: { id: c.article_id } }}
            asChild>
            <Pressable style={({ pressed }) => pressed && styles.pressed}>
              <ThemedText type="small" themeColor="textSecondary">
                {c.source.name} · {c.headline || c.before.headline}
              </ThemedText>
              <CorrectionNote correction={c} />
            </Pressable>
          </Link>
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
  pressed: { opacity: 0.75 },
});

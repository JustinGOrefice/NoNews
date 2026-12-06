import { Link } from 'expo-router';
import { Pressable, ScrollView, StyleSheet } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { MaxContentWidth, Spacing } from '@/constants/theme';
import { categoryInfo, formatDate } from '@/lib/api';
import { useSaved } from '@/lib/saved';

/** Stories saved on this device, newest first. */
export default function SavedScreen() {
  const saved = useSaved();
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
          <Link key={s.id} href={{ pathname: '/article/[id]', params: { id: s.id } }} asChild>
            <Pressable style={({ pressed }) => pressed && styles.pressed}>
              <ThemedView type="backgroundElement" style={styles.card}>
                <ThemedText type="small" themeColor="textSecondary">
                  {[categoryInfo(s.category)?.title, s.source.name, formatDate(s.published_at)]
                    .filter(Boolean)
                    .join(' · ')}
                </ThemedText>
                <ThemedText type="smallBold">{s.headline}</ThemedText>
                <ThemedText type="small" numberOfLines={2}>
                  {s.summary}
                </ThemedText>
              </ThemedView>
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
  card: { borderRadius: Spacing.three, padding: Spacing.three, gap: Spacing.one },
  pressed: { opacity: 0.75 },
});

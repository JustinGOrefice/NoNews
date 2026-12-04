import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Spacing } from '@/constants/theme';
import type { Article } from '@/lib/api';
import {
  type Interest,
  type Interests,
  interestLabel,
  storyInterests,
  toggleFollow,
  toggleLess,
  useInterests,
} from '@/lib/interests';

/** A story's topics, sports and teams. Tap one to follow it or see less of it. */
export function StoryTags({ article }: { article: Article }) {
  const interests = useInterests();
  const [open, setOpen] = useState<Interest | null>(null);
  const tags = storyInterests(article);
  if (tags.length === 0) return null;

  const following = open !== null && interests.follow.includes(open);
  const less = open !== null && interests.less.includes(open);

  return (
    <View style={styles.box}>
      <View style={styles.tags}>
        {tags.map((t) => {
          const mark = markFor(t, interests);
          return (
            <Pressable
              key={t}
              onPress={() => setOpen(open === t ? null : t)}
              accessibilityRole="button"
              accessibilityState={{ expanded: open === t }}
              accessibilityHint="Follow this or see less of it">
              <ThemedView
                type={open === t ? 'backgroundSelected' : 'backgroundElement'}
                style={styles.chip}>
                <ThemedText type="small">
                  {interestLabel(t)}
                  {mark}
                </ThemedText>
              </ThemedView>
            </Pressable>
          );
        })}
      </View>
      {open && (
        <ThemedView type="backgroundElement" style={styles.actions}>
          <ThemedText type="small" themeColor="textSecondary">
            {explain(open, following, less)}
          </ThemedText>
          <View style={styles.buttons}>
            <Pressable onPress={() => void toggleFollow(open)} accessibilityRole="button">
              <ThemedText type="linkPrimary">{following ? 'Stop following' : 'Follow'}</ThemedText>
            </Pressable>
            <Pressable onPress={() => void toggleLess(open)} accessibilityRole="button">
              <ThemedText type="linkPrimary">{less ? 'Stop seeing less' : 'See less'}</ThemedText>
            </Pressable>
          </View>
        </ThemedView>
      )}
    </View>
  );
}

function markFor(t: Interest, interests: Interests): string {
  if (interests.follow.includes(t)) return ' ✓';
  return interests.less.includes(t) ? ' –' : '';
}

function explain(t: Interest, following: boolean, less: boolean): string {
  if (following) return `You follow ${interestLabel(t)}: these stories come first.`;
  if (less) return `You see less of ${interestLabel(t)}: these stories come last.`;
  return 'Nothing is ever hidden: following only changes the order.';
}

const styles = StyleSheet.create({
  box: { gap: Spacing.two },
  tags: { flexDirection: 'row', flexWrap: 'wrap', gap: Spacing.two },
  chip: {
    borderRadius: Spacing.three,
    paddingHorizontal: Spacing.two,
    paddingVertical: Spacing.one,
  },
  actions: { borderRadius: Spacing.three, padding: Spacing.three, gap: Spacing.two },
  buttons: { flexDirection: 'row', gap: Spacing.four },
});

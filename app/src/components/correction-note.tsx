import { useState } from 'react';
import { Pressable, StyleSheet } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Spacing } from '@/constants/theme';
import { type Correction, formatDate } from '@/lib/api';

const KIND_LABEL: Record<Correction['kind'], string> = {
  source_correction: 'Corrected by the source',
  editor_correction: 'Corrected by NoNews',
  retraction: 'Retracted',
};

/** One public correction, with the wording readers saw before it. */
export function CorrectionNote({ correction }: { correction: Correction }) {
  const [showBefore, setShowBefore] = useState(false);
  return (
    <ThemedView type="backgroundElement" style={styles.box}>
      <ThemedText type="smallBold">
        {KIND_LABEL[correction.kind]} · {formatDate(correction.at)}
      </ThemedText>
      <ThemedText type="small">{correction.note}</ThemedText>
      {correction.kind !== 'retraction' && (
        <Pressable onPress={() => setShowBefore(!showBefore)} accessibilityRole="button">
          <ThemedText type="small" themeColor="textSecondary">
            {showBefore ? 'Hide' : 'Show'} the earlier wording
          </ThemedText>
        </Pressable>
      )}
      {showBefore && (
        <ThemedView style={styles.before}>
          <ThemedText type="smallBold">{correction.before.headline}</ThemedText>
          <ThemedText type="small">{correction.before.summary}</ThemedText>
          <ThemedText type="small" themeColor="textSecondary">
            {correction.before.why_it_matters}
          </ThemedText>
        </ThemedView>
      )}
    </ThemedView>
  );
}

const styles = StyleSheet.create({
  box: { borderRadius: Spacing.three, padding: Spacing.three, gap: Spacing.one },
  before: { borderRadius: Spacing.two, padding: Spacing.two, gap: Spacing.one },
});

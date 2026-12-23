import { Pressable, StyleSheet } from 'react-native';

import { ExternalLink } from '@/components/external-link';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Spacing } from '@/constants/theme';
import { useTheme } from '@/hooks/use-theme';
import { DONATE_URL, SHOW_DONATE } from '@/lib/support';

/** A calm, one-time ask on the About screen. Never shown inside the feed. */
export function SupportCard() {
  const theme = useTheme();
  if (!SHOW_DONATE || DONATE_URL === null) return null;

  return (
    <ThemedView type="backgroundElement" style={styles.card}>
      <ThemedText type="smallBold">Support NoNews</ThemedText>
      <ThemedText type="small">
        NoNews has no ads, no tracking, and no paywall. Reader donations pay for the servers and the
        AI that filters and rewrites each story. If NoNews is useful to you, you can chip in.
      </ThemedText>
      <ExternalLink href={DONATE_URL} asChild>
        <Pressable
          accessibilityRole="link"
          accessibilityHint="Opens the NoNews donation page on Ko-fi"
          style={({ pressed }) => [
            styles.button,
            { backgroundColor: theme.accent },
            pressed && styles.pressed,
          ]}>
          <ThemedText type="smallBold" themeColor="onAccent">
            Donate on Ko-fi
          </ThemedText>
        </Pressable>
      </ExternalLink>
    </ThemedView>
  );
}

const styles = StyleSheet.create({
  card: {
    gap: Spacing.two,
    borderRadius: Spacing.three,
    padding: Spacing.three,
  },
  button: {
    alignSelf: 'flex-start',
    borderRadius: Spacing.four,
    paddingHorizontal: Spacing.three,
    paddingVertical: Spacing.two,
  },
  pressed: { opacity: 0.7 },
});

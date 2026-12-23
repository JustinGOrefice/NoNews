import { Link } from 'expo-router';
import { Pressable, StyleSheet } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { Spacing } from '@/constants/theme';
import { usePageTitle } from '@/hooks/use-page-title';

/** An address NoNews has no page for: mistyped, or an old link (#384). */
export default function NotFoundScreen() {
  usePageTitle('Page not found');
  return (
    <ThemedView style={styles.center}>
      <ThemedText type="smallBold">Page not found</ThemedText>
      <ThemedText type="small" themeColor="textSecondary" style={styles.text}>
        NoNews has no page at this address.
      </ThemedText>
      {/* dismissTo: back to the tabs beneath this page, rather than a second copy on top. */}
      <Link href="/" dismissTo asChild>
        <Pressable>
          <ThemedText type="linkPrimary">Go to Decisions</ThemedText>
        </Pressable>
      </Link>
    </ThemedView>
  );
}

const styles = StyleSheet.create({
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: Spacing.four,
    gap: Spacing.two,
  },
  text: { textAlign: 'center' },
});

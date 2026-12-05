import {
  TabList,
  type TabListProps,
  Tabs,
  TabSlot,
  TabTrigger,
  type TabTriggerSlotProps,
} from 'expo-router/ui';
import { Pressable, StyleSheet, useWindowDimensions, View } from 'react-native';

import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { MaxContentWidth, Spacing } from '@/constants/theme';

export default function TabLayout() {
  return (
    <Tabs>
      <TabSlot style={{ height: '100%' }} />
      <TabList asChild>
        <CustomTabList>
          <TabTrigger name="index" href="/" asChild>
            <TabButton>Decisions</TabButton>
          </TabTrigger>
          <TabTrigger name="good-news" href="/good-news" asChild>
            <TabButton>Good News</TabButton>
          </TabTrigger>
          <TabTrigger name="deep-dives" href="/deep-dives" asChild>
            <TabButton>Deep Dives</TabButton>
          </TabTrigger>
          <TabTrigger name="sports" href="/sports" asChild>
            <TabButton>Sports</TabButton>
          </TabTrigger>
          <TabTrigger name="about" href="/about" asChild>
            <TabButton>About</TabButton>
          </TabTrigger>
        </CustomTabList>
      </TabList>
    </Tabs>
  );
}

/** Phone-width browsers: the tabs must fit, or wrap, so every one can be tapped. */
const NARROW = 520;

function useNarrow(): boolean {
  return useWindowDimensions().width < NARROW;
}

// The trigger passes a ref typed for View, which Pressable rejects. Tabs work without it.
function TabButton({ children, isFocused, ...props }: Omit<TabTriggerSlotProps, 'ref'>) {
  const narrow = useNarrow();
  return (
    <Pressable {...props} style={({ pressed }) => pressed && styles.pressed}>
      <ThemedView
        type={isFocused ? 'backgroundSelected' : 'backgroundElement'}
        style={[styles.tabButtonView, narrow && styles.tabButtonNarrow]}>
        <ThemedText type="small" themeColor={isFocused ? 'text' : 'textSecondary'}>
          {children}
        </ThemedText>
      </ThemedView>
    </Pressable>
  );
}

function CustomTabList(props: TabListProps) {
  const narrow = useNarrow();
  return (
    <View {...props} style={[styles.tabListContainer, narrow && styles.tabListNarrow]}>
      <ThemedView
        type="backgroundElement"
        style={[styles.innerContainer, narrow && styles.innerNarrow]}>
        {!narrow && (
          <ThemedText type="smallBold" style={styles.brandText}>
            NoNews
          </ThemedText>
        )}
        {props.children}
      </ThemedView>
    </View>
  );
}

const styles = StyleSheet.create({
  tabListContainer: {
    position: 'absolute',
    bottom: 0,
    width: '100%',
    padding: Spacing.three,
    justifyContent: 'center',
    alignItems: 'center',
    flexDirection: 'row',
  },
  innerContainer: {
    paddingVertical: Spacing.two,
    paddingHorizontal: Spacing.four,
    borderRadius: Spacing.five,
    flexDirection: 'row',
    alignItems: 'center',
    flexWrap: 'wrap',
    flexGrow: 1,
    // React Native items don't shrink by default: without this the row overflows the screen
    // instead of wrapping, and the last tabs can't be reached.
    flexShrink: 1,
    gap: Spacing.two,
    maxWidth: MaxContentWidth,
  },
  tabListNarrow: {
    padding: Spacing.two,
  },
  innerNarrow: {
    paddingHorizontal: Spacing.two,
    justifyContent: 'center',
    gap: Spacing.one,
  },
  brandText: {
    marginRight: 'auto',
  },
  pressed: {
    opacity: 0.7,
  },
  tabButtonView: {
    paddingVertical: Spacing.one,
    paddingHorizontal: Spacing.three,
    borderRadius: Spacing.three,
  },
  tabButtonNarrow: {
    paddingHorizontal: Spacing.two,
  },
});

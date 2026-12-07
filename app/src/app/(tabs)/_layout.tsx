import { NativeTabs } from 'expo-router/native-tabs';
import { useColorScheme } from 'react-native';

import { Colors } from '@/constants/theme';

// On Android the `md` icons below are drawn by the expo-symbols package. Nothing imports it: Expo
// Router loads it if it's installed, and the tabs throw without it. So it stays in package.json,
// with expo-font, which it needs.
export default function TabLayout() {
  const scheme = useColorScheme();
  const colors = Colors[scheme === 'dark' ? 'dark' : 'light'];

  return (
    // disableTransparentOnScrollEdge: on iOS 18 and earlier the tab bar turns transparent when it
    // thinks the screen is scrolled to its end, and it can't tell with our screens' lists (inside
    // a SafeAreaView, and FlatList), so it stayed transparent and text showed through it. iOS 26
    // draws its own tab bar and ignores this.
    <NativeTabs
      disableTransparentOnScrollEdge
      backgroundColor={colors.background}
      indicatorColor={colors.backgroundElement}
      labelStyle={{ selected: { color: colors.text } }}
      // The selected tab's icon, which is otherwise the system's blue; it matches its label.
      tintColor={colors.text}>
      <NativeTabs.Trigger name="index">
        <NativeTabs.Trigger.Label>Decisions</NativeTabs.Trigger.Label>
        <NativeTabs.Trigger.Icon
          sf={{ default: 'building.columns', selected: 'building.columns.fill' }}
          md="account_balance"
        />
      </NativeTabs.Trigger>

      <NativeTabs.Trigger name="good-news">
        <NativeTabs.Trigger.Label>Good News</NativeTabs.Trigger.Label>
        <NativeTabs.Trigger.Icon sf={{ default: 'leaf', selected: 'leaf.fill' }} md="eco" />
      </NativeTabs.Trigger>

      <NativeTabs.Trigger name="deep-dives">
        <NativeTabs.Trigger.Label>Deep Dives</NativeTabs.Trigger.Label>
        <NativeTabs.Trigger.Icon sf={{ default: 'book', selected: 'book.fill' }} md="menu_book" />
      </NativeTabs.Trigger>

      <NativeTabs.Trigger name="sports">
        <NativeTabs.Trigger.Label>Sports</NativeTabs.Trigger.Label>
        <NativeTabs.Trigger.Icon
          sf={{ default: 'trophy', selected: 'trophy.fill' }}
          md="emoji_events"
        />
      </NativeTabs.Trigger>

      <NativeTabs.Trigger name="about">
        <NativeTabs.Trigger.Label>About</NativeTabs.Trigger.Label>
        <NativeTabs.Trigger.Icon
          sf={{ default: 'info.circle', selected: 'info.circle.fill' }}
          md="info"
        />
      </NativeTabs.Trigger>
    </NativeTabs>
  );
}

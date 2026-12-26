import { DarkTheme, DefaultTheme, Stack, ThemeProvider } from 'expo-router';
import { useEffect } from 'react';
import { AppState, useColorScheme } from 'react-native';

import { checkIn } from '@/lib/checkin';

// A story or screen opened by its address (a link to the web version, a reload) gets the tabs
// beneath it, so it has a way back to the rest of NoNews.
export const unstable_settings = { anchor: '(tabs)' };

export default function RootLayout() {
  const colorScheme = useColorScheme();
  useEffect(() => {
    void checkIn();
    const sub = AppState.addEventListener('change', (state) => {
      if (state === 'active') void checkIn();
    });
    return () => sub.remove();
  }, []);
  return (
    <ThemeProvider value={colorScheme === 'dark' ? DarkTheme : DefaultTheme}>
      {/* A pushed screen's back button is only the arrow: iOS would otherwise show the title of
          the screen behind it, "(tabs)" for the tabs. Their title is for the menu that a long press
          on the back button opens. */}
      <Stack screenOptions={{ headerBackButtonDisplayMode: 'minimal' }}>
        <Stack.Screen name="(tabs)" options={{ headerShown: false, title: 'NoNews' }} />
        <Stack.Screen name="corrections" options={{ title: 'Corrections' }} />
        <Stack.Screen name="balance" options={{ title: 'Balance' }} />
        <Stack.Screen name="saved" options={{ title: 'Saved stories' }} />
        <Stack.Screen name="interests" options={{ title: 'Your interests' }} />
        <Stack.Screen name="licences" options={{ title: 'Open-source licences' }} />
        <Stack.Screen name="article/[id]" options={{ title: '' }} />
        <Stack.Screen name="+not-found" options={{ title: '' }} />
      </Stack>
    </ThemeProvider>
  );
}

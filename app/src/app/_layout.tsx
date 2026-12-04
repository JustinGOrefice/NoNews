import { DarkTheme, DefaultTheme, Stack, ThemeProvider } from 'expo-router';
import { useEffect } from 'react';
import { AppState, useColorScheme } from 'react-native';

import { checkIn } from '@/lib/checkin';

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
      <Stack>
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen name="corrections" options={{ title: 'Corrections' }} />
        <Stack.Screen name="saved" options={{ title: 'Saved stories' }} />
        <Stack.Screen name="interests" options={{ title: 'Your interests' }} />
        <Stack.Screen
          name="article/[id]"
          options={{ title: '', headerBackButtonDisplayMode: 'minimal' }}
        />
      </Stack>
    </ThemeProvider>
  );
}

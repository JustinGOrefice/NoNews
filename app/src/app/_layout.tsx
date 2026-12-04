import { DarkTheme, DefaultTheme, Stack, ThemeProvider } from 'expo-router';
import { useColorScheme } from 'react-native';

export default function RootLayout() {
  const colorScheme = useColorScheme();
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

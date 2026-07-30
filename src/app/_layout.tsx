import { DefaultTheme, Stack, ThemeProvider } from 'expo-router';
import { StatusBar } from 'react-native';

// Light mode only for MVP — bold flat colors read best in light.
export default function RootLayout() {
  return (
    <ThemeProvider value={DefaultTheme}>
      <StatusBar barStyle="dark-content" />
      <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: '#FAF6EE' } }}>
        <Stack.Screen name="(tabs)" />
        <Stack.Screen name="onboarding" options={{ gestureEnabled: false }} />
        <Stack.Screen name="lesson/[id]" options={{ gestureEnabled: false, animation: 'slide_from_bottom' }} />
      </Stack>
    </ThemeProvider>
  );
}

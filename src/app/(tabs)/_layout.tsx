import { Redirect, Tabs } from 'expo-router';
import { ColorValue, Text } from 'react-native';

import { useHydrated, useProgress } from '@/store/useProgress';
import { colors, fonts } from '@/theme';

function TabGlyph({ glyph, color }: { glyph: string; color: ColorValue }) {
  return <Text style={{ fontSize: 16, color, fontFamily: fonts.serif }}>{glyph}</Text>;
}

export default function TabsLayout() {
  const hydrated = useHydrated();
  const hasOnboarded = useProgress((s) => s.hasOnboarded);

  if (!hydrated) return null; // wait for AsyncStorage before deciding where to send them
  if (!hasOnboarded) return <Redirect href="/onboarding" />;

  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.green,
        tabBarInactiveTintColor: colors.inkFaint,
        tabBarLabelStyle: {
          fontFamily: fonts.sans,
          fontWeight: '700',
          fontSize: 10.5,
          letterSpacing: 1.4,
          textTransform: 'uppercase',
        },
        tabBarStyle: {
          backgroundColor: colors.paper,
          borderTopWidth: 1,
          borderTopColor: colors.hairline,
        },
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: 'Journey',
          tabBarIcon: ({ color }) => <TabGlyph glyph="❖" color={color} />,
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: 'Record',
          tabBarIcon: ({ color }) => <TabGlyph glyph="✦" color={color} />,
        }}
      />
    </Tabs>
  );
}

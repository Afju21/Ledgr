import { StyleSheet, Text, View } from 'react-native';

import { colors, fonts } from '@/theme';

interface Props {
  label: string;
  value: string | number;
  accent?: string;
}

/** Quiet header stat: small-caps label over a serif numeral. */
export function StatPill({ label, value, accent = colors.ink }: Props) {
  return (
    <View style={styles.pill}>
      <Text style={styles.label}>{label}</Text>
      <Text style={[styles.value, { color: accent }]}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  pill: { alignItems: 'center', gap: 1 },
  label: {
    fontFamily: fonts.sans,
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 1.4,
    textTransform: 'uppercase',
    color: colors.inkFaint,
  },
  value: { fontFamily: fonts.serif, fontSize: 19, fontWeight: '600' },
});

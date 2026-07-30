import { StyleSheet, Text, View } from 'react-native';

import { colors, fonts, spacing } from '@/theme';

const NUMERALS = ['I', 'II', 'III', 'IV', 'V', 'VI'];

interface Props {
  index: number; // 0-based chapter index
  title: string;
  description: string;
  locked?: boolean;
}

/** Chapter divider: hairline rules flanking a small-caps heading, serif title beneath. */
export function ChapterHeader({ index, title, description, locked }: Props) {
  return (
    <View style={[styles.wrap, locked && { opacity: 0.45 }]}>
      <View style={styles.ruleRow}>
        <View style={styles.rule} />
        <Text style={styles.kicker}>Chapter {NUMERALS[index] ?? index + 1}</Text>
        <View style={styles.rule} />
      </View>
      <Text style={styles.title}>{title}</Text>
      <Text style={styles.description}>{description}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    alignItems: 'center',
    gap: spacing.xs,
    paddingVertical: spacing.lg,
    paddingHorizontal: spacing.md,
  },
  ruleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    alignSelf: 'stretch',
  },
  rule: { flex: 1, height: 1, backgroundColor: colors.hairlineDark },
  kicker: {
    fontFamily: fonts.sans,
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 2.2,
    textTransform: 'uppercase',
    color: colors.brass,
  },
  title: {
    fontFamily: fonts.serif,
    fontSize: 24,
    fontWeight: '700',
    color: colors.ink,
    marginTop: spacing.xs,
  },
  description: {
    fontFamily: fonts.serif,
    fontSize: 14.5,
    fontStyle: 'italic',
    color: colors.inkSoft,
    textAlign: 'center',
    lineHeight: 21,
  },
});

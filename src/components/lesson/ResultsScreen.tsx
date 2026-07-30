import { StyleSheet, Text, View } from 'react-native';
import Animated, { FadeIn, FadeInDown } from 'react-native-reanimated';

import { colors, fonts, radius, spacing } from '@/theme';
import { enterAnim } from '@/utils/anim';

import { Button } from '../ui/Button';
import { Confetti } from './Confetti';

interface Props {
  lessonTitle: string;
  xpEarned: number;
  perfect: boolean;
  streak: number;
  streakExtended: boolean;
  onDone: () => void;
}

export function ResultsScreen({ lessonTitle, xpEarned, perfect, streak, streakExtended, onDone }: Props) {
  return (
    <View style={styles.container}>
      <Confetti />

      <Animated.View entering={enterAnim(FadeIn.delay(100))} style={styles.seal}>
        <Text style={styles.sealMark}>✦</Text>
      </Animated.View>

      <Animated.Text entering={enterAnim(FadeInDown.delay(250))} style={styles.kicker}>
        {perfect ? 'A flawless account' : 'Lesson complete'}
      </Animated.Text>
      <Animated.Text entering={enterAnim(FadeInDown.delay(350))} style={styles.title}>
        {lessonTitle}
      </Animated.Text>

      <Animated.View entering={enterAnim(FadeInDown.delay(500))} style={styles.ledger}>
        <View style={styles.ledgerRow}>
          <Text style={styles.ledgerLabel}>Experience earned</Text>
          <Text style={styles.ledgerValue}>+{xpEarned}</Text>
        </View>
        <View style={styles.ledgerDivider} />
        <View style={styles.ledgerRow}>
          <Text style={styles.ledgerLabel}>Day streak</Text>
          <Text style={styles.ledgerValue}>{streak}</Text>
        </View>
        {perfect && (
          <>
            <View style={styles.ledgerDivider} />
            <View style={styles.ledgerRow}>
              <Text style={styles.ledgerLabel}>Perfect bonus</Text>
              <Text style={[styles.ledgerValue, { color: colors.brass }]}>included</Text>
            </View>
          </>
        )}
      </Animated.View>

      {streakExtended && (
        <Animated.Text entering={enterAnim(FadeInDown.delay(650))} style={styles.note}>
          {streak === 1
            ? 'Your streak begins today. Return tomorrow to keep it.'
            : `${streak} days running. Return tomorrow to keep it.`}
        </Animated.Text>
      )}

      <View style={styles.buttonWrap}>
        <Button label="Continue" onPress={onDone} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing.lg,
    gap: spacing.sm,
  },
  seal: {
    width: 72,
    height: 72,
    borderRadius: 36,
    borderWidth: 1.5,
    borderColor: colors.brass,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: spacing.sm,
  },
  sealMark: { fontSize: 28, color: colors.brass },
  kicker: {
    fontFamily: fonts.sans,
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 2,
    textTransform: 'uppercase',
    color: colors.inkFaint,
  },
  title: { fontFamily: fonts.serif, fontSize: 26, fontWeight: '700', color: colors.ink, textAlign: 'center' },
  ledger: {
    alignSelf: 'stretch',
    backgroundColor: colors.card,
    borderWidth: 1,
    borderColor: colors.hairline,
    borderRadius: radius.lg,
    paddingHorizontal: spacing.lg,
    marginTop: spacing.lg,
  },
  ledgerRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 14,
  },
  ledgerDivider: { height: 1, backgroundColor: colors.hairline },
  ledgerLabel: { fontFamily: fonts.sans, fontSize: 14, fontWeight: '600', color: colors.inkSoft },
  ledgerValue: { fontFamily: fonts.serif, fontSize: 20, fontWeight: '600', color: colors.ink },
  note: {
    fontFamily: fonts.serif,
    fontSize: 15,
    fontStyle: 'italic',
    color: colors.inkSoft,
    textAlign: 'center',
    marginTop: spacing.sm,
  },
  buttonWrap: { alignSelf: 'stretch', marginTop: spacing.xl },
});

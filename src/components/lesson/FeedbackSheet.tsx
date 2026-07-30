import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Animated, { SlideInDown } from 'react-native-reanimated';

import { colors, fonts, radius, spacing } from '@/theme';
import { enterAnim } from '@/utils/anim';

import { Button } from '../ui/Button';

interface Props {
  correct: boolean;
  explanation: string;
  isLastCorrect: boolean;
  onContinue: () => void;
}

const CORRECT_TITLES = ['Correct', 'Well judged', 'Precisely'];
const WRONG_TITLES = ['Not quite', 'A near miss', 'Worth knowing'];

/** Calm verdict panel: ivory sheet, thin rule in the verdict color, serif explanation. */
export function FeedbackSheet({ correct, explanation, isLastCorrect, onContinue }: Props) {
  // Pick once on mount so re-renders don't shuffle the title mid-display.
  const [title] = useState(() => {
    const titles = correct ? CORRECT_TITLES : WRONG_TITLES;
    return titles[Math.floor(Math.random() * titles.length)];
  });
  const verdictColor = correct ? colors.correct : colors.wrong;

  return (
    <Animated.View entering={enterAnim(SlideInDown.springify().damping(22))} style={styles.sheet}>
      <View style={[styles.rule, { backgroundColor: verdictColor }]} />
      <Text style={[styles.title, { color: verdictColor }]}>{title}</Text>
      <Text style={styles.explanation}>{explanation}</Text>
      <View style={styles.buttonWrap}>
        <Button label={isLastCorrect ? 'Finish' : 'Continue'} onPress={onContinue} />
      </View>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  sheet: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: colors.card,
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    borderTopWidth: 1,
    borderColor: colors.hairline,
    padding: spacing.lg,
    paddingBottom: spacing.xl,
    gap: spacing.sm,
    shadowColor: colors.ink,
    shadowOpacity: 0.08,
    shadowRadius: 16,
    shadowOffset: { width: 0, height: -4 },
    elevation: 8,
  },
  rule: { width: 44, height: 3, borderRadius: 2, marginBottom: spacing.xs },
  title: {
    fontFamily: fonts.sans,
    fontSize: 13,
    fontWeight: '700',
    letterSpacing: 1.8,
    textTransform: 'uppercase',
  },
  explanation: {
    fontFamily: fonts.serif,
    fontSize: 16.5,
    lineHeight: 24,
    color: colors.ink,
  },
  buttonWrap: { marginTop: spacing.md },
});

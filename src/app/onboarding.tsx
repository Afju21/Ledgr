import { router } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Animated, { FadeIn } from 'react-native-reanimated';
import { SafeAreaView } from 'react-native-safe-area-context';

import { ChoiceButton } from '@/components/lesson/ChoiceButton';
import { Button } from '@/components/ui/Button';
import { useProgress } from '@/store/useProgress';
import { colors, fonts, spacing } from '@/theme';
import { enterAnim } from '@/utils/anim';

const GOALS = [
  'Stop living paycheck to paycheck',
  'Save my first $1,000',
  'Get ready for credit and bigger goals',
  'Simply get smarter with money',
];

export default function Onboarding() {
  const [step, setStep] = useState(0);
  const [goalIndex, setGoalIndex] = useState<number | null>(null);
  const completeOnboarding = useProgress((s) => s.completeOnboarding);

  const finish = () => {
    completeOnboarding(GOALS[goalIndex ?? 3]);
    router.replace('/');
  };

  return (
    <SafeAreaView style={styles.screen}>
      {step === 0 && (
        <Animated.View entering={enterAnim(FadeIn)} style={styles.step}>
          <View style={styles.seal}>
            <Text style={styles.sealMark}>✦</Text>
          </View>
          <Text style={styles.wordmark}>FinLit</Text>
          <Text style={styles.title}>Master your money,{'\n'}a few minutes a day.</Text>
          <Text style={styles.subtitle}>
            Short lessons on budgeting, saving, credit, and getting paid right — written for real life,
            in plain language.
          </Text>
          <View style={styles.buttonWrap}>
            <Button label="Begin" onPress={() => setStep(1)} />
          </View>
        </Animated.View>
      )}

      {step === 1 && (
        <Animated.View entering={enterAnim(FadeIn)} style={styles.step}>
          <Text style={styles.kicker}>Before we start</Text>
          <Text style={styles.title}>What brings you here?</Text>
          <View style={styles.goals}>
            {GOALS.map((goal, i) => (
              <ChoiceButton
                key={goal}
                label={goal}
                state={goalIndex === i ? 'selected' : 'idle'}
                onPress={() => setGoalIndex(i)}
              />
            ))}
          </View>
          <View style={styles.buttonWrap}>
            <Button label="Continue" onPress={() => setStep(2)} disabled={goalIndex === null} />
          </View>
        </Animated.View>
      )}

      {step === 2 && (
        <Animated.View entering={enterAnim(FadeIn)} style={styles.step}>
          <Text style={styles.kicker}>One more thing</Text>
          <Text style={styles.title}>No account.{'\n'}No lectures.</Text>
          <Text style={styles.subtitle}>
            Your progress is kept on your phone, automatically. The first lesson takes about two
            minutes.
          </Text>
          <View style={styles.buttonWrap}>
            <Button label="Start the first lesson" onPress={finish} />
          </View>
        </Animated.View>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.paper },
  step: { flex: 1, padding: spacing.xl, justifyContent: 'center', gap: spacing.md },
  seal: {
    width: 64,
    height: 64,
    borderRadius: 32,
    borderWidth: 1.5,
    borderColor: colors.brass,
    alignItems: 'center',
    justifyContent: 'center',
    alignSelf: 'center',
  },
  sealMark: { fontSize: 24, color: colors.brass },
  wordmark: {
    fontFamily: fonts.serif,
    fontSize: 18,
    fontWeight: '700',
    color: colors.green,
    textAlign: 'center',
    letterSpacing: 3,
    textTransform: 'uppercase',
  },
  kicker: {
    fontFamily: fonts.sans,
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 2,
    textTransform: 'uppercase',
    color: colors.brass,
    textAlign: 'center',
  },
  title: {
    fontFamily: fonts.serif,
    fontSize: 30,
    fontWeight: '700',
    color: colors.ink,
    textAlign: 'center',
    lineHeight: 38,
  },
  subtitle: {
    fontFamily: fonts.serif,
    fontSize: 16.5,
    color: colors.inkSoft,
    textAlign: 'center',
    lineHeight: 25,
  },
  goals: { gap: spacing.sm + 2, marginTop: spacing.sm },
  buttonWrap: { marginTop: spacing.lg },
});

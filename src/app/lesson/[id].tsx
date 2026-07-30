import * as Haptics from 'expo-haptics';
import { router, useLocalSearchParams } from 'expo-router';
import { useMemo, useState } from 'react';
import { Alert, KeyboardAvoidingView, Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { FeedbackSheet } from '@/components/lesson/FeedbackSheet';
import { ProgressBar } from '@/components/lesson/ProgressBar';
import { QuestionView, correctIndexFor } from '@/components/lesson/QuestionView';
import { ResultsScreen } from '@/components/lesson/ResultsScreen';
import { Button } from '@/components/ui/Button';
import { getLesson } from '@/content';
import type { Question } from '@/content/schema';
import { useProgress } from '@/store/useProgress';
import { colors, fonts, spacing } from '@/theme';

const PERFECT_BONUS = 10;

function isNumericCorrect(question: Question & { type: 'numeric' }, raw: string): boolean {
  const parsed = parseFloat(raw.replace(',', '.'));
  if (Number.isNaN(parsed)) return false;
  const decimals = question.decimals ?? 0;
  const factor = 10 ** decimals;
  return Math.round(parsed * factor) === Math.round(question.answer * factor);
}

export default function LessonScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const found = useMemo(() => getLesson(id), [id]);

  const hearts = useProgress((s) => s.hearts);
  const loseHeart = useProgress((s) => s.loseHeart);
  const completeLesson = useProgress((s) => s.completeLesson);

  const total = found?.lesson.questions.length ?? 0;

  // Queue of question indices; wrong answers recycle to the end.
  const [queue, setQueue] = useState<number[]>(() => Array.from({ length: total }, (_, i) => i));
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null);
  const [numericValue, setNumericValue] = useState('');
  const [graded, setGraded] = useState<{ correct: boolean } | null>(null);
  const [missedAny, setMissedAny] = useState(false);
  const [results, setResults] = useState<{ xp: number; streak: number; streakExtended: boolean } | null>(null);
  const [outOfHearts, setOutOfHearts] = useState(false);

  if (!found) {
    return (
      <SafeAreaView style={styles.screen}>
        <Text style={styles.missing}>Lesson not found.</Text>
        <Button label="Back" onPress={() => router.back()} />
      </SafeAreaView>
    );
  }

  const { lesson } = found;
  const question = queue.length > 0 ? lesson.questions[queue[0]] : null;
  const progress = (total - queue.length) / total;
  const hasAnswer = question?.type === 'numeric' ? numericValue.trim() !== '' : selectedIndex !== null;

  const check = () => {
    if (!question) return;
    const correct =
      question.type === 'numeric'
        ? isNumericCorrect(question, numericValue)
        : selectedIndex === correctIndexFor(question);

    if (correct) {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    } else {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
      setMissedAny(true);
      loseHeart();
    }
    setGraded({ correct });
  };

  const advance = () => {
    if (!question || !graded) return;

    if (!graded.correct && hearts <= 0) {
      setOutOfHearts(true);
      return;
    }

    const rest = queue.slice(1);
    const nextQueue = graded.correct ? rest : [...rest, queue[0]];

    if (nextQueue.length === 0) {
      const perfect = !missedAny;
      const xp = lesson.xpReward + (perfect ? PERFECT_BONUS : 0);
      const { streak, streakExtended } = completeLesson(lesson.id, xp);
      setResults({ xp, streak, streakExtended });
    }

    setQueue(nextQueue);
    setSelectedIndex(null);
    setNumericValue('');
    setGraded(null);
  };

  const confirmQuit = () => {
    Alert.alert('Leave this lesson?', 'Progress in this lesson will not be kept.', [
      { text: 'Stay', style: 'cancel' },
      { text: 'Leave', style: 'destructive', onPress: () => router.back() },
    ]);
  };

  if (results) {
    return (
      <SafeAreaView style={styles.screen}>
        <ResultsScreen
          lessonTitle={lesson.title}
          xpEarned={results.xp}
          perfect={!missedAny}
          streak={results.streak}
          streakExtended={results.streakExtended}
          onDone={() => router.back()}
        />
      </SafeAreaView>
    );
  }

  if (outOfHearts) {
    return (
      <SafeAreaView style={styles.screen}>
        <View style={styles.centered}>
          <Text style={styles.deadMark}>♥</Text>
          <Text style={styles.deadTitle}>Out of hearts</Text>
          <Text style={styles.deadText}>
            Hearts restore tomorrow. Return then to finish this lesson — your streak will keep.
          </Text>
          <View style={styles.deadButton}>
            <Button label="Back to the journey" variant="outline" onPress={() => router.back()} />
          </View>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.screen} edges={['top', 'left', 'right']}>
      <View style={styles.header}>
        <Pressable onPress={confirmQuit} hitSlop={12}>
          <Text style={styles.close}>✕</Text>
        </Pressable>
        <ProgressBar progress={progress} />
        <Text style={styles.hearts}>♥ {hearts}</Text>
      </View>

      <KeyboardAvoidingView
        style={styles.body}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        keyboardVerticalOffset={40}
      >
        {question && (
          <QuestionView
            question={question}
            selectedIndex={selectedIndex}
            numericValue={numericValue}
            onSelect={setSelectedIndex}
            onNumericChange={setNumericValue}
            graded={graded}
          />
        )}

        {!graded && (
          <View style={styles.checkWrap}>
            <Button label="Check" onPress={check} disabled={!hasAnswer} />
          </View>
        )}
      </KeyboardAvoidingView>

      {graded && question && (
        <FeedbackSheet
          correct={graded.correct}
          explanation={question.explanation}
          isLastCorrect={graded.correct && queue.length === 1}
          onContinue={advance}
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.paper },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.md,
  },
  close: { fontSize: 20, fontWeight: '600', color: colors.inkFaint },
  hearts: { fontFamily: fonts.serif, fontSize: 17, fontWeight: '600', color: colors.wrong },
  body: {
    flex: 1,
    padding: spacing.lg,
    justifyContent: 'space-between',
  },
  checkWrap: { paddingBottom: spacing.md },
  centered: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing.xl,
    gap: spacing.md,
  },
  deadMark: { fontSize: 44, color: colors.wrong },
  deadTitle: { fontFamily: fonts.serif, fontSize: 25, fontWeight: '700', color: colors.ink },
  deadText: {
    fontFamily: fonts.serif,
    fontSize: 16,
    color: colors.inkSoft,
    textAlign: 'center',
    lineHeight: 24,
  },
  deadButton: { alignSelf: 'stretch', marginTop: spacing.md },
  missing: { fontFamily: fonts.serif, fontSize: 18, textAlign: 'center', margin: spacing.xl, color: colors.ink },
});

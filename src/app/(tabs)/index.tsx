import { router, useFocusEffect } from 'expo-router';
import { useCallback } from 'react';
import { Alert, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { PathNode, NodeState } from '@/components/path/PathNode';
import { ChapterHeader } from '@/components/path/UnitHeader';
import { StatPill } from '@/components/ui/StatPill';
import { units } from '@/content';
import { displayStreak, useProgress } from '@/store/useProgress';
import { colors, fonts, spacing } from '@/theme';

export default function JourneyScreen() {
  const completedLessons = useProgress((s) => s.completedLessons);
  const xp = useProgress((s) => s.xp);
  const hearts = useProgress((s) => s.hearts);
  const streak = useProgress((s) => s.streak);
  const lastCompletedOn = useProgress((s) => s.lastCompletedOn);
  const refreshHearts = useProgress((s) => s.refreshHearts);

  useFocusEffect(
    useCallback(() => {
      refreshHearts();
    }, [refreshHearts])
  );

  // Lessons unlock strictly in order across the whole journey.
  const allLessons = units.flatMap((u) => u.lessons);
  const currentGlobalIndex = allLessons.findIndex((l) => !completedLessons.includes(l.id));

  const stateFor = (lessonId: string): NodeState => {
    if (completedLessons.includes(lessonId)) return 'completed';
    const globalIndex = allLessons.findIndex((l) => l.id === lessonId);
    return globalIndex === currentGlobalIndex ? 'current' : 'locked';
  };

  const openLesson = (lessonId: string) => {
    const state = stateFor(lessonId);
    if (state === 'locked') {
      Alert.alert('Not yet', 'Complete the previous lessons to unlock this one.');
      return;
    }
    if (hearts <= 0) {
      Alert.alert('Out of hearts', 'Hearts restore tomorrow. Return then to continue.');
      return;
    }
    router.push(`/lesson/${lessonId}`);
  };

  return (
    <SafeAreaView style={styles.screen} edges={['top', 'left', 'right']}>
      <View style={styles.topBar}>
        <Text style={styles.wordmark}>FinLit</Text>
        <View style={styles.stats}>
          <StatPill label="Streak" value={displayStreak(streak, lastCompletedOn)} accent={colors.brass} />
          <StatPill label="XP" value={xp} />
          <StatPill label="Hearts" value={hearts} accent={colors.wrong} />
        </View>
      </View>

      <ScrollView contentContainerStyle={styles.scroll} showsVerticalScrollIndicator={false}>
        {units.map((unit, unitIndex) => {
          const chapterLocked =
            unitIndex > 0 &&
            !units[unitIndex - 1].lessons.every((l) => completedLessons.includes(l.id));
          return (
            <View key={unit.id}>
              <ChapterHeader
                index={unitIndex}
                title={unit.title}
                description={unit.description}
                locked={chapterLocked}
              />
              {unit.lessons.map((lesson, i) => (
                <PathNode
                  key={lesson.id}
                  number={i + 1}
                  title={lesson.title}
                  tagline={lesson.tagline}
                  state={stateFor(lesson.id)}
                  isTrial={lesson.isBoss}
                  isLastInChapter={i === unit.lessons.length - 1}
                  onPress={() => openLesson(lesson.id)}
                />
              ))}
            </View>
          );
        })}
        <Text style={styles.colophon}>— more chapters to come —</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.paper },
  topBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.sm,
    borderBottomWidth: 1,
    borderBottomColor: colors.hairline,
  },
  wordmark: {
    fontFamily: fonts.serif,
    fontSize: 21,
    fontWeight: '700',
    color: colors.green,
    letterSpacing: 0.5,
  },
  stats: { flexDirection: 'row', gap: spacing.lg },
  scroll: { paddingBottom: spacing.xxl },
  colophon: {
    fontFamily: fonts.serif,
    fontSize: 13,
    fontStyle: 'italic',
    color: colors.inkFaint,
    textAlign: 'center',
    marginTop: spacing.lg,
  },
});

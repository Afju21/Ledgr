import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { units } from '@/content';
import { displayStreak, useProgress } from '@/store/useProgress';
import { colors, fonts, radius, spacing } from '@/theme';

/** Last 7 calendar days as YYYY-MM-DD, oldest first. */
function last7Days(): { key: string; label: string }[] {
  const days: { key: string; label: string }[] = [];
  const labels = ['S', 'M', 'T', 'W', 'T', 'F', 'S'];
  for (let i = 6; i >= 0; i--) {
    const d = new Date();
    d.setDate(d.getDate() - i);
    const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    days.push({ key, label: labels[d.getDay()] });
  }
  return days;
}

export default function RecordScreen() {
  const xp = useProgress((s) => s.xp);
  const streak = useProgress((s) => s.streak);
  const lastCompletedOn = useProgress((s) => s.lastCompletedOn);
  const completedLessons = useProgress((s) => s.completedLessons);
  const activeDays = useProgress((s) => s.activeDays);
  const goal = useProgress((s) => s.goal);

  const totalLessons = units.reduce((n, u) => n + u.lessons.length, 0);
  const chaptersDone = units.filter((u) => u.lessons.every((l) => completedLessons.includes(l.id))).length;
  const week = last7Days();

  return (
    <SafeAreaView style={styles.screen} edges={['top', 'left', 'right']}>
      <ScrollView contentContainerStyle={styles.scroll}>
        <Text style={styles.kicker}>Your record</Text>
        <Text style={styles.heading}>The story so far</Text>

        <View style={styles.card}>
          <View style={styles.streakRow}>
            <Text style={styles.streakNumber}>{displayStreak(streak, lastCompletedOn)}</Text>
            <Text style={styles.streakLabel}>day{displayStreak(streak, lastCompletedOn) === 1 ? '' : 's'} running</Text>
          </View>
          <View style={styles.week}>
            {week.map((day, i) => {
              const active = activeDays.includes(day.key);
              return (
                <View key={day.key} style={styles.dayCol}>
                  <View style={[styles.dayDot, active && styles.dayDotActive]} />
                  <Text style={styles.dayLabel}>{day.label}</Text>
                </View>
              );
            })}
          </View>
        </View>

        <View style={styles.ledger}>
          <View style={styles.ledgerRow}>
            <Text style={styles.ledgerLabel}>Experience</Text>
            <Text style={styles.ledgerValue}>{xp}</Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.ledgerRow}>
            <Text style={styles.ledgerLabel}>Lessons completed</Text>
            <Text style={styles.ledgerValue}>
              {completedLessons.length} of {totalLessons}
            </Text>
          </View>
          <View style={styles.divider} />
          <View style={styles.ledgerRow}>
            <Text style={styles.ledgerLabel}>Chapters closed</Text>
            <Text style={styles.ledgerValue}>
              {chaptersDone} of {units.length}
            </Text>
          </View>
        </View>

        {goal && (
          <View style={styles.goalCard}>
            <Text style={styles.goalLabel}>Your stated aim</Text>
            <Text style={styles.goalText}>“{goal}”</Text>
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.paper },
  scroll: { padding: spacing.lg, gap: spacing.md },
  kicker: {
    fontFamily: fonts.sans,
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 2,
    textTransform: 'uppercase',
    color: colors.brass,
  },
  heading: { fontFamily: fonts.serif, fontSize: 27, fontWeight: '700', color: colors.ink, marginTop: -6 },
  card: {
    backgroundColor: colors.card,
    borderWidth: 1,
    borderColor: colors.hairline,
    borderRadius: radius.lg,
    padding: spacing.lg,
    alignItems: 'center',
    gap: spacing.md,
  },
  streakRow: { flexDirection: 'row', alignItems: 'baseline', gap: spacing.sm },
  streakNumber: { fontFamily: fonts.serif, fontSize: 52, fontWeight: '700', color: colors.green },
  streakLabel: { fontFamily: fonts.serif, fontSize: 16, fontStyle: 'italic', color: colors.inkSoft },
  week: { flexDirection: 'row', gap: spacing.md },
  dayCol: { alignItems: 'center', gap: 6 },
  dayDot: {
    width: 12,
    height: 12,
    borderRadius: 6,
    borderWidth: 1.5,
    borderColor: colors.hairlineDark,
    backgroundColor: colors.paper,
  },
  dayDotActive: { backgroundColor: colors.brass, borderColor: colors.brass },
  dayLabel: { fontFamily: fonts.sans, fontSize: 11, fontWeight: '600', color: colors.inkFaint },
  ledger: {
    backgroundColor: colors.card,
    borderWidth: 1,
    borderColor: colors.hairline,
    borderRadius: radius.lg,
    paddingHorizontal: spacing.lg,
  },
  ledgerRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 15,
  },
  divider: { height: 1, backgroundColor: colors.hairline },
  ledgerLabel: { fontFamily: fonts.sans, fontSize: 14.5, fontWeight: '600', color: colors.inkSoft },
  ledgerValue: { fontFamily: fonts.serif, fontSize: 19, fontWeight: '600', color: colors.ink },
  goalCard: {
    backgroundColor: colors.parchment,
    borderRadius: radius.lg,
    borderLeftWidth: 3,
    borderLeftColor: colors.brass,
    padding: spacing.md,
    gap: 4,
  },
  goalLabel: {
    fontFamily: fonts.sans,
    fontSize: 10.5,
    fontWeight: '700',
    letterSpacing: 1.6,
    textTransform: 'uppercase',
    color: colors.inkFaint,
  },
  goalText: { fontFamily: fonts.serif, fontSize: 17, fontStyle: 'italic', color: colors.ink, lineHeight: 25 },
});

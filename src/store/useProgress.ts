import AsyncStorage from '@react-native-async-storage/async-storage';
import { useEffect, useState } from 'react';
import { create } from 'zustand';
import { createJSONStorage, persist } from 'zustand/middleware';

export const MAX_HEARTS = 5;

/** Local date as YYYY-MM-DD (device timezone — streaks are a human-day concept). */
function todayKey(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

function daysBetween(fromKey: string, toKey: string): number {
  // Parse as local midnight; DST-safe enough at day granularity with rounding.
  const from = new Date(`${fromKey}T00:00:00`);
  const to = new Date(`${toKey}T00:00:00`);
  return Math.round((to.getTime() - from.getTime()) / 86_400_000);
}

interface ProgressState {
  hasOnboarded: boolean;
  goal: string | null;
  completedLessons: string[];
  xp: number;
  hearts: number;
  /** Last calendar day hearts were refilled. */
  heartsRefilledOn: string;
  streak: number;
  /** Last calendar day a lesson was completed. */
  lastCompletedOn: string | null;
  /** Days (YYYY-MM-DD) with at least one completed lesson — powers the streak calendar. */
  activeDays: string[];

  completeOnboarding: (goal: string) => void;
  loseHeart: () => void;
  /** Refill hearts if it's a new calendar day. Call on app focus. */
  refreshHearts: () => void;
  /**
   * Record a finished lesson: adds XP, marks complete, updates streak.
   * Returns streak info for the results screen.
   */
  completeLesson: (lessonId: string, xpEarned: number) => { streak: number; streakExtended: boolean };
  isLessonCompleted: (lessonId: string) => boolean;
}

export const useProgress = create<ProgressState>()(
  persist(
    (set, get) => ({
      hasOnboarded: false,
      goal: null,
      completedLessons: [],
      xp: 0,
      hearts: MAX_HEARTS,
      heartsRefilledOn: todayKey(),
      streak: 0,
      lastCompletedOn: null,
      activeDays: [],

      completeOnboarding: (goal) => set({ hasOnboarded: true, goal }),

      loseHeart: () => set((s) => ({ hearts: Math.max(0, s.hearts - 1) })),

      refreshHearts: () => {
        const today = todayKey();
        if (get().heartsRefilledOn !== today) {
          set({ hearts: MAX_HEARTS, heartsRefilledOn: today });
        }
      },

      completeLesson: (lessonId, xpEarned) => {
        const s = get();
        const today = todayKey();

        let streak = s.streak;
        let streakExtended = false;
        if (s.lastCompletedOn === null) {
          streak = 1;
          streakExtended = true;
        } else {
          const gap = daysBetween(s.lastCompletedOn, today);
          if (gap === 1) {
            streak = s.streak + 1;
            streakExtended = true;
          } else if (gap > 1) {
            streak = 1; // streak broke, starting over
            streakExtended = true;
          }
          // gap === 0: already practiced today, streak unchanged
        }

        set({
          xp: s.xp + xpEarned,
          completedLessons: s.completedLessons.includes(lessonId)
            ? s.completedLessons
            : [...s.completedLessons, lessonId],
          streak,
          lastCompletedOn: today,
          activeDays: s.activeDays.includes(today) ? s.activeDays : [...s.activeDays, today],
        });

        return { streak, streakExtended };
      },

      isLessonCompleted: (lessonId) => get().completedLessons.includes(lessonId),
    }),
    {
      name: 'finlit-progress',
      storage: createJSONStorage(() => AsyncStorage),
    }
  )
);

/** True once the persisted state has loaded from AsyncStorage. */
export function useHydrated(): boolean {
  const [hydrated, setHydrated] = useState(useProgress.persist.hasHydrated());
  useEffect(() => {
    const unsub = useProgress.persist.onFinishHydration(() => setHydrated(true));
    return unsub;
  }, []);
  return hydrated;
}

/**
 * Current streak for display: 0 if the chain is already broken
 * (last completion was before yesterday).
 */
export function displayStreak(streak: number, lastCompletedOn: string | null): number {
  if (!lastCompletedOn) return 0;
  return daysBetween(lastCompletedOn, todayKey()) > 1 ? 0 : streak;
}

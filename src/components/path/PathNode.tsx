import * as Haptics from 'expo-haptics';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { colors, fonts, spacing } from '@/theme';

export type NodeState = 'locked' | 'current' | 'completed';

interface Props {
  /** 1-based lesson number within its chapter. */
  number: number;
  title: string;
  tagline: string;
  state: NodeState;
  isTrial?: boolean;
  isLastInChapter?: boolean;
  onPress: () => void;
}

const MARKER = 40;

/** One entry in the journey ledger: marker on a vertical rail, title beside it. */
export function PathNode({ number, title, tagline, state, isTrial, isLastInChapter, onPress }: Props) {
  const locked = state === 'locked';

  return (
    <Pressable
      onPress={() => {
        Haptics.selectionAsync();
        onPress();
      }}
      style={({ pressed }) => [styles.row, pressed && !locked && { opacity: 0.75 }]}
    >
      <View style={styles.railColumn}>
        <View
          style={[
            styles.marker,
            isTrial && styles.trialMarker,
            state === 'completed' && { backgroundColor: colors.green, borderColor: colors.green },
            state === 'current' && { borderColor: colors.brass, borderWidth: 2, backgroundColor: colors.card },
            locked && { backgroundColor: colors.locked, borderColor: colors.hairline },
          ]}
        >
          <Text
            style={[
              styles.markerText,
              isTrial && styles.trialMarkerText,
              state === 'completed' && { color: colors.onGreen },
              state === 'current' && { color: colors.brass },
              locked && { color: colors.lockedInk },
            ]}
          >
            {state === 'completed' ? '✓' : isTrial ? '✦' : number}
          </Text>
        </View>
        {!isLastInChapter && <View style={styles.rail} />}
      </View>

      <View style={styles.textColumn}>
        {isTrial && <Text style={[styles.trialKicker, locked && { color: colors.lockedInk }]}>Trial</Text>}
        <Text style={[styles.title, locked && { color: colors.lockedInk }]}>{title}</Text>
        <Text style={[styles.tagline, locked && { color: colors.lockedInk }]}>{tagline}</Text>
      </View>

      {state === 'current' && (
        <View style={styles.begin}>
          <Text style={styles.beginText}>Begin</Text>
        </View>
      )}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    paddingHorizontal: spacing.lg,
  },
  railColumn: { alignItems: 'center', width: MARKER },
  marker: {
    width: MARKER,
    height: MARKER,
    borderRadius: MARKER / 2,
    borderWidth: 1.5,
    borderColor: colors.hairlineDark,
    backgroundColor: colors.card,
    alignItems: 'center',
    justifyContent: 'center',
  },
  trialMarker: {
    borderRadius: 10,
    transform: [{ rotate: '45deg' }],
  },
  markerText: {
    fontFamily: fonts.serif,
    fontSize: 17,
    fontWeight: '600',
    color: colors.inkSoft,
  },
  trialMarkerText: { transform: [{ rotate: '-45deg' }] },
  rail: { width: 1.5, flex: 1, minHeight: 28, backgroundColor: colors.hairlineDark, marginVertical: 4 },
  textColumn: { flex: 1, paddingLeft: spacing.md, paddingBottom: spacing.lg, gap: 2 },
  trialKicker: {
    fontFamily: fonts.sans,
    fontSize: 10.5,
    fontWeight: '700',
    letterSpacing: 2,
    textTransform: 'uppercase',
    color: colors.brass,
  },
  title: { fontFamily: fonts.serif, fontSize: 17.5, fontWeight: '600', color: colors.ink },
  tagline: { fontFamily: fonts.sans, fontSize: 13, fontWeight: '500', color: colors.inkSoft },
  begin: {
    alignSelf: 'flex-start',
    borderWidth: 1.5,
    borderColor: colors.brass,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 5,
    marginTop: 4,
  },
  beginText: {
    fontFamily: fonts.sans,
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 1.6,
    textTransform: 'uppercase',
    color: colors.brass,
  },
});

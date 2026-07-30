import { useEffect, useMemo } from 'react';
import { Dimensions, StyleSheet, View } from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useSharedValue,
  withDelay,
  withTiming,
} from 'react-native-reanimated';

import { colors } from '@/theme';

// Restrained gold-and-green fall — celebration, not a parade.
const PIECE_COLORS = [colors.brass, colors.gold, colors.brassSoft, colors.green];
const { width: SCREEN_W, height: SCREEN_H } = Dimensions.get('window');
const PIECE_COUNT = 16;

interface PieceSpec {
  x: number;
  delay: number;
  duration: number;
  drift: number;
  spin: number;
  size: number;
  color: string;
}

function Piece({ spec }: { spec: PieceSpec }) {
  const t = useSharedValue(0);

  useEffect(() => {
    t.value = withDelay(spec.delay, withTiming(1, { duration: spec.duration, easing: Easing.in(Easing.quad) }));
  }, [spec, t]);

  const style = useAnimatedStyle(() => ({
    transform: [
      { translateX: spec.x + spec.drift * t.value },
      { translateY: -40 + (SCREEN_H + 80) * t.value },
      { rotate: `${spec.spin * t.value}deg` },
    ],
    opacity: t.value < 0.85 ? 1 : (1 - t.value) / 0.15,
  }));

  return (
    <Animated.View
      style={[
        styles.piece,
        style,
        { width: spec.size, height: spec.size * 0.45, backgroundColor: spec.color },
      ]}
    />
  );
}

/** One-shot confetti rain for the results screen. */
export function Confetti() {
  const pieces = useMemo<PieceSpec[]>(
    () =>
      Array.from({ length: PIECE_COUNT }, (_, i) => ({
        x: Math.random() * SCREEN_W,
        delay: Math.random() * 900,
        duration: 3200 + Math.random() * 2200,
        drift: (Math.random() - 0.5) * 80,
        spin: (Math.random() - 0.5) * 360,
        size: 8 + Math.random() * 6,
        color: PIECE_COLORS[i % PIECE_COLORS.length],
      })),
    []
  );

  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill}>
      {pieces.map((spec, i) => (
        <Piece key={i} spec={spec} />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  piece: {
    position: 'absolute',
    top: 0,
    left: 0,
    borderRadius: 2,
  },
});

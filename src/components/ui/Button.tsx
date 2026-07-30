import * as Haptics from 'expo-haptics';
import { Pressable, StyleSheet, Text, ViewStyle } from 'react-native';

import { colors, fonts, radius } from '@/theme';

type Variant = 'primary' | 'outline' | 'quiet';

interface Props {
  label: string;
  onPress: () => void;
  variant?: Variant;
  disabled?: boolean;
  style?: ViewStyle;
}

/** Flat, tailored button: deep green fill, tracked-out small-caps label. */
export function Button({ label, onPress, variant = 'primary', disabled, style }: Props) {
  return (
    <Pressable
      onPressIn={() => Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light)}
      onPress={onPress}
      disabled={disabled}
      style={({ pressed }) => [
        styles.base,
        variant === 'primary' && { backgroundColor: disabled ? colors.locked : colors.green },
        variant === 'outline' && styles.outline,
        variant === 'quiet' && styles.quiet,
        pressed && !disabled && { opacity: 0.88, transform: [{ translateY: 1 }] },
        style,
      ]}
    >
      <Text
        style={[
          styles.label,
          variant === 'primary' && { color: disabled ? colors.lockedInk : colors.onGreen },
          variant === 'outline' && { color: colors.green },
          variant === 'quiet' && { color: colors.inkSoft },
        ]}
      >
        {label}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: {
    borderRadius: radius.md,
    paddingVertical: 15,
    paddingHorizontal: 24,
    alignItems: 'center',
    justifyContent: 'center',
  },
  outline: {
    backgroundColor: 'transparent',
    borderWidth: 1.5,
    borderColor: colors.green,
  },
  quiet: {
    backgroundColor: 'transparent',
  },
  label: {
    fontFamily: fonts.sans,
    fontSize: 14,
    fontWeight: '700',
    letterSpacing: 2,
    textTransform: 'uppercase',
  },
});

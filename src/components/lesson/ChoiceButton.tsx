import * as Haptics from 'expo-haptics';
import { Pressable, StyleSheet, Text } from 'react-native';

import { colors, fonts, radius } from '@/theme';

export type ChoiceState = 'idle' | 'selected' | 'correct' | 'wrong';

interface Props {
  label: string;
  state: ChoiceState;
  onPress: () => void;
  disabled?: boolean;
}

const stateStyles: Record<ChoiceState, { border: string; bg: string; text: string }> = {
  idle: { border: colors.hairline, bg: colors.card, text: colors.ink },
  selected: { border: colors.green, bg: colors.greenWash, text: colors.greenDeep },
  correct: { border: colors.correct, bg: colors.correctWash, text: colors.correct },
  wrong: { border: colors.wrong, bg: colors.wrongWash, text: colors.wrong },
};

export function ChoiceButton({ label, state, onPress, disabled }: Props) {
  const s = stateStyles[state];
  return (
    <Pressable
      onPress={() => {
        Haptics.selectionAsync();
        onPress();
      }}
      disabled={disabled}
      style={({ pressed }) => [
        styles.base,
        { borderColor: s.border, backgroundColor: s.bg, opacity: pressed ? 0.9 : 1 },
        state === 'selected' && styles.selectedWeight,
      ]}
    >
      <Text style={[styles.label, { color: s.text }]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: {
    borderWidth: 1.5,
    borderRadius: radius.md,
    paddingVertical: 14,
    paddingHorizontal: 16,
  },
  selectedWeight: { borderWidth: 2 },
  label: {
    fontFamily: fonts.sans,
    fontSize: 15.5,
    fontWeight: '500',
    lineHeight: 22,
  },
});

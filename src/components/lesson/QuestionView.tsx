import { StyleSheet, Text, TextInput, View } from 'react-native';

import type { Question } from '@/content/schema';
import { colors, fonts, radius, spacing } from '@/theme';

import { ChoiceButton, ChoiceState } from './ChoiceButton';

export function choicesFor(question: Question): string[] {
  switch (question.type) {
    case 'multiple-choice':
    case 'scenario':
      return question.choices;
    case 'true-false':
      return ['True', 'False'];
    case 'numeric':
      return [];
  }
}

export function correctIndexFor(question: Question): number {
  switch (question.type) {
    case 'multiple-choice':
    case 'scenario':
      return question.correctIndex;
    case 'true-false':
      return question.answer ? 0 : 1;
    case 'numeric':
      return -1;
  }
}

interface Props {
  question: Question;
  selectedIndex: number | null;
  numericValue: string;
  onSelect: (index: number) => void;
  onNumericChange: (value: string) => void;
  /** Non-null once the answer has been checked. */
  graded: { correct: boolean } | null;
}

export function QuestionView({
  question,
  selectedIndex,
  numericValue,
  onSelect,
  onNumericChange,
  graded,
}: Props) {
  const choices = choicesFor(question);
  const correctIndex = correctIndexFor(question);

  const stateFor = (index: number): ChoiceState => {
    if (graded) {
      if (index === correctIndex) return 'correct';
      if (index === selectedIndex) return 'wrong';
      return 'idle';
    }
    return index === selectedIndex ? 'selected' : 'idle';
  };

  return (
    <View style={styles.container}>
      {question.type === 'scenario' && (
        <View style={styles.situationCard}>
          <Text style={styles.situationText}>{question.situation}</Text>
        </View>
      )}

      <Text style={styles.prompt}>{question.prompt}</Text>

      {question.type === 'numeric' ? (
        <View style={styles.numericRow}>
          {question.unit === '$' && <Text style={styles.unit}>$</Text>}
          <TextInput
            style={[
              styles.numericInput,
              graded && (graded.correct ? styles.inputCorrect : styles.inputWrong),
            ]}
            value={numericValue}
            onChangeText={onNumericChange}
            keyboardType="decimal-pad"
            placeholder={question.placeholder ?? '0'}
            placeholderTextColor={colors.inkFaint}
            editable={!graded}
          />
          {question.unit === '%' && <Text style={styles.unit}>%</Text>}
        </View>
      ) : (
        <View style={styles.choices}>
          {choices.map((choice, i) => (
            <ChoiceButton
              key={i}
              label={choice}
              state={stateFor(i)}
              onPress={() => onSelect(i)}
              disabled={!!graded}
            />
          ))}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: spacing.md },
  situationCard: {
    backgroundColor: colors.parchment,
    borderRadius: radius.md,
    borderLeftWidth: 3,
    borderLeftColor: colors.brass,
    padding: spacing.md,
  },
  situationText: {
    fontFamily: fonts.serif,
    fontSize: 16,
    fontStyle: 'italic',
    color: colors.ink,
    lineHeight: 24,
  },
  prompt: {
    fontFamily: fonts.serif,
    fontSize: 22,
    fontWeight: '700',
    color: colors.ink,
    lineHeight: 30,
  },
  choices: { gap: spacing.sm + 2 },
  numericRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
  },
  unit: { fontFamily: fonts.serif, fontSize: 26, fontWeight: '600', color: colors.brass },
  numericInput: {
    flex: 1,
    borderWidth: 1.5,
    borderColor: colors.hairline,
    borderRadius: radius.md,
    paddingVertical: 14,
    paddingHorizontal: 16,
    fontFamily: fonts.serif,
    fontSize: 22,
    fontWeight: '600',
    color: colors.ink,
    backgroundColor: colors.card,
  },
  inputCorrect: { borderColor: colors.correct, backgroundColor: colors.correctWash },
  inputWrong: { borderColor: colors.wrong, backgroundColor: colors.wrongWash },
});

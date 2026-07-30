// Curriculum content types. Lessons live in JSON under content/units/ so new
// content never requires touching app code.

export type Question =
  | MultipleChoiceQuestion
  | TrueFalseQuestion
  | NumericQuestion
  | ScenarioQuestion;

interface BaseQuestion {
  id: string;
  prompt: string;
  /** Plain-language explanation shown in the feedback sheet, right or wrong. */
  explanation: string;
}

export interface MultipleChoiceQuestion extends BaseQuestion {
  type: 'multiple-choice';
  choices: string[];
  correctIndex: number;
}

export interface TrueFalseQuestion extends BaseQuestion {
  type: 'true-false';
  answer: boolean;
}

export interface NumericQuestion extends BaseQuestion {
  type: 'numeric';
  /** Accepted as correct if the parsed number equals this (after rounding to `decimals`). */
  answer: number;
  decimals?: number;
  unit?: string; // e.g. "$" or "%" shown beside the input
  placeholder?: string;
}

/** A real-life situation with one best move. Distractors are plausible, not dumb. */
export interface ScenarioQuestion extends BaseQuestion {
  type: 'scenario';
  situation: string; // the setup, e.g. "Your check just hit and rent's due Friday."
  choices: string[];
  correctIndex: number;
}

export interface Lesson {
  id: string;
  title: string;
  /** Short hook shown on the path node, e.g. "Phone bill vs. DoorDash" */
  tagline: string;
  /** Emoji used as the node icon for MVP (mascot art comes later). */
  icon: string;
  xpReward: number;
  isBoss?: boolean;
  questions: Question[];
}

export interface Unit {
  id: string;
  title: string;
  description: string;
  color: string; // path/unit accent color
  lessons: Lesson[];
}

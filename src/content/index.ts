import type { Lesson, Unit } from './schema';

import banking from './units/banking.json';
import budgeting from './units/budgeting.json';
import credit from './units/credit.json';
import saving from './units/saving.json';

// Journey order: Chapters I–IV.
export const units: Unit[] = [budgeting as Unit, saving as Unit, credit as Unit, banking as Unit];

export function getUnit(unitId: string): Unit | undefined {
  return units.find((u) => u.id === unitId);
}

export function getLesson(lessonId: string): { unit: Unit; lesson: Lesson; index: number } | undefined {
  for (const unit of units) {
    const index = unit.lessons.findIndex((l) => l.id === lessonId);
    if (index !== -1) return { unit, lesson: unit.lessons[index], index };
  }
  return undefined;
}

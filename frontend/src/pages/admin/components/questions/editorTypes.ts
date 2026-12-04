import type { QuestionInput, Solution } from '../../../../features/questions/types';

/** What every per-family editor receives from the question editor. */
export interface FamilyEditorProps {
  form: QuestionInput;
  patch: (changes: Partial<QuestionInput>) => void;
  patchSolution: (changes: Partial<Solution>) => void;
}

export const numberOrNull = (raw: string): number | null => (raw.trim() === '' ? null : Number(raw));

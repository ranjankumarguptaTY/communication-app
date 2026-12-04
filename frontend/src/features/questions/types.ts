/**
 * Question bank model - mirrors `app/modules/questions/schemas.py`, which
 * follows TF's Question + Version + Solution merged into one document.
 * Editing a question updates it in place; there are no versions.
 */

export type QuestionType =
  | 'MCQ'
  | 'IDENTIFYING_INFORMATION'
  | 'READING_COMPREHENSION'
  | 'SELECT_IN_PASSAGE'
  | 'BLANKS'
  | 'NOTE_COMPLETION'
  | 'SENTENCE_COMPLETION'
  | 'SUMMARY_COMPLETION'
  | 'TABLE_COMPLETION'
  | 'SHORT_ANSWERS'
  | 'FILL_IN_THE_BLANKS'
  | 'SUMMARY_COMPLETION_BLANKS'
  | 'MULTIPLE_SENTENCE_ENDINGS'
  | 'FLOW_CHART_COMPLETION'
  | 'MATCH_THE_FOLLOWING'
  | 'MATCHING_FEATURES'
  | 'PLAN_MAP_DIAGRAM_LABELLING'
  | 'DESCRIPTIVE'
  | 'ESSAY'
  | 'EMAIL'
  | 'PASSAGE_RECALL'
  | 'READ_ALOUD'
  | 'REPEAT_SENTENCE'
  | 'RETELL_LECTURE'
  | 'DESCRIBE_IMAGE'
  | 'CUE_CARD'
  | 'DISCUSSION'
  | 'LISTEN_AND_ANSWER'
  | 'CONVERSATION_RESPONSE'
  | 'FILL_MISSING_WORD'
  | 'ERROR_CORRECTION'
  | 'JUMBLED_SENTENCES';

export type Family = 'options' | 'typed_blanks' | 'choice_blanks' | 'matching' | 'ordering' | 'written' | 'spoken';
/** A course key: which courses the question is for. */
export type Application = string;
export type Difficulty = 'easy' | 'medium' | 'hard';
export type QuestionStatus = 'draft' | 'approved' | 'archived';

export const DIFFICULTIES: Difficulty[] = ['easy', 'medium', 'hard'];
export const STATUSES: QuestionStatus[] = ['draft', 'approved', 'archived'];
export const OPTION_KEYS = 'ABCDEFGHIJ'.split('');
export const LEFT_KEYS = 'ABCDEFGHIJKLMNOPQRST'.split('');
export const BLANK_TOKEN = '${blank}';
/** Jumbled sentences: how many pieces a question may have. */
export const MIN_PIECES = 3;
export const MAX_PIECES = 20;

/** Spoken types whose prompt is an audio clip (the editor asks for it). */
export const AUDIO_PROMPT_TYPES: QuestionType[] = [
  'REPEAT_SENTENCE',
  'RETELL_LECTURE',
  'LISTEN_AND_ANSWER',
  'CONVERSATION_RESPONSE',
  'FILL_MISSING_WORD',
  'ERROR_CORRECTION',
];
export const IMAGE_TYPES: QuestionType[] = ['DESCRIBE_IMAGE', 'PLAN_MAP_DIAGRAM_LABELLING'];
/** Types whose word bank is shared by every blank. */
export const BANK_TYPES: QuestionType[] = [
  'SUMMARY_COMPLETION_BLANKS',
  'MULTIPLE_SENTENCE_ENDINGS',
  'FLOW_CHART_COMPLETION',
];

export interface QuestionTypeInfo {
  type: QuestionType;
  label: string;
  family: Family;
  evaluation_type: 'automatic' | 'ai';
}

export interface BlankSolution {
  blank_id: string;
  blank_answer?: string | null;
  alternate_answers?: string[];
  options?: Record<string, string> | null;
  correct_options?: string[];
}

export interface Solution {
  options?: Record<string, string> | null;
  correct_options: string[];
  blanks: BlankSolution[];
  steps: string[];
  /** Jumbled sentences: the pieces in the correct order. */
  pieces: string[];
  matching?: Record<string, string> | null;
  correct_matching: Record<string, string>;
  left_column_label: string;
  right_column_label: string;
  passage: string;
  reference_text: string;
  answer_explanation: string;
}

export interface QuestionInput {
  question_title: string;
  question_description: string;
  instructions: string;
  type: QuestionType;
  applications: Application[];
  difficulty_level: Difficulty;
  status: QuestionStatus;
  component: string;
  module: string;
  area: string | null;
  topic: string | null;
  marks: number;
  duration: number;
  is_multi_answer: boolean;
  is_shuffle_option: boolean;
  correct_option_limit: number | null;
  paragraph_id: string | null;
  resource: { image_ids: string[]; audio_id: string | null; audio_script?: string };
  rubric: { criteria: string[]; instructions: string };
  max_words: number | null;
  speaking_time: number | null;
  preparation_time: number | null;
  replay_limit: number | null;
  passage_view_time: number | null;
  keywords: string[];
  solution: Solution;
}

export interface Question extends QuestionInput {
  id: string;
  evaluation_type: 'automatic' | 'ai';
  created_by_name: string;
  updated_by_name: string;
  created_at: string;
  updated_at: string;
  in_use: boolean;
}

export interface QuestionRow {
  id: string;
  question_title: string;
  type: QuestionType;
  type_label: string;
  applications: Application[];
  difficulty_level: Difficulty;
  status: QuestionStatus;
  component: string;
  module: string;
  area: string | null;
  topic: string | null;
  marks: number;
  updated_at: string;
}

export interface QuestionFilters {
  search?: string;
  type?: QuestionType | '';
  component?: string;
  module?: string;
  difficulty?: Difficulty | '';
  status?: QuestionStatus | '';
  application?: Application | '';
}

export interface Passage {
  id: string;
  title: string;
  text: string;
  image_ids: string[];
  question_count: number;
  created_at: string;
  updated_at: string;
}

export interface PassageOption {
  id: string;
  title: string;
}

export interface MediaUpload {
  token: string;
  kind: 'image' | 'audio';
  url: string;
}

export interface BulkResult {
  created: number;
  errors: { row: number; column: string; message: string }[];
}

// ---------- what a student sees and sends ----------

export interface Choice {
  key: string;
  text: string;
}

export interface QuestionView {
  id: string;
  type: QuestionType;
  type_label: string;
  question_title: string;
  question_description: string;
  instructions: string;
  marks: number;
  duration: number;
  difficulty_level: Difficulty;
  image_urls: string[];
  audio_url: string | null;
  /** read aloud by the browser when there is no recording */
  passage: { title: string; text: string; image_urls: string[] } | null;
  options: Choice[];
  is_multi_answer: boolean;
  correct_option_limit: number | null;
  blanks: { blank_id: string; options: Choice[] }[];
  steps: string[];
  /** Jumbled sentences, already shuffled. */
  pieces: string[];
  left_items: Choice[];
  right_items: Choice[];
  left_column_label: string;
  right_column_label: string;
  max_words: number | null;
  speaking_time: number | null;
  preparation_time: number | null;
  replay_limit: number | null;
  passage_view_time: number | null;
}

export interface Answer {
  options?: string[];
  blank_options?: Record<string, string>;
  blanks_options_set?: Record<string, string[]>;
  matching?: Record<string, string>;
  /** Jumbled sentences: the piece texts in the student's order. */
  order?: string[];
  answer?: string;
  transcript?: string;
  duration_seconds?: number;
}

export type Verdict = 'correct' | 'partly' | 'wrong' | 'unanswered';

export interface Evaluation {
  score: number;
  max_score: number;
  verdict: Verdict;
  reason: string;
  scored_by: 'rules' | 'tf_agent' | 'ai' | 'offline';
  details: Record<string, unknown>;
}

/** Number of `${blank}` placeholders in a text. */
export function countBlanks(text: string): number {
  return text.split(BLANK_TOKEN).length - 1;
}

export function emptySolution(): Solution {
  return {
    options: null,
    correct_options: [],
    blanks: [],
    steps: [],
    pieces: [],
    matching: null,
    correct_matching: {},
    left_column_label: '',
    right_column_label: '',
    passage: '',
    reference_text: '',
    answer_explanation: '',
  };
}

const BLANK_TYPES: QuestionType[] = [
  'BLANKS',
  'NOTE_COMPLETION',
  'SENTENCE_COMPLETION',
  'SUMMARY_COMPLETION',
  'TABLE_COMPLETION',
  'SHORT_ANSWERS',
  'FILL_IN_THE_BLANKS',
  ...BANK_TYPES,
];
const MATCH_TYPES: QuestionType[] = ['MATCH_THE_FOLLOWING', 'MATCHING_FEATURES', 'PLAN_MAP_DIAGRAM_LABELLING'];
const WRITTEN_TYPES: QuestionType[] = ['DESCRIPTIVE', 'ESSAY', 'EMAIL', 'PASSAGE_RECALL'];

export const isBlankType = (type: QuestionType): boolean => BLANK_TYPES.includes(type);
export const isMatchType = (type: QuestionType): boolean => MATCH_TYPES.includes(type);
export const isWrittenType = (type: QuestionType): boolean => WRITTEN_TYPES.includes(type);
export const isOrderType = (type: QuestionType): boolean => type === 'JUMBLED_SENTENCES';
export const isSpokenType = (type: QuestionType): boolean =>
  !isBlankType(type) && !isMatchType(type) && !isWrittenType(type) && !isOrderType(type) &&
  !['MCQ', 'IDENTIFYING_INFORMATION', 'READING_COMPREHENSION', 'SELECT_IN_PASSAGE'].includes(type);

/** Whether a student has given any answer at all. */
export function isAnswered(answer: Answer | null | undefined): boolean {
  if (!answer) return false;
  return Boolean(
    answer.options?.length ||
      Object.values(answer.blank_options ?? {}).some((v) => v.trim()) ||
      Object.values(answer.blanks_options_set ?? {}).some((v) => v.length) ||
      Object.values(answer.matching ?? {}).some(Boolean) ||
      answer.order?.length ||
      answer.answer?.trim() ||
      answer.transcript?.trim(),
  );
}

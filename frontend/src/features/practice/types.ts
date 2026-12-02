export type ExerciseKind = 'speech_match' | 'mcq' | 'ordering' | 'ai_open';
export type ProgressStatus = 'learning' | 'assessment_unlocked' | 'completed';

export interface McqQuestion {
  id: string;
  prompt: string;
  options: string[];
}

/** Shape varies by module kind; only the fields the UI reads are declared. */
export interface ExerciseData {
  text?: string;
  prompt?: string;
  title?: string;
  passage?: string;
  story?: string;
  scenario?: string;
  seconds?: number;
  min_words?: number;
  max_words?: number;
  questions?: McqQuestion[];
  tokens?: string[];
}

export interface Exercise {
  id: string;
  module: string;
  kind: ExerciseKind;
  difficulty: number;
  data: ExerciseData;
}

export interface WordResult {
  word: string;
  status: 'matched' | 'missed';
}

export interface McqResultRow {
  id: string;
  selected: number | null;
  answer_index: number;
  correct: boolean;
  explanation: string;
}

export interface Feedback {
  word_results?: WordResult[];
  missed_words?: string[];
  extra_word_count?: number;
  words_per_minute?: number | null;
  transcript?: string;
  results?: McqResultRow[];
  correct?: number;
  total?: number;
  exact?: boolean;
  correct_sentence?: string;
  your_sentence?: string;
  summary?: string;
  strengths?: string[];
  improvements?: string[];
  corrected_version?: string;
  dimension_reasons?: Record<string, string>;
  scored_by?: 'ai' | 'offline';
}

export interface Attempt {
  id: string;
  module: string;
  exercise_id: string;
  context: 'practice' | 'assessment' | 'aps' | 'mock';
  score: number;
  dimensions: Record<string, number>;
  feedback: Feedback;
  created_at: string;
}

export interface ModuleProgress {
  module: string;
  title: string;
  accuracy: number;
  attempts_count: number;
  status: ProgressStatus;
  best_assessment_score: number | null;
  completed_at: string | null;
  unlock_threshold: number;
}

export interface PracticeResult {
  attempt: Attempt;
  progress: ModuleProgress;
}

export interface SubmissionPayload {
  exercise_id: string;
  transcript?: string;
  text?: string;
  answers?: Record<string, number>;
  arrangement?: string[];
  duration_seconds?: number;
}

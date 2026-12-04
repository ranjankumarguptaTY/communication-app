import { isBlankType, isMatchType, isOrderType, isWrittenType } from '../types';
import { BlanksAnswer } from './BlanksAnswer';
import { MatchingAnswer, OptionsAnswer, SentencePickAnswer, type AnswerProps } from './ChoiceAnswers';
import { SpokenAnswer, WrittenAnswer } from './OpenAnswer';
import { OrderAnswer } from './OrderAnswer';

/**
 * The answer control for any question type - shared by practice and tests.
 * Mount it with `key={question.id}` so each question starts fresh.
 */
export function AnswerInput(props: AnswerProps) {
  const { type } = props.question;
  if (type === 'SELECT_IN_PASSAGE') return <SentencePickAnswer {...props} />;
  if (isBlankType(type)) return <BlanksAnswer {...props} />;
  if (isMatchType(type)) return <MatchingAnswer {...props} />;
  if (isOrderType(type)) return <OrderAnswer {...props} />;
  if (isWrittenType(type)) return <WrittenAnswer {...props} />;
  if (['MCQ', 'IDENTIFYING_INFORMATION', 'READING_COMPREHENSION'].includes(type)) return <OptionsAnswer {...props} />;
  return <SpokenAnswer {...props} />;
}

export type { AnswerProps };

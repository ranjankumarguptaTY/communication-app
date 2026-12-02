import { Button } from '../../../components/ui/Button';
import type { Exercise, SubmissionPayload } from '../types';
import { McqExercise } from './McqExercise';
import { OpenResponseExercise } from './OpenResponseExercise';
import { OrderingExercise } from './OrderingExercise';
import { SpeechExercise } from './SpeechExercise';

export interface ExercisePartProps {
  exercise: Exercise;
  submitting: boolean;
  onSubmit: (payload: SubmissionPayload) => void;
}

/** Picks the right input surface for the module's exercise kind. */
export function ExerciseRunner(props: ExercisePartProps) {
  switch (props.exercise.kind) {
    case 'speech_match':
      return <SpeechExercise {...props} />;
    case 'mcq':
      return <McqExercise {...props} />;
    case 'ordering':
      return <OrderingExercise {...props} />;
    case 'ai_open':
      return <OpenResponseExercise {...props} />;
    default:
      return null;
  }
}

export function SubmitBar({
  disabled,
  submitting,
  onSubmit,
  hint,
  label = 'Submit for scoring',
}: {
  disabled: boolean;
  submitting: boolean;
  onSubmit: () => void;
  hint?: string;
  label?: string;
}) {
  return (
    <div className="mt-6 flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:items-center sm:justify-between">
      <p className="text-xs text-fg-subtle">{hint}</p>
      <Button onClick={onSubmit} disabled={disabled} loading={submitting} className="sm:w-auto" block>
        {label}
      </Button>
    </div>
  );
}

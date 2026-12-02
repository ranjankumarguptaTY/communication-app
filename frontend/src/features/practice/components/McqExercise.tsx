import { useEffect, useState } from 'react';

import { cn } from '../../../lib/cn';
import type { ExercisePartProps } from './ExerciseRunner';
import { SubmitBar } from './ExerciseRunner';

export function McqExercise({ exercise, submitting, onSubmit }: ExercisePartProps) {
  const questions = exercise.data.questions ?? [];
  const [answers, setAnswers] = useState<Record<string, number>>({});

  useEffect(() => setAnswers({}), [exercise.id]);

  const answered = Object.keys(answers).length;

  return (
    <div>
      {(exercise.data.passage || exercise.data.title) && (
        <article className="rounded-2xl border border-border bg-surface-2 p-5 sm:p-6">
          {exercise.data.title && (
            <h3 className="font-display text-lg font-semibold text-fg">{exercise.data.title}</h3>
          )}
          {exercise.data.passage && (
            <p className="mt-3 text-[0.9375rem] leading-relaxed whitespace-pre-line text-fg-muted">
              {exercise.data.passage}
            </p>
          )}
        </article>
      )}

      <ol className="mt-6 space-y-6">
        {questions.map((question, index) => (
          <li key={question.id}>
            <fieldset>
              <legend className="text-[0.9375rem] font-medium text-fg">
                <span className="mr-2 text-fg-subtle tabular-nums">{index + 1}.</span>
                {question.prompt}
              </legend>
              <div className="mt-3 grid gap-2">
                {question.options.map((option, optionIndex) => {
                  const selected = answers[question.id] === optionIndex;
                  return (
                    <label
                      key={option}
                      className={cn(
                        'flex cursor-pointer items-start gap-3 rounded-xl border px-4 py-3 text-sm transition',
                        selected
                          ? 'border-primary bg-primary-soft text-primary-soft-fg'
                          : 'border-border bg-surface text-fg-muted hover:border-border-strong hover:text-fg',
                      )}
                    >
                      <input
                        type="radio"
                        name={question.id}
                        className="sr-only"
                        checked={selected}
                        disabled={submitting}
                        onChange={() => setAnswers((current) => ({ ...current, [question.id]: optionIndex }))}
                      />
                      <span
                        aria-hidden
                        className={cn(
                          'mt-0.5 grid size-5 shrink-0 place-items-center rounded-full border text-[0.6875rem] font-semibold',
                          selected ? 'border-current bg-current text-primary-soft' : 'border-border-strong',
                        )}
                      >
                        {selected ? '✓' : String.fromCharCode(65 + optionIndex)}
                      </span>
                      <span>{option}</span>
                    </label>
                  );
                })}
              </div>
            </fieldset>
          </li>
        ))}
      </ol>

      <SubmitBar
        disabled={answered < questions.length || submitting}
        submitting={submitting}
        hint={`${answered} of ${questions.length} answered`}
        onSubmit={() => onSubmit({ exercise_id: exercise.id, answers })}
      />
    </div>
  );
}

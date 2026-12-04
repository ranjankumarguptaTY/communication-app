import type { Attempt } from '../../../features/tests/api';
import type { PaletteState } from '../../../features/tests/useAttemptAnswers';
import { cn } from '../../../lib/cn';

const STYLE: Record<PaletteState, string> = {
  answered: 'border-success bg-success text-fg-on-primary',
  answered_marked: 'border-accent bg-success text-fg-on-primary ring-2 ring-accent',
  marked: 'border-accent bg-accent-soft text-accent',
  not_answered: 'border-danger bg-danger-soft text-danger',
  not_visited: 'border-border bg-surface text-fg-muted',
};

const LEGEND: { state: PaletteState; label: string }[] = [
  { state: 'answered', label: 'Answered' },
  { state: 'not_answered', label: 'Not answered' },
  { state: 'marked', label: 'Marked for review' },
  { state: 'not_visited', label: 'Not visited' },
];

/** Jump to any question; colours show answered, skipped, marked and unseen. */
export function QuestionPalette({
  attempt,
  current,
  stateOf,
  onJump,
}: {
  attempt: Attempt;
  current: number;
  stateOf: (index: number) => PaletteState;
  onJump: (index: number) => void;
}) {
  return (
    <div className="space-y-4">
      {attempt.sections.map((section) => {
        const items = attempt.items.filter((item) => item.section === section);
        return (
          <section key={section}>
            {attempt.sections.length > 1 && <h3 className="mb-2 text-xs font-semibold text-fg-muted">{section}</h3>}
            <ol className="grid grid-cols-6 gap-2 sm:grid-cols-8 lg:grid-cols-5">
              {items.map((item) => (
                <li key={item.index}>
                  <button
                    type="button"
                    onClick={() => onJump(item.index)}
                    aria-current={current === item.index ? 'step' : undefined}
                    aria-label={`Question ${item.index + 1}, ${stateOf(item.index).replace('_', ' ')}`}
                    className={cn(
                      'grid size-11 place-items-center rounded-xl border text-sm font-semibold tabular-nums transition',
                      STYLE[stateOf(item.index)],
                      current === item.index && 'outline-2 outline-offset-2 outline-ring',
                    )}
                  >
                    {item.index + 1}
                  </button>
                </li>
              ))}
            </ol>
          </section>
        );
      })}
      <ul className="grid grid-cols-2 gap-x-3 gap-y-1.5 text-xs text-fg-muted">
        {LEGEND.map((l) => (
          <li key={l.state} className="flex items-center gap-1.5">
            <span className={cn('size-3 rounded border', STYLE[l.state])} aria-hidden />
            {l.label}
          </li>
        ))}
      </ul>
    </div>
  );
}

import { ClipboardCheck } from 'lucide-react';
import type { ReactNode } from 'react';

import { Card } from '../../../components/ui/Card';
import { Alert, LoadingBlock } from '../../../components/ui/States';

/**
 * The answering screen shared by module practice and IELTS practice.
 *
 * - Full width. The heading, its figures and the score meter share one row
 *   when they fit, and wrap to a second row when they do not.
 * - On large screens the result sits beside the question (and stays in view),
 *   so the student never scrolls down to read the score and the reason.
 *   Smaller screens stack it under the question.
 */
export function PracticeLayout({
  back,
  title,
  stats,
  meter,
  notice,
  loading,
  question,
  actions,
  result,
}: {
  back: ReactNode;
  title: string;
  /** e.g. "5 of 24 questions attended" */
  stats?: ReactNode;
  /** accuracy bar or band, right of the heading */
  meter?: ReactNode;
  /** a banner between the heading and the question */
  notice?: ReactNode;
  loading: boolean;
  question: ReactNode;
  /** Skip / submit, under the answer (only before the answer is scored) */
  actions?: ReactNode;
  /** the scored answer and the "Next question" button; null until submitted */
  result: ReactNode | null;
}) {
  return (
    <div className="mx-auto w-full max-w-7xl">
      {back}
      <header className="mb-4 flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
        <div className="flex min-w-0 flex-wrap items-baseline gap-x-3 gap-y-1">
          <h1 className="font-display text-2xl font-semibold text-fg">{title}</h1>
          {stats && <p className="text-sm text-fg-muted">{stats}</p>}
        </div>
        {meter && <div className="w-full sm:w-64">{meter}</div>}
      </header>

      {notice && <div className="mb-4">{notice}</div>}

      {loading ? (
        <LoadingBlock label="Finding your next question..." />
      ) : (
        <div className="grid grid-cols-[minmax(0,1fr)] gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(20rem,26rem)] lg:items-start">
          <Card className="space-y-4">
            {question}
            {actions && <div className="flex flex-wrap justify-end gap-2 border-t border-border pt-4">{actions}</div>}
          </Card>
          <aside aria-label="Result" aria-live="polite" className="lg:sticky lg:top-0">
            {result ?? (
              <Card className="hidden flex-col items-center gap-2 py-10 text-center lg:flex">
                <ClipboardCheck className="size-8 text-fg-subtle" aria-hidden />
                <p className="text-sm font-medium text-fg">Your result shows here</p>
                <p className="max-w-60 text-sm text-fg-muted">
                  Submit your answer to see your score, the correct answer and the reason behind it.
                </p>
              </Card>
            )}
          </aside>
        </div>
      )}
    </div>
  );
}

/** Shown with the result of the last question of a round. */
export function RoundComplete({ total, what }: { total: number; what: string }) {
  return (
    <Alert tone="success">
      You have answered all {total} question{total === 1 ? '' : 's'} in this {what}. The next questions start a new round,
      so you will see them again.
    </Alert>
  );
}

/** "5 of 24 questions attended", with the numbers in the heading colour. */
export function AttendedCount({ answered, total }: { answered: number; total: number }) {
  return (
    <>
      <strong className="font-semibold text-fg tabular-nums">{answered}</strong> of{' '}
      <strong className="font-semibold text-fg tabular-nums">{total}</strong> question{total === 1 ? '' : 's'} attended
    </>
  );
}

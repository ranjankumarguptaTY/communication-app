import { Card } from '../../../components/ui/Card';
import { MAX_SCORE, SCORE_ABBR, UNLOCK_THRESHOLD } from '../../../lib/config';

const STEPS = [
  {
    title: 'Practise until it is automatic',
    body: 'Any module, as many times as you like. Every attempt is scored and feeds a live accuracy figure.',
  },
  {
    title: `Unlock the assessment at ${UNLOCK_THRESHOLD}%`,
    body: 'Hold the accuracy gate over your last ten attempts and the module assessment opens. There is no way round it.',
  },
  {
    title: 'Clear the module',
    body: `Pass at ${UNLOCK_THRESHOLD}% and the module is done. Fall short and the accuracy window resets, so you go back and master it.`,
  },
  {
    title: 'Rehearse the interview',
    body: 'Sit an AI HR round for the role you are chasing and an AI group discussion, then work on what the report marks down.',
  },
  {
    title: `Get your ${SCORE_ABBR} certificate`,
    body: `Your score out of ${MAX_SCORE} is half communication (your modules) and half placement readiness (interviews, discussions and assigned tests). Clear every module and it becomes a certificate anyone can verify.`,
  },
];

export function ScorePath() {
  return (
    <ol className="relative mx-auto max-w-3xl">
      {/* The spine, drawn behind the markers. */}
      <span
        aria-hidden
        className="absolute top-2 bottom-2 left-[1.0625rem] w-px bg-border sm:left-[1.3125rem]"
      />
      {STEPS.map((step, index) => (
        <li key={step.title} className="relative flex gap-4 pb-5 last:pb-0 sm:gap-6">
          <span className="relative z-10 grid size-[2.125rem] shrink-0 place-items-center rounded-full border border-border bg-surface font-display text-sm font-semibold text-primary tabular-nums sm:size-[2.625rem] sm:text-base">
            {index + 1}
          </span>
          <Card className="flex-1 p-4 sm:p-5">
            <h3 className="text-base font-semibold text-fg">{step.title}</h3>
            <p className="mt-1.5 text-sm text-fg-muted">{step.body}</p>
          </Card>
        </li>
      ))}
    </ol>
  );
}

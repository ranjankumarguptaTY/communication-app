import { Volume2 } from 'lucide-react';
import { useEffect, useRef } from 'react';

import { cn } from '../../../lib/cn';
import { speak } from '../../speech/speak';
import { MODERATOR, STUDENT, type Line, type Participant } from '../api';
import { Avatar } from './Avatar';

export function speakerName(speaker: string, participants: Participant[]): string {
  if (speaker === STUDENT) return 'You';
  if (speaker === MODERATOR) return 'Moderator';
  return participants.find((p) => p.key === speaker)?.name ?? speaker;
}

/** The discussion as a chat log; scrolls to the newest line. */
export function Transcript({
  lines,
  participants,
  follow = true,
  className,
}: {
  lines: Line[];
  participants: Participant[];
  follow?: boolean;
  className?: string;
}) {
  const end = useRef<HTMLLIElement>(null);
  useEffect(() => {
    if (follow) end.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }, [lines.length, follow]);

  return (
    <ol role="log" aria-live="polite" aria-label="Discussion" className={cn('space-y-3', className)}>
      {lines.map((line, i) => {
        const mine = line.speaker === STUDENT;
        const name = speakerName(line.speaker, participants);
        return (
          <li key={i} className={cn('flex items-start gap-2.5', mine && 'flex-row-reverse')}>
            <Avatar speaker={line.speaker} name={name} />
            <div
              className={cn(
                'max-w-[85%] min-w-0 rounded-2xl px-3.5 py-2.5 sm:max-w-[75%]',
                mine ? 'bg-primary-soft text-primary-soft-fg' : line.speaker === MODERATOR ? 'bg-surface-3' : 'bg-surface-2',
              )}
            >
              <p className={cn('flex items-center gap-1 text-xs font-semibold', mine ? 'justify-end' : 'text-fg-muted')}>
                {name}
                {!mine && (
                  <button
                    type="button"
                    onClick={() => speak(line.text)}
                    aria-label={`Hear ${name} again`}
                    className="-my-2 grid size-9 place-items-center rounded-full text-fg-subtle hover:text-fg"
                  >
                    <Volume2 className="size-3.5" aria-hidden />
                  </button>
                )}
              </p>
              <p className={cn('text-sm break-words', mine ? '' : 'text-fg')}>{line.text}</p>
            </div>
          </li>
        );
      })}
      <li ref={end} aria-hidden className="h-px" />
    </ol>
  );
}

import { cn } from '../../../lib/cn';
import { MODERATOR, STUDENT } from '../api';

/** Each speaker gets a fixed semantic tone so the transcript is easy to scan. */
const TONES: Record<string, string> = {
  [STUDENT]: 'bg-primary text-fg-on-primary',
  [MODERATOR]: 'bg-surface-3 text-fg',
  aarav: 'bg-success-soft text-success',
  meera: 'bg-warning-soft text-warning',
  kabir: 'bg-info-soft text-info',
};

export function Avatar({ speaker, name, className }: { speaker: string; name: string; className?: string }) {
  return (
    <span
      aria-hidden
      className={cn(
        'grid size-9 shrink-0 place-items-center rounded-full text-sm font-semibold',
        TONES[speaker] ?? 'bg-surface-3 text-fg',
        className,
      )}
    >
      {name.charAt(0).toUpperCase()}
    </span>
  );
}

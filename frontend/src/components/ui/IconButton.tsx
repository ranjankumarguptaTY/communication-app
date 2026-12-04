import type { LucideIcon } from 'lucide-react';
import type { ButtonHTMLAttributes } from 'react';

import { cn } from '../../lib/cn';

type Tone = 'neutral' | 'danger' | 'primary';

const TONES: Record<Tone, string> = {
  neutral: 'text-fg-subtle hover:bg-surface-2 hover:text-fg',
  danger: 'text-fg-subtle hover:bg-surface-2 hover:text-danger',
  primary: 'bg-primary-soft text-primary-soft-fg hover:opacity-85',
};

const SIZES = {
  sm: 'size-8 pointer-coarse:size-11',
  md: 'size-9 pointer-coarse:size-11',
} as const;

interface IconButtonProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'children'> {
  icon: LucideIcon;
  /** what the button does; read by screen readers and shown on hover */
  label: string;
  tone?: Tone;
  size?: keyof typeof SIZES;
}

/** A round button with only an icon: remove, move, play, close and the like. */
export function IconButton({ icon: Icon, label, tone = 'neutral', size = 'md', className, type = 'button', ...rest }: IconButtonProps) {
  return (
    <button
      {...rest}
      type={type}
      aria-label={label}
      title={label}
      className={cn(
        'grid shrink-0 place-items-center rounded-full transition focus-visible:outline-2 focus-visible:outline-ring disabled:pointer-events-none disabled:opacity-40',
        SIZES[size],
        TONES[tone],
        className,
      )}
    >
      <Icon className="size-4" aria-hidden />
    </button>
  );
}

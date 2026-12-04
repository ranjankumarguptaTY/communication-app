import { Monitor, Moon, Sun, type LucideIcon } from 'lucide-react';

import { cn } from '../../lib/cn';
import { useTheme } from '../../lib/theme/context';
import type { ThemePreference } from '../../styles/themes';

/** Falls back to a generic icon for any theme added later. */
const ICONS: Record<string, LucideIcon> = {
  system: Monitor,
  light: Sun,
  dark: Moon,
};

export function ThemeSwitcher({ className }: { className?: string }) {
  const { preference, setPreference, themes } = useTheme();
  const options: { id: ThemePreference; label: string }[] = [
    { id: 'system', label: 'System' },
    ...themes.map((theme) => ({ id: theme.id as ThemePreference, label: theme.label })),
  ];

  return (
    <div
      role="radiogroup"
      aria-label="Colour theme"
      className={cn('inline-flex items-center gap-0.5 rounded-full bg-surface-2 p-0.5', className)}
    >
      {options.map((option) => {
        const Icon = ICONS[option.id] ?? Monitor;
        const active = preference === option.id;
        return (
          <button
            key={option.id}
            type="button"
            role="radio"
            aria-checked={active}
            title={option.label}
            onClick={() => setPreference(option.id)}
            className={cn(
              'grid size-7 place-items-center rounded-full transition pointer-coarse:size-10',
              active
                ? 'bg-surface text-fg shadow-xs'
                : 'text-fg-subtle hover:text-fg',
            )}
          >
            <Icon className="size-3.5" aria-hidden />
            <span className="sr-only">{option.label}</span>
          </button>
        );
      })}
    </div>
  );
}

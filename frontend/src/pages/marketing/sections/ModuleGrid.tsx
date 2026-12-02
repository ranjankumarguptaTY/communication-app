import { BookOpenText, Mic, PenLine, SpellCheck2, type LucideIcon } from 'lucide-react';

import { Badge } from '../../../components/ui/Badge';
import { Card } from '../../../components/ui/Card';
import type { Module } from '../../../features/catalog/api';

const SKILL_ICON: Record<string, LucideIcon> = {
  speaking: Mic,
  reading: BookOpenText,
  listening: BookOpenText,
  writing: PenLine,
  grammar: SpellCheck2,
};

export function ModuleGrid({ modules }: { modules: Module[] }) {
  return (
    <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {modules.map((module) => {
        const Icon = SKILL_ICON[module.skill] ?? BookOpenText;
        return (
          <li key={module.key}>
            <Card interactive className="flex h-full flex-col">
              <span className="grid size-10 place-items-center rounded-xl bg-primary-soft text-primary-soft-fg">
                <Icon className="size-5" aria-hidden />
              </span>
              <h3 className="mt-4 text-base font-semibold text-fg">{module.title}</h3>
              <p className="mt-1.5 flex-1 text-sm text-fg-muted">{module.description}</p>
              <ul className="mt-4 flex flex-wrap gap-1.5">
                {module.tags.map((tag) => (
                  <li key={tag}>
                    <Badge>{tag}</Badge>
                  </li>
                ))}
              </ul>
            </Card>
          </li>
        );
      })}
    </ul>
  );
}

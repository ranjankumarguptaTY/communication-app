import { Badge } from '../../../components/ui/Badge';
import { Card } from '../../../components/ui/Card';
import type { Module } from '../../../features/catalog/api';

export function ModuleGrid({ modules }: { modules: Module[] }) {
  return (
    <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {modules.map((module) => (
        <li key={module.key}>
          <Card className="flex h-full flex-col">
            <h3 className="text-base font-semibold text-fg">{module.title}</h3>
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
      ))}
    </ul>
  );
}

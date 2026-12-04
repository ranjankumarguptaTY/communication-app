import { Card } from '../../../components/ui/Card';
import { useCatalog } from '../../../features/catalog/api';

const buildTracks = (practiceLine: string) => [
  {
    eyebrow: 'Track one',
    title: 'Everyday communication',
    body: 'Practice that is scored the moment you finish, with the reason behind every mark.',
    points: [
      practiceLine,
      'Pronunciation and pace read from your own voice',
      'Emails and essays judged on structure, tone and grammar',
      'Unlimited attempts; your accuracy updates live',
    ],
  },
  {
    eyebrow: 'Track two',
    title: 'The mock interview room',
    body: 'Pick the role, answer out loud under the clock, and read back exactly how you came across.',
    points: [
      'Questions generated fresh for the role you name',
      'Answer by voice, one question at a time',
      'Per-answer feedback: content, delivery, filler words',
      'A closing report you can take into the real thing',
    ],
  },
];

function listOf(items: string[]): string {
  if (items.length <= 1) return items.join('');
  return `${items.slice(0, -1).join(', ')} and ${items[items.length - 1]}`;
}

export function TwinTracks() {
  const catalog = useCatalog().data;
  const skills = catalog?.skills.map((skill) => skill.title.toLowerCase()) ?? [];
  const practiceLine = catalog
    ? `${catalog.module_count} modules across ${listOf(skills)}`
    : 'Modules across every core communication skill';

  return (
    <ul className="grid grid-cols-1 gap-5 lg:grid-cols-2">
      {buildTracks(practiceLine).map((track) => (
        <li key={track.title}>
          <Card className="flex h-full flex-col sm:p-7">
            <p className="text-[0.6875rem] font-semibold tracking-[0.14em] text-fg-subtle uppercase">
              {track.eyebrow}
            </p>
            <h3 className="mt-2 font-display text-2xl font-semibold text-fg">{track.title}</h3>
            <p className="mt-2.5 text-sm text-fg-muted sm:text-base">{track.body}</p>
            <ul className="mt-6 list-disc space-y-2.5 border-t border-border pt-5 pl-5 text-sm text-fg-muted marker:text-fg-subtle">
              {track.points.map((point) => (
                <li key={point}>{point}</li>
              ))}
            </ul>
          </Card>
        </li>
      ))}
    </ul>
  );
}

import { ArrowRight, BarChart3, ClipboardCheck, Clock, GraduationCap, Lock, MessagesSquare, type LucideIcon } from 'lucide-react';
import { Link } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';
import { ProgressBar } from '../../components/ui/ProgressBar';
import { useAuthStore } from '../../features/auth/store';
import { IELTS_FEATURES, PERIOD_NOW, type Feature } from '../../features/courses/api';
import { useMyUsage, type FeatureUsage } from '../../features/enrollments/api';
import { useCourse } from '../../features/enrollments/activeCourse';
import { LEVEL_LABELS, usePracticeOverview } from '../../features/practice/bankApi';
import { useMyTests } from '../../features/tests/api';
import { PageHeader } from './components/PageHeader';
import { SubscriptionNotice } from './components/SubscriptionNotice';

interface Pillar {
  to: string;
  title: string;
  description: string;
  icon: LucideIcon;
  /** the course features that open it (any one is enough); none = always open */
  features?: Feature[];
  detail?: string;
}

type Access = 'full' | 'limited' | 'pending';

const ACCESS_BADGE: Record<Access, { label: string; tone: 'success' | 'warning' | 'neutral'; icon?: LucideIcon }> = {
  full: { label: 'Full access', tone: 'success' },
  limited: { label: 'Limited', tone: 'warning', icon: Lock },
  pending: { label: 'Pending approval', tone: 'warning', icon: Clock },
};

/** "12 of 20 left this week" for each limited feature of a pillar. */
function limitText(usage: FeatureUsage[] | undefined, features: Feature[] | undefined): string | undefined {
  const rows = (usage ?? []).filter((u) => u.remaining != null && features?.includes(u.feature as Feature));
  if (!rows.length) return undefined;
  const least = rows.reduce((a, b) => ((a.remaining ?? 0) <= (b.remaining ?? 0) ? a : b));
  return `${least.remaining} of ${least.limit} left ${PERIOD_NOW[least.period]}`;
}

/** The student's home: the pillars of the portal, opened by their course. */
export default function LearnerHomePage() {
  const user = useAuthStore((state) => state.user);
  const course = useCourse();
  const practiceOpen = course.opens('practice');
  const usage = useMyUsage(course.approved && !course.staff);
  const overview = usePracticeOverview(practiceOpen);
  const assigned = useMyTests('assigned', 1, course.approved || course.staff);
  const open = assigned.data?.items.filter((t) => t.state === 'open' || t.state === 'in_progress') ?? [];
  const modules = overview.data?.components.flatMap((c) => c.modules) ?? [];
  const practised = modules.filter((m) => m.attempts_count > 0);
  const accuracy = practised.length ? practised.reduce((s, m) => s + m.accuracy, 0) / practised.length : 0;
  const ieltsSections = IELTS_FEATURES.filter(course.has);
  const access = (p: Pillar): Access => {
    if (p.features?.some(course.pending)) return 'pending';
    const capped = Boolean(limitText(usage.data, p.features));
    return capped || (p.features && !p.features.every(course.has)) ? 'limited' : 'full';
  };

  const pillars: Pillar[] = [
    {
      to: ROUTES.practice,
      title: 'Communication practice',
      description: 'Listening, speaking, reading, writing and grammar - scored with the reason behind every mark.',
      icon: MessagesSquare,
      features: ['practice'],
      detail: practised.length ? `${practised.length} module${practised.length === 1 ? '' : 's'} started` : undefined,
    },
    {
      to: ROUTES.interviews,
      title: 'Interview prep',
      description: 'An AI HR interview for the role you choose, and an AI group discussion, each with feedback.',
      icon: GraduationCap,
      features: ['hr_interview', 'group_discussion'],
    },
    {
      to: ROUTES.ielts,
      title: 'IELTS test prep',
      description:
        ieltsSections.length === IELTS_FEATURES.length
          ? 'All four IELTS sections with band-style scoring.'
          : `IELTS ${ieltsSections.map((f) => f.replace('ielts_', '')).join(' and ')} practice with band-style scoring.`,
      icon: ClipboardCheck,
      features: IELTS_FEATURES,
    },
    {
      to: ROUTES.myAnalytics,
      title: 'My analytics',
      description: 'See where you are strong or weak, test by test, down to each topic.',
      icon: BarChart3,
    },
  ];

  return (
    <div>
      <PageHeader
        title={`Hello, ${user?.full_name.split(' ')[0] ?? 'there'}`}
        description={
          course.enrollment
            ? `${course.enrollment.course_title} course${course.enrollment.status === 'pending' ? ' - waiting for approval' : ''}.`
            : 'Pick up where you left off, or try something new.'
        }
      />
      {course.enrollment?.status === 'pending' && (
        <Card className="mb-4 border-warning/40">
          <p className="flex items-center gap-2 text-sm font-medium text-fg">
            <Clock className="size-4 text-warning" aria-hidden /> Your {course.enrollment.course_title} course is waiting for approval
          </p>
          <p className="mt-1 text-sm text-fg-muted">
            Your account is ready. The course screens open as soon as it is approved; the dictionary and your settings work now.
          </p>
        </Card>
      )}
      <SubscriptionNotice />

      {overview.data && (
        <Card className="mb-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs text-fg-muted">Your level group</p>
              <p className="mt-0.5 font-display text-xl font-semibold text-fg">{LEVEL_LABELS[overview.data.level]}</p>
            </div>
            <div className="w-full sm:w-64">
              <p className="mb-1.5 flex justify-between text-xs text-fg-muted">
                <span>Practice accuracy</span>
                <span className="tabular-nums">{accuracy.toFixed(0)}%</span>
              </p>
              <ProgressBar value={accuracy} />
            </div>
          </div>
          <p className="mt-3 text-xs text-fg-subtle">
            Practice questions follow your level group. It moves up as your test scores rise.
          </p>
        </Card>
      )}

      {open.length > 0 && (
        <Link
          to={ROUTES.tests}
          className="mb-4 flex min-h-12 items-center justify-between gap-3 rounded-2xl border border-primary/30 bg-primary-soft px-4 py-3 text-sm font-medium text-primary-soft-fg"
        >
          <span>
            {open.length} test{open.length === 1 ? '' : 's'} waiting for you
          </span>
          <ArrowRight className="size-4 shrink-0" aria-hidden />
        </Link>
      )}

      <ul className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {pillars.filter((p) => !p.features || p.features.some(course.has)).map((p) => {
          const state = access(p);
          const badge = ACCESS_BADGE[state];
          return (
          <li key={p.title}>
            <Link to={p.to} className="block h-full rounded-2xl focus-visible:outline-2 focus-visible:outline-ring">
              <Card interactive className="flex h-full flex-col gap-3">
                <div className="flex items-start justify-between gap-3">
                  <span className="grid size-11 place-items-center rounded-xl bg-primary-soft text-primary-soft-fg">
                    <p.icon className="size-5" aria-hidden />
                  </span>
                  <Badge tone={badge.tone}>
                    {badge.icon && <badge.icon className="size-3" aria-hidden />} {badge.label}
                  </Badge>
                </div>
                <div>
                  <h2 className="text-lg font-semibold text-fg">{p.title}</h2>
                  <p className="mt-1 text-sm text-fg-muted">{p.description}</p>
                </div>
                {(p.detail || limitText(usage.data, p.features)) && (
                  <p className="mt-auto text-sm font-medium text-primary">
                    {[p.detail, limitText(usage.data, p.features)].filter(Boolean).join(' · ')}
                  </p>
                )}
              </Card>
            </Link>
          </li>
          );
        })}
      </ul>
    </div>
  );
}

import { useMutation } from '@tanstack/react-query';
import { Clock } from 'lucide-react';
import { useForm } from 'react-hook-form';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button, ButtonLink } from '../../components/ui/Button';
import { Card, CardHeader } from '../../components/ui/Card';
import { Input } from '../../components/ui/Field';
import { Skeleton } from '../../components/ui/States';
import { toast } from '../../components/ui/Toast';
import { authApi } from '../../features/auth/api';
import { useAuthStore } from '../../features/auth/store';
import type { Role } from '../../features/auth/types';
import type { EnrollmentStatus } from '../../features/enrollments/api';
import { LEVEL_LABELS } from '../../features/practice/bankApi';
import { useMyProfile } from '../../features/profile/api';
import { errorMessage } from '../../lib/api/errors';
import { formatDate, initials } from '../../lib/format';
import { PageHeader } from './components/PageHeader';

const ROLE_LABELS: Record<Role, string> = {
  super_admin: 'Super admin',
  admin: 'Admin',
  manager: 'Manager',
  trainer: 'Trainer',
  learner: 'Student',
};

const STATUS: Record<EnrollmentStatus, { label: string; tone: 'success' | 'warning' | 'danger' }> = {
  approved: { label: 'Approved', tone: 'success' },
  pending: { label: 'Pending approval', tone: 'warning' },
  rejected: { label: 'Not approved', tone: 'danger' },
};

const SOURCE_LABELS: Record<string, string> = { start: 'Starting group', test: 'From your test scores', staff: 'Set by your staff' };

function Detail({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="min-w-0">
      <dt className="text-xs text-fg-subtle">{label}</dt>
      <dd className="mt-0.5 text-sm font-medium break-words text-fg">{children}</dd>
    </div>
  );
}

/** The signed-in user's profile: who they are, what they study, their courses and level. */
export default function ProfilePage() {
  const { user, refreshUser } = useAuthStore();
  const profile = useMyProfile();
  const form = useForm<{ full_name: string }>({ values: { full_name: user?.full_name ?? '' } });

  const save = useMutation({
    mutationFn: (values: { full_name: string }) => authApi.updateProfile(values.full_name.trim()),
    onSuccess: async () => {
      await refreshUser();
      toast.success('Your name has been updated.');
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  if (!user) return null;
  const student = user.role === 'learner';
  // The application's own organisation stays hidden from students.
  const organisation = user.organization && !(student && user.organization.is_platform) ? user.organization.name : null;

  return (
    <div className="mx-auto w-full max-w-3xl">
      <PageHeader title="Profile" description="Your details, courses and level group." />

      <Card>
        <div className="flex flex-wrap items-center gap-4">
          <span className="grid size-16 shrink-0 place-items-center rounded-full bg-primary font-display text-xl font-semibold text-fg-on-primary">
            {initials(user.full_name)}
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate font-display text-xl font-semibold text-fg">{user.full_name}</p>
            <p className="truncate text-sm text-fg-muted">{user.email}</p>
          </div>
          <Badge tone="accent">{ROLE_LABELS[user.role]}</Badge>
        </div>
        <dl className="mt-5 grid grid-cols-2 gap-4 sm:grid-cols-3">
          {organisation && <Detail label="Organisation">{organisation}</Detail>}
          <Detail label="Member since">{formatDate(user.created_at)}</Detail>
          {student && <Detail label="Pass-out year">{user.passout_year ?? ' - '}</Detail>}
          {student && <Detail label="Branch">{user.branch ?? ' - '}</Detail>}
          {student && (
            <Detail label="Batch">
              {profile.isPending ? <Skeleton className="h-4 w-24" /> : profile.data?.batches.join(', ') || 'Not in a batch yet'}
            </Detail>
          )}
          {student && user.level && <Detail label="Level group">{LEVEL_LABELS[user.level]}</Detail>}
        </dl>
        {student && (
          <p className="mt-4 text-xs text-fg-subtle">Your pass-out year, branch and batch are kept by your staff. Ask them if something is wrong.</p>
        )}
      </Card>

      <Card className="mt-4">
        <CardHeader title="Your name" description="Shown on your certificate and to your staff." />
        <form onSubmit={form.handleSubmit((values) => save.mutate(values))} className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <Input
            label="Full name"
            autoComplete="name"
            className="sm:min-w-72"
            {...form.register('full_name', { required: true, minLength: 2, maxLength: 80 })}
          />
          <Button type="submit" loading={save.isPending}>
            Save
          </Button>
        </form>
      </Card>

      {student && (
        <Card className="mt-4">
          <CardHeader title="Courses" description="Each course opens once your organisation approves it." />
          {user.enrollments.length === 0 ? (
            <p className="text-sm text-fg-muted">You have not asked for a course yet.</p>
          ) : (
            <ul className="divide-y divide-border">
              {user.enrollments.map((e) => (
                <li key={e.course} className="flex min-h-12 flex-wrap items-center justify-between gap-2 py-2">
                  <span className="text-sm font-medium text-fg">{e.course_title}</span>
                  <Badge tone={STATUS[e.status].tone}>
                    {e.status === 'pending' && <Clock className="size-3" aria-hidden />} {STATUS[e.status].label}
                  </Badge>
                </li>
              ))}
            </ul>
          )}
          <div className="mt-3">
            <ButtonLink to={ROUTES.chooseCourse} variant="secondary" size="sm">
              Switch or add courses
            </ButtonLink>
          </div>
        </Card>
      )}

      {student && (profile.data?.level_history.length ?? 0) > 0 && (
        <Card className="mt-4">
          <CardHeader title="Level group history" description="Your group moves as your test scores change." />
          <ol className="divide-y divide-border">
            {profile.data?.level_history.map((h) => (
              <li key={`${h.at}-${h.level}`} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
                <span className="font-medium text-fg">{LEVEL_LABELS[h.level]}</span>
                <span className="text-fg-muted">
                  {SOURCE_LABELS[h.source] ?? h.source} | {formatDate(h.at)}
                </span>
              </li>
            ))}
          </ol>
        </Card>
      )}
    </div>
  );
}

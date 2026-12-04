import { useMutation, useQueryClient } from '@tanstack/react-query';
import { ArrowRight, Clock, Send } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card, CardHeader } from '../../components/ui/Card';
import { MultiSelect } from '../../components/ui/Field';
import { toast } from '../../components/ui/Toast';
import { useAuthStore } from '../../features/auth/store';
import { useOpenCourses } from '../../features/courses/api';
import { requestCourses, type Enrollment, type EnrollmentStatus } from '../../features/enrollments/api';
import { useCourse } from '../../features/enrollments/activeCourse';
import { errorMessage } from '../../lib/api/errors';
import { cn } from '../../lib/cn';
import { PageHeader } from './components/PageHeader';

const STATUS: Record<EnrollmentStatus, { label: string; tone: 'success' | 'warning' | 'danger' }> = {
  approved: { label: 'Approved', tone: 'success' },
  pending: { label: 'Pending approval', tone: 'warning' },
  rejected: { label: 'Not approved', tone: 'danger' },
};

function CourseCard({ item, current, onOpen }: { item: Enrollment; current: boolean; onOpen: () => void }) {
  const status = STATUS[item.status];
  const usable = item.status !== 'rejected';
  return (
    <Card className={cn('flex h-full flex-col gap-3', current && 'border-primary')}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h2 className="text-lg font-semibold text-fg">{item.course_title}</h2>
        <Badge tone={status.tone}>
          {item.status === 'pending' && <Clock className="size-3" aria-hidden />} {status.label}
        </Badge>
      </div>
      {item.status === 'pending' && (
        <p className="text-sm text-fg-muted">You can go in now; its screens open as soon as it is approved.</p>
      )}
      {item.status === 'rejected' && item.note && <p className="text-sm text-fg-muted">{item.note}</p>}
      <div className="mt-auto">
        {usable && (
          <Button variant={current ? 'secondary' : 'primary'} onClick={onOpen}>
            {current ? 'Continue' : `Open ${item.course_title}`}
            <ArrowRight className="size-4" aria-hidden />
          </Button>
        )}
      </div>
    </Card>
  );
}

/** Students with more than one course pick which to work in; anyone can ask for another course. */
export default function ChooseCoursePage() {
  const user = useAuthStore((state) => state.user);
  const refreshUser = useAuthStore((state) => state.refreshUser);
  const course = useCourse();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const open = useOpenCourses();
  const [wanted, setWanted] = useState<string[]>([]);

  const all = user?.enrollments ?? [];
  const held = new Set(all.filter((e) => e.status !== 'rejected').map((e) => e.course));
  const options = (open.data ?? []).filter((c) => !held.has(c.key)).map((c) => ({ value: c.key, label: c.title, hint: c.description }));

  const ask = useMutation({
    mutationFn: () => requestCourses(wanted),
    onSuccess: async () => {
      setWanted([]);
      await refreshUser();
      toast.success('Request sent. You will get access once it is approved.');
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  const enter = (key: string) => {
    if (key !== course.enrollment?.course) queryClient.removeQueries(); // drawn for the other course
    course.choose(key);
    navigate(ROUTES.dashboard);
  };

  return (
    <div className="mx-auto w-full max-w-4xl">
      <PageHeader title="Your courses" description="Choose the course to work in. You can switch any time from your account menu." />
      {all.length > 0 && (
        <ul className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
          {all.map((item) => (
            <li key={item.course}>
              <CourseCard item={item} current={course.enrollment?.course === item.course} onOpen={() => enter(item.course)} />
            </li>
          ))}
        </ul>
      )}
      {options.length > 0 && (
        <Card>
          <CardHeader title="Ask for another course" description="Each request goes to your organisation for approval." />
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
            <MultiSelect
              label="Courses"
              options={options}
              values={wanted}
              onChange={setWanted}
              placeholder="Choose courses"
              className="sm:min-w-72"
            />
            <Button disabled={wanted.length === 0} loading={ask.isPending} onClick={() => ask.mutate()}>
              <Send className="size-4" aria-hidden />
              Send request
            </Button>
          </div>
        </Card>
      )}
    </div>
  );
}

import { Pencil, Plus } from 'lucide-react';
import { useState } from 'react';

import { Badge } from '../../../components/ui/Badge';
import { Card } from '../../../components/ui/Card';
import { IconButton } from '../../../components/ui/IconButton';
import { EmptyState, ErrorState, LoadingBlock } from '../../../components/ui/States';
import { Toolbar, ToolbarButton } from '../../../components/ui/Toolbar';
import { usePermission } from '../../../features/auth/permissions';
import { PERIOD_LABELS, useCourses, type Course } from '../../../features/courses/api';
import { CourseFormModal } from './CourseFormModal';

/** Courses (Placement, IELTS, later ones): what each opens and which questions it uses. */
export function CoursesPanel() {
  const courses = useCourses();
  const canWrite = usePermission('courses', 'write');
  const [editing, setEditing] = useState<Course | 'new' | null>(null);

  if (courses.isPending) return <LoadingBlock />;
  if (courses.isError) return <ErrorState message="We could not load the courses." onRetry={() => void courses.refetch()} />;

  const { courses: list, features } = courses.data;
  const info = (key: string) => features.find((f) => f.key === key);

  return (
    <div>
      <Toolbar actions={canWrite ? <ToolbarButton icon={Plus} label="New course" onClick={() => setEditing('new')} /> : undefined} />
      {list.length === 0 ? (
        <EmptyState title="No courses yet" description="Add a course so students can pick it when they register." />
      ) : (
        <ul className="grid grid-cols-[minmax(0,1fr)] gap-4 lg:grid-cols-2">
          {list.map((course) => (
            <li key={course.key}>
              <Card className="flex h-full flex-col gap-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <h3 className="text-lg font-semibold text-fg">{course.title}</h3>
                    <p className="text-xs text-fg-subtle">{course.key}</p>
                  </div>
                  <span className="flex shrink-0 items-center gap-1.5">
                    {!course.active && <Badge tone="neutral">Inactive</Badge>}
                    {course.active && !course.open_for_registration && <Badge tone="warning">Closed to sign-up</Badge>}
                    {course.active && course.open_for_registration && <Badge tone="success">Open</Badge>}
                    {canWrite && <IconButton icon={Pencil} label={`Edit ${course.title}`} size="sm" onClick={() => setEditing(course)} />}
                  </span>
                </div>
                {course.description && <p className="text-sm text-fg-muted">{course.description}</p>}
                <div>
                  <p className="text-xs text-fg-subtle">Opens</p>
                  <ul className="mt-1 list-inside list-disc text-sm text-fg">
                    {course.features.map((g) => (
                      <li key={g.feature}>
                        {info(g.feature)?.label ?? g.feature}
                        {g.limit != null && (
                          <span className="text-fg-muted">
                            {' '}
                            - {g.limit} {info(g.feature)?.unit ?? ''} {PERIOD_LABELS[g.period]}
                          </span>
                        )}
                      </li>
                    ))}
                  </ul>
                </div>
                <p className="mt-auto text-xs text-fg-subtle">
                  Questions from: {course.question_pools.map((p) => list.find((c) => c.key === p)?.title ?? p).join(', ')}
                </p>
              </Card>
            </li>
          ))}
        </ul>
      )}
      {editing && (
        <CourseFormModal
          course={editing === 'new' ? undefined : editing}
          courses={list}
          features={features}
          onClose={() => setEditing(null)}
        />
      )}
    </div>
  );
}

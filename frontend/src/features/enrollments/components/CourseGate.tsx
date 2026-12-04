import { Clock, Lock } from 'lucide-react';
import type { ReactNode } from 'react';
import { Navigate } from 'react-router';

import { ROUTES } from '../../../app/routes';
import { ButtonLink } from '../../../components/ui/Button';
import { EmptyState } from '../../../components/ui/States';
import type { Feature } from '../../courses/api';
import { useCourse } from '../activeCourse';

/**
 * A course screen. It opens when the student's chosen course is approved and
 * includes one of `anyOf` (any approved course when none is given). Otherwise the
 * student sees why: waiting for approval, or not part of the course. The API
 * checks the same rule on every call.
 */
export function CourseGate({ anyOf, children }: { anyOf?: Feature[]; children: ReactNode }) {
  const course = useCourse();
  if (course.needsChoice) return <Navigate to={ROUTES.chooseCourse} replace />;

  const allowed = course.staff || (anyOf ? anyOf.some(course.opens) : course.approved);
  if (allowed) return <>{children}</>;

  const title = course.enrollment?.course_title;
  const waiting = course.enrollment?.status === 'pending' && (!anyOf || anyOf.some(course.has));
  const action = (
    <ButtonLink to={course.enrollments.length > 1 ? ROUTES.chooseCourse : ROUTES.dashboard} variant="secondary">
      {course.enrollments.length > 1 ? 'Switch course' : 'Back to home'}
    </ButtonLink>
  );

  if (waiting) {
    return (
      <EmptyState
        icon={<Clock className="size-8" aria-hidden />}
        title="Pending approval"
        description={`Your ${title} course is waiting for approval. This opens as soon as it is approved; everything else is ready to use now.`}
        action={action}
      />
    );
  }
  if (!course.enrollment) {
    return (
      <EmptyState
        icon={<Lock className="size-8" aria-hidden />}
        title="No course yet"
        description="Ask for a course to open this. You can keep using the dictionary and your settings meanwhile."
        action={<ButtonLink to={ROUTES.chooseCourse}>Choose a course</ButtonLink>}
      />
    );
  }
  return (
    <EmptyState
      icon={<Lock className="size-8" aria-hidden />}
      title={`Not part of ${title}`}
      description="This screen comes with a different course. Ask for that course, or switch to it if you have it."
      action={<ButtonLink to={ROUTES.chooseCourse}>My courses</ButtonLink>}
    />
  );
}

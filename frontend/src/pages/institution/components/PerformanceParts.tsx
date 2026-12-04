import { Badge } from '../../../components/ui/Badge';
import { Card } from '../../../components/ui/Card';
import { Modal } from '../../../components/ui/Modal';
import { Alert, EmptyState, LoadingBlock } from '../../../components/ui/States';
import { useStudentCourses, type PerformanceNode } from '../../../features/analytics/api';
import { errorMessage } from '../../../lib/api/errors';

export const pct = (value: number | null) => (value == null ? ' - ' : `${value.toFixed(0)}%`);
export const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

/** The scores of a group (or one student): tests, practice, interview prep and IELTS. */
export function Figures({ node, compact = false }: { node: PerformanceNode; compact?: boolean }) {
  return (
    <dl className={compact ? 'grid grid-cols-2 gap-3 text-sm sm:grid-cols-4' : 'grid grid-cols-2 gap-3 text-sm sm:grid-cols-4 xl:grid-cols-7'}>
      {[
        ['Average score', pct(node.average)],
        ['Attempted', `${node.attempted} of ${node.students}`],
        ['Completion', pct(node.completion)],
        ['Tests taken', String(node.tests_taken)],
        ['Practice accuracy', pct(node.practice)],
        ['Interview prep', pct(node.interview)],
        ['IELTS band', node.ielts_band == null ? ' - ' : node.ielts_band.toFixed(1)],
      ].map(([label, value]) => (
        <div key={label}>
          <dt className="text-xs text-fg-muted">{label}</dt>
          <dd className="font-display text-lg font-semibold text-fg tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Levels({ node }: { node: PerformanceNode }) {
  return (
    <p className="flex flex-wrap gap-1.5">
      <Badge>Beginner {node.levels.beginner}</Badge>
      <Badge tone="info">Intermediate {node.levels.intermediate}</Badge>
      <Badge tone="success">Advanced {node.levels.advanced}</Badge>
    </p>
  );
}

/** One student: all courses together, then each course they are enrolled in. */
export function StudentCoursesModal({ userId, name, onClose }: { userId: string; name: string; onClose: () => void }) {
  const data = useStudentCourses(userId);
  const student = data.data;
  return (
    <Modal open onClose={onClose} size="lg" title={name} description="Scores over every course, then course by course.">
      {data.isPending ? (
        <LoadingBlock />
      ) : data.isError || !student ? (
        <Alert tone="danger">{errorMessage(data.error)}</Alert>
      ) : (
        <div className="space-y-3">
          <p className="text-xs text-fg-muted">
            {student.email} | {student.passout_year ?? 'no year'} | {student.branch ?? 'no branch'}
            {student.level ? ` | ${capital(student.level)}` : ''}
          </p>
          <Card className="space-y-3">
            <h3 className="text-sm font-semibold text-fg">{student.overall.label}</h3>
            <Figures node={student.overall} compact />
          </Card>
          {student.courses.length === 0 ? (
            <EmptyState title="No courses yet" description="This student has not enrolled in a course." />
          ) : (
            student.courses.map((course) => (
              <Card key={course.key} className="space-y-3">
                <h3 className="text-sm font-semibold text-fg">{course.label}</h3>
                <Figures node={course} compact />
              </Card>
            ))
          )}
        </div>
      )}
    </Modal>
  );
}

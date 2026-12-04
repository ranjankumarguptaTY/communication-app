import { ChevronRight, Users } from 'lucide-react';
import { useState, type ReactNode } from 'react';

import { Badge } from '../../../components/ui/Badge';
import { Button } from '../../../components/ui/Button';
import { Card } from '../../../components/ui/Card';
import { Breadcrumb } from '../../../components/ui/Nav';
import { Pagination } from '../../../components/ui/Pagination';
import { ProgressBar } from '../../../components/ui/ProgressBar';
import { EmptyState, ErrorState, LoadingBlock } from '../../../components/ui/States';
import { Segmented } from '../../../components/ui/Tabs';
import { Toolbar } from '../../../components/ui/Toolbar';
import { errorMessage } from '../../../lib/api/errors';
import { cn } from '../../../lib/cn';
import { formatDateTime } from '../../../lib/format';
import { VERDICT } from '../../questions/components/EvaluationPanel';
import { scopeFor, TakeTestButton } from './TakeTestButton';
import { LEVEL_NAMES, PILLARS, useTree, type Cohort, type Pillar, type TreeLevel, type TreeNode, type TreePath } from '../api';

const EMPTY: Record<Exclude<Pillar, 'tests'>, string> = {
  practice: 'Practice answers show up here, grouped by component, module, area and topic.',
  ielts: 'IELTS prep answers show up here, by section and topic.',
  interview: 'Finished AI HR interviews and group discussions show up here, question by question.',
};

interface Step {
  level: TreeLevel;
  path: TreePath;
  label: string; // breadcrumb text for this step
  /** the test's score, shown first when a test is opened */
  score?: number;
  /** breadcrumb shows the label alone, not "Level: label" */
  plain?: boolean;
}

type View = 'test' | 'component';

/** The two ways in: test by test, or every test rolled up by component. */
const ROOTS: Record<View, Step> = {
  test: { level: 'test', path: {}, label: 'All tests' },
  component: { level: 'component', path: {}, label: 'All components' },
};
const ROOT = ROOTS.test;

/** Where each pillar's tree starts. Practice and IELTS have no tests, so they start at components. */
function rootFor(pillar: Pillar, view: View): Step {
  if (pillar === 'practice' || pillar === 'ielts') return { level: 'component', path: {}, label: 'All components' };
  if (pillar === 'interview') return { level: 'test', path: {}, label: 'All sessions' };
  return ROOTS[view];
}
const VIEWS = [
  { key: 'test' as const, label: 'By test' },
  { key: 'component' as const, label: 'By component' },
];

/** Where opening a node leads: the next level, narrowed to that node. */
function next(step: Step, node: TreeNode): Step | null {
  const p = step.path;
  switch (step.level) {
    case 'test':
      return { level: 'question', path: { test_id: node.key }, label: node.label, score: node.percent };
    case 'question':
      return node.component
        ? { level: 'component', path: { ...p, component: node.component }, label: node.label }
        : null;
    case 'component':
      return { level: 'module', path: { ...p, component: node.key }, label: node.label };
    case 'module':
      return { level: 'area', path: { ...p, module: node.key }, label: node.label };
    case 'area':
      return { level: 'topic', path: { ...p, area: node.key }, label: node.label };
    default:
      return null;
  }
}

function tone(percent: number): 'success' | 'warning' | 'danger' {
  return percent >= 75 ? 'success' : percent >= 40 ? 'warning' : 'danger';
}

function NodeRow({
  node,
  level,
  showStudents,
  onOpen,
  action,
}: {
  node: TreeNode;
  level: TreeLevel;
  showStudents: boolean;
  onOpen?: () => void;
  action?: ReactNode;
}) {
  const levels = node.levels;
  const verdict = node.verdict ? VERDICT[node.verdict] : null;
  return (
    <Card padded={false} className="space-y-3 p-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start">
        <div className="min-w-0 flex-1">
          <p className="font-medium break-words text-fg">{node.label}</p>
          <div className="mt-1 flex flex-wrap items-center gap-1.5 text-xs text-fg-muted">
            {node.type && <Badge tone="info">{node.type}</Badge>}
            {verdict && (
              <Badge className={verdict.tone}>
                <verdict.Icon className="size-3.5" aria-hidden /> {verdict.label}
              </Badge>
            )}
            {node.submitted_at && <span>{formatDateTime(node.submitted_at)}</span>}
            {showStudents && (
              <span className="inline-flex items-center gap-1">
                <Users className="size-3.5" aria-hidden /> {node.students}
              </span>
            )}
            <span>
              {node.answers} answer{node.answers === 1 ? '' : 's'}
            </span>
          </div>
        </div>
        {(onOpen || action) && (
          <div className="flex flex-wrap gap-2 self-start sm:shrink-0">
            {action}
            {onOpen && (
              <Button size="sm" variant="secondary" onClick={onOpen} aria-label={`Open ${node.label}`}>
                {level === 'question' ? 'Open component' : 'Go deeper'} <ChevronRight className="size-4" aria-hidden />
              </Button>
            )}
          </div>
        )}
      </div>
      {node.reason && <p className="text-sm text-fg">{node.reason}</p>}
      <ProgressBar value={node.percent} tone={tone(node.percent)} label="Score" valueLabel={`${node.percent.toFixed(0)}%`} />
      {(levels || node.completion != null) && (
        <p className="flex flex-wrap gap-x-3 gap-y-1 text-xs text-fg-muted">
          {node.completion != null && <span className="font-medium text-fg">{node.completion.toFixed(0)}% completed</span>}
          {levels && (
            <span>
              Beginner {levels.beginner} | Intermediate {levels.intermediate} | Advanced {levels.advanced}
            </span>
          )}
        </p>
      )}
      {!verdict && (
        <p className="flex flex-wrap gap-x-3 gap-y-1 text-xs text-fg-muted">
          <span className="text-success">{node.correct} correct</span>
          <span className="text-warning">{node.partly} partly</span>
          <span className="text-danger">{node.wrong} wrong</span>
          <span>{node.unanswered} not answered</span>
        </p>
      )}
    </Card>
  );
}

/**
 * The test tree, opened one level at a time with a breadcrumb back up:
 * Test -> Question -> Component -> Module -> Area -> Topic. "All tests" skips
 * straight to components across every test.
 */
export function TestTree({ who, emptyHint, filters }: { who: 'me' | Cohort; emptyHint: string; filters?: ReactNode }) {
  const [pillar, setPillar] = useState<Pillar>('tests');
  const [trail, setTrail] = useState<Step[]>([ROOT]);
  const [page, setPage] = useState(1);
  const step = trail[trail.length - 1] ?? ROOT;
  const view: View = trail[0]?.level === 'component' ? 'component' : 'test';
  const nodes = useTree(who, step.level, step.path, page, pillar);
  const single = who === 'me' || Boolean(who.user_id);

  const go = (steps: Step[]) => {
    setTrail(steps);
    setPage(1);
  };

  // At the top the view switch says where you are; the trail appears only
  // once you open something, so nothing is said twice.
  const crumbs = trail.map((s, i) => ({
    label: i === 0 || s.plain ? s.label : `${LEVEL_NAMES[trail[i - 1]?.level ?? 'test']}: ${s.label}`,
  }));

  return (
    <div>
      <Toolbar
        actions={
          <>
            {filters}
            {pillar === 'tests' && (
              <Segmented label="Group results" options={VIEWS} value={view} onChange={(v) => go([ROOTS[v]])} />
            )}
          </>
        }
      >
        <Segmented
          label="Results from"
          options={PILLARS}
          value={pillar}
          onChange={(p) => {
            setPillar(p);
            go([rootFor(p, 'test')]);
          }}
        />
      </Toolbar>
      {trail.length > 1 && (
        <Breadcrumb label="Tree path" items={crumbs} onSelect={(i) => go(trail.slice(0, i + 1))} className="mb-2" />
      )}

      {step.level === 'question' && step.score != null && step.path.test_id && (
        <Card className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-sm text-fg-muted">Test score</p>
            <p className="font-display text-3xl font-semibold text-fg tabular-nums">{step.score.toFixed(0)}%</p>
          </div>
          <Button
            onClick={() =>
              go([...trail, { level: 'component', path: { test_id: step.path.test_id }, label: 'Components', plain: true }])
            }
          >
            Continue to components <ChevronRight className="size-4" aria-hidden />
          </Button>
        </Card>
      )}

      {nodes.isPending ? (
        <LoadingBlock />
      ) : nodes.isError ? (
        <ErrorState message={errorMessage(nodes.error)} onRetry={() => void nodes.refetch()} />
      ) : nodes.data.items.length === 0 ? (
        <EmptyState title="Nothing here yet" description={pillar === 'tests' ? emptyHint : EMPTY[pillar]} />
      ) : (
        <ul className={cn('space-y-2', nodes.isFetching && 'opacity-70')} aria-label={`${LEVEL_NAMES[step.level]}s`}>
          {nodes.data.items.map((node) => {
            const target = next(step, node);
            const scope = who === 'me' && (pillar === 'tests' || pillar === 'practice') ? scopeFor(step.level, step.path, node) : null;
            return (
              <li key={node.key}>
                <NodeRow
                  node={node}
                  level={step.level}
                  showStudents={!single}
                  onOpen={target ? () => go([...trail, target]) : undefined}
                  action={scope ? <TakeTestButton scope={scope} label={node.label} /> : undefined}
                />
              </li>
            );
          })}
        </ul>
      )}
      {step.level === 'topic' && <p className="mt-2 text-xs text-fg-subtle">Topic is the last level.</p>}
      <Pagination pinned data={nodes.data} onChange={setPage} />
    </div>
  );
}

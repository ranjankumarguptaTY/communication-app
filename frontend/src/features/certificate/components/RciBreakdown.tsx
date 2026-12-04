import { ProgressBar } from '../../../components/ui/ProgressBar';
import { ScoreRing } from '../../../components/ui/ScoreRing';
import { DIMENSION_LABELS, DIMENSION_ORDER } from '../../catalog/dimensions';
import { DIMENSION_MAX, HALF_MAX, MAX_SCORE, SCORE_ABBR } from '../../../lib/config';

interface Props {
  score: number;
  level: string;
  cefr: string;
  dimensions: Record<string, number>;
  /** Null on certificates issued before the communication / placement split. */
  communication: number | null;
  placement: number | null;
}

/**
 * The RCI ring, its two halves (communication and placement) and the
 * communication dimensions. Only dimensions a module feeds are listed.
 */
export function RciBreakdown({ score, level, cefr, dimensions, communication, placement }: Props) {
  const dims = DIMENSION_ORDER.filter((key) => key in dimensions);
  return (
    <div className="grid grid-cols-1 gap-6 sm:grid-cols-[200px_minmax(0,1fr)] sm:items-center">
      <ScoreRing
        value={score}
        max={MAX_SCORE}
        caption={`${level} | ${cefr}`}
        label={`${SCORE_ABBR} score`}
        size={180}
      />
      <div className="min-w-0 space-y-5">
        {communication !== null && placement !== null && (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <ProgressBar
              label="Communication"
              value={communication}
              max={HALF_MAX}
              valueLabel={`${communication}/${HALF_MAX}`}
            />
            <ProgressBar
              label="Placement readiness"
              value={placement}
              max={HALF_MAX}
              tone="accent"
              valueLabel={`${placement}/${HALF_MAX}`}
            />
          </div>
        )}
        {dims.length > 0 && (
          <div>
            {communication !== null && (
              <h3 className="mb-2 text-xs font-semibold tracking-wide text-fg-subtle uppercase">
                Communication dimensions
              </h3>
            )}
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {dims.map((key) => (
                <ProgressBar
                  key={key}
                  label={DIMENSION_LABELS[key]}
                  value={dimensions[key] ?? 0}
                  max={DIMENSION_MAX}
                  valueLabel={`${dimensions[key] ?? 0}/${DIMENSION_MAX}`}
                />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

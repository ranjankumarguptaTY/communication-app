import { Mic, RotateCcw, Square } from 'lucide-react';

import { Button } from '../../components/ui/Button';
import { Alert } from '../../components/ui/States';
import { Textarea } from '../../components/ui/Field';
import { cn } from '../../lib/cn';
import { formatClock } from '../../lib/format';
import type { SpeechRecorder } from './useSpeechRecorder';

/**
 * Record-or-type control. On a landscape phone the controls sit beside the
 * transcript so the record button stays on screen.
 */
export function SpeechRecorderPanel({
  recorder,
  maxSeconds,
  label = 'Your answer',
  disabled = false,
}: {
  recorder: SpeechRecorder;
  maxSeconds?: number;
  label?: string;
  disabled?: boolean;
}) {
  const { recording, transcribing, transcript, interim, elapsed, error, supported, start, stop, reset, setTranscript } =
    recorder;

  return (
    <div className="space-y-4 short:grid short:grid-cols-2 short:items-start short:gap-4 short:space-y-0">
      <div className="flex flex-col items-center gap-3 rounded-2xl border border-border bg-surface-2 p-5">
        <button
          type="button"
          disabled={disabled || !supported || transcribing}
          onClick={recording ? stop : start}
          aria-label={recording ? 'Stop recording' : 'Start recording'}
          className={cn(
            'grid size-18 place-items-center rounded-full transition disabled:opacity-50',
            recording
              ? 'bg-danger text-fg-on-primary shadow-md'
              : 'bg-primary text-fg-on-primary hover:bg-primary-hover',
          )}
        >
          {recording ? <Square className="size-6 fill-current" aria-hidden /> : <Mic className="size-7" aria-hidden />}
        </button>

        <div className="text-center" aria-live="polite">
          <p className="font-display text-xl font-semibold text-fg tabular-nums">
            {formatClock(elapsed)}
            {maxSeconds ? <span className="text-sm text-fg-subtle"> / {formatClock(maxSeconds)}</span> : null}
          </p>
          <p className="mt-0.5 text-xs text-fg-muted">
            {recording
              ? 'Recording - speak clearly'
              : transcribing
                ? 'Writing down what you said...'
                : supported
                  ? 'Tap to record'
                  : 'Type your answer below'}
          </p>
        </div>

        {(transcript || interim) && !recording && !transcribing && (
          <Button variant="ghost" size="sm" onClick={reset} disabled={disabled}>
            <RotateCcw className="size-3.5" aria-hidden /> Start over
          </Button>
        )}
      </div>

      <div className="space-y-3">
        {error && <Alert tone="warning">{error}</Alert>}
        {!supported && (
          <Alert tone="info">
            This browser cannot transcribe speech. You can type your answer instead - it is scored the same way.
          </Alert>
        )}
        <Textarea
          label={label}
          value={transcript + (interim ? ` ${interim}` : '')}
          onChange={(event) => setTranscript(event.target.value)}
          disabled={disabled || recording || transcribing}
          placeholder={supported ? 'Your words appear here as you speak...' : 'Type your answer...'}
          className="min-h-28"
        />
      </div>
    </div>
  );
}

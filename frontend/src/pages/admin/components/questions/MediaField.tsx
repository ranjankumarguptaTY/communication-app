import { Music, Trash2, Upload } from 'lucide-react';
import { useId, useState } from 'react';

import { Spinner } from '../../../../components/ui/States';
import { toast } from '../../../../components/ui/Toast';
import { mediaUrl, uploadMedia } from '../../../../features/questions/api';
import { errorMessage } from '../../../../lib/api/errors';

const ACCEPT = {
  image: 'image/png,image/jpeg,image/webp',
  audio: 'audio/mpeg,audio/wav,audio/ogg,audio/webm,audio/mp4',
} as const;

/**
 * Uploads images or one audio clip and keeps their media tokens. The server
 * checks the real file type from its bytes; `accept` only filters the picker.
 */
export function MediaField({
  kind,
  label,
  hint,
  tokens,
  max,
  onChange,
}: {
  kind: 'image' | 'audio';
  label: string;
  hint?: string;
  tokens: string[];
  max: number;
  onChange: (tokens: string[]) => void;
}) {
  const id = useId();
  const [busy, setBusy] = useState(false);

  const upload = async (files: FileList | null) => {
    if (!files?.length) return;
    setBusy(true);
    try {
      const room = max - tokens.length;
      const added: string[] = [];
      for (const file of Array.from(files).slice(0, Math.max(room, kind === 'audio' ? 1 : 0))) {
        added.push((await uploadMedia(file)).token);
      }
      onChange(kind === 'audio' ? added.slice(-1) : [...tokens, ...added].slice(0, max));
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <p className="mb-1.5 text-sm font-medium text-fg">{label}</p>
      {hint && <p className="mb-2 text-xs text-fg-subtle">{hint}</p>}
      <div className="flex flex-wrap gap-3">
        {tokens.map((token) => (
          <div key={token} className="relative rounded-xl border border-border bg-surface-2 p-2">
            {kind === 'image' ? (
              <img src={mediaUrl(token)} alt="" className="h-24 w-auto max-w-40 rounded-lg object-contain" />
            ) : (
              <div className="flex items-center gap-2 pr-10">
                <Music className="size-4 text-fg-subtle" aria-hidden />
                <audio controls src={mediaUrl(token)} className="h-10 w-56 max-w-full" />
              </div>
            )}
            <button
              type="button"
              aria-label={`Remove ${kind}`}
              onClick={() => onChange(tokens.filter((t) => t !== token))}
              className="absolute top-1 right-1 grid size-9 place-items-center rounded-full bg-surface text-fg-subtle shadow-sm hover:text-danger"
            >
              <Trash2 className="size-4" aria-hidden />
            </button>
          </div>
        ))}
        {(tokens.length < max || kind === 'audio') && (
          <label
            htmlFor={id}
            className="flex min-h-11 cursor-pointer items-center gap-2 rounded-xl border border-dashed border-border-strong px-4 py-3 text-sm text-fg-muted hover:bg-surface-2"
          >
            {busy ? <Spinner className="size-4" /> : <Upload className="size-4" aria-hidden />}
            {tokens.length && kind === 'audio' ? 'Replace audio' : `Upload ${kind}`}
            <input
              id={id}
              type="file"
              className="sr-only"
              accept={ACCEPT[kind]}
              multiple={kind === 'image' && max > 1}
              disabled={busy}
              onChange={(event) => {
                void upload(event.target.files);
                event.target.value = '';
              }}
            />
          </label>
        )}
      </div>
    </div>
  );
}

import { FileText, Trash2, Upload } from 'lucide-react';
import { useId, useState } from 'react';

import { Badge } from '../../../components/ui/Badge';
import { Button } from '../../../components/ui/Button';
import { Textarea } from '../../../components/ui/Field';
import { Modal } from '../../../components/ui/Modal';
import { LoadingBlock } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import { errorMessage } from '../../../lib/api/errors';
import { formatDateTime } from '../../../lib/format';
import {
  RESUME_ACCEPT,
  RESUME_MAX_BYTES,
  RESUME_MIN_CHARS,
  RESUME_PASTE_MAX,
  useDeleteResume,
  useMyResume,
  useSaveResume,
  type Resume,
} from '../api';

const SOURCE_LABEL: Record<Resume['source'], string> = { pdf: 'PDF', docx: 'Word', text: 'Text file', pasted: 'Pasted text' };

function ResumeForm({ onDone }: { onDone?: () => void }) {
  const inputId = useId();
  const save = useSaveResume();
  const [pasting, setPasting] = useState(false);
  const [text, setText] = useState('');

  const submit = (input: { file: File } | { text: string }) =>
    save.mutate(input, {
      onSuccess: () => {
        toast.success('Resume saved.');
        setText('');
        onDone?.();
      },
      onError: (error) => toast.error(errorMessage(error)),
    });

  const onFile = (file: File | undefined) => {
    if (!file) return;
    if (file.size > RESUME_MAX_BYTES) {
      toast.error('A resume file can be at most 2 MB.');
      return;
    }
    submit({ file });
  };

  if (pasting) {
    const length = text.trim().length;
    return (
      <div className="space-y-3">
        <Textarea
          label="Paste your resume"
          rows={8}
          maxLength={RESUME_PASTE_MAX}
          value={text}
          onChange={(e) => setText(e.target.value)}
          hint={length < RESUME_MIN_CHARS ? `At least ${RESUME_MIN_CHARS} characters (${length} so far).` : `${length} characters`}
        />
        <div className="flex flex-col gap-2 sm:flex-row">
          <Button disabled={length < RESUME_MIN_CHARS} loading={save.isPending} onClick={() => submit({ text })}>
            Save resume
          </Button>
          <Button variant="ghost" onClick={() => setPasting(false)}>
            Upload a file instead
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <label
        htmlFor={inputId}
        className="flex min-h-28 cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-border bg-surface-2 p-5 text-center hover:border-primary focus-within:border-primary"
      >
        <Upload className="size-6 text-primary" aria-hidden />
        <span className="text-sm font-medium text-fg">{save.isPending ? 'Reading your resume...' : 'Upload your resume'}</span>
        <span className="text-xs text-fg-muted">PDF, Word (.docx) or text, up to 2 MB. Only the text is kept.</span>
        <input
          id={inputId}
          type="file"
          accept={RESUME_ACCEPT}
          className="sr-only"
          disabled={save.isPending}
          onChange={(e) => {
            onFile(e.target.files?.[0]);
            e.target.value = '';
          }}
        />
      </label>
      <Button variant="ghost" size="sm" onClick={() => setPasting(true)}>
        Or paste the text
      </Button>
    </div>
  );
}

function ResumeSummary({ resume, onReplace }: { resume: Resume; onReplace: () => void }) {
  const remove = useDeleteResume();
  const [confirming, setConfirming] = useState(false);
  const { profile } = resume;

  return (
    <div className="space-y-3">
      <div className="flex items-start gap-3">
        <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-primary-soft text-primary-soft-fg">
          <FileText className="size-5" aria-hidden />
        </span>
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold text-fg">{resume.file_name ?? SOURCE_LABEL[resume.source]}</p>
          <p className="text-xs text-fg-muted">
            {SOURCE_LABEL[resume.source]} | {resume.chars.toLocaleString()} characters | {formatDateTime(resume.uploaded_at)}
          </p>
        </div>
      </div>
      {profile.headline && <p className="text-sm break-words text-fg">{profile.headline}</p>}
      {profile.skills.length > 0 && (
        <p className="flex flex-wrap gap-1.5">
          {profile.skills.map((skill) => (
            <Badge key={skill}>{skill}</Badge>
          ))}
        </p>
      )}
      {profile.projects.length > 0 && (
        <ul className="list-disc space-y-1 pl-5 text-sm text-fg-muted">
          {profile.projects.map((project) => (
            <li key={project} className="break-words">
              {project}
            </li>
          ))}
        </ul>
      )}
      <details className="text-sm">
        <summary className="min-h-11 cursor-pointer py-2 font-medium text-primary">See the text we read</summary>
        <pre className="max-h-64 overflow-auto rounded-xl bg-surface-2 p-3 font-sans text-xs whitespace-pre-wrap text-fg-muted">{resume.text}</pre>
      </details>
      <div className="flex flex-wrap gap-2">
        <Button variant="secondary" size="sm" onClick={onReplace}>
          Replace
        </Button>
        <Button variant="ghost" size="sm" onClick={() => setConfirming(true)}>
          <Trash2 className="size-4" aria-hidden /> Delete
        </Button>
      </div>
      <Modal
        open={confirming}
        onClose={() => setConfirming(false)}
        title="Delete your resume?"
        footer={
          <>
            <Button variant="secondary" onClick={() => setConfirming(false)}>
              Keep it
            </Button>
            <Button
              variant="danger"
              loading={remove.isPending}
              onClick={() =>
                remove.mutate(undefined, {
                  onSuccess: () => setConfirming(false),
                  onError: (error) => toast.error(errorMessage(error)),
                })
              }
            >
              Delete
            </Button>
          </>
        }
      >
        <p className="text-sm text-fg-muted">The HR interview needs a resume. You can add one again at any time.</p>
      </Modal>
    </div>
  );
}

/** The student's resume on file, or a form to add one. */
export function ResumePanel() {
  const resume = useMyResume();
  const [replacing, setReplacing] = useState(false);

  if (resume.isPending) return <LoadingBlock />;
  if (!resume.data || replacing) {
    return (
      <div className="space-y-2">
        <ResumeForm onDone={() => setReplacing(false)} />
        {replacing && (
          <Button variant="ghost" size="sm" onClick={() => setReplacing(false)}>
            Cancel
          </Button>
        )}
      </div>
    );
  }
  return <ResumeSummary resume={resume.data} onReplace={() => setReplacing(true)} />;
}

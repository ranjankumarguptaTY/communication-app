import { Download, FileSpreadsheet, FileArchive } from 'lucide-react';
import { useId, useState } from 'react';

import { Button } from '../../../../components/ui/Button';
import { Select } from '../../../../components/ui/Field';
import { Modal } from '../../../../components/ui/Modal';
import { Alert } from '../../../../components/ui/States';
import { toast } from '../../../../components/ui/Toast';
import { bulkUpload, downloadTemplate, useBankMutation, useQuestionTypes } from '../../../../features/questions/api';
import type { BulkResult, QuestionType } from '../../../../features/questions/types';
import { errorMessage } from '../../../../lib/api/errors';

function FilePick({
  label,
  hint,
  accept,
  file,
  icon,
  onPick,
}: {
  label: string;
  hint: string;
  accept: string;
  file: File | null;
  icon: React.ReactNode;
  onPick: (file: File | null) => void;
}) {
  const id = useId();
  return (
    <label
      htmlFor={id}
      className="flex min-h-16 cursor-pointer items-center gap-3 rounded-xl border border-dashed border-border-strong px-4 py-3 hover:bg-surface-2"
    >
      <span className="text-fg-subtle">{icon}</span>
      <span className="min-w-0">
        <span className="block text-sm font-medium text-fg">{file ? file.name : label}</span>
        <span className="block text-xs text-fg-subtle">{hint}</span>
      </span>
      <input id={id} type="file" className="sr-only" accept={accept} onChange={(e) => onPick(e.target.files?.[0] ?? null)} />
    </label>
  );
}

/**
 * Bulk upload, TF style: download the template for a type, fill one row per
 * question, upload it (plus a zip of the images and audio the rows name).
 * All or nothing - any bad row stops the upload and every error is listed.
 */
export function BulkUploadModal({ onClose }: { onClose: () => void }) {
  const types = useQuestionTypes();
  const [type, setType] = useState<QuestionType>('MCQ');
  const [sheet, setSheet] = useState<File | null>(null);
  const [zip, setZip] = useState<File | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [result, setResult] = useState<BulkResult | null>(null);

  const upload = useBankMutation(({ s, z }: { s: File; z: File | null }) => bulkUpload(s, z), {
    onSuccess: (data) => {
      setResult(data);
      if (data.created) toast.success(`${data.created} question${data.created === 1 ? '' : 's'} added.`);
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  const template = async () => {
    setDownloading(true);
    try {
      await downloadTemplate(type);
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setDownloading(false);
    }
  };

  return (
    <Modal
      open
      onClose={onClose}
      size="lg"
      title="Bulk upload questions"
      description="One row per question. Nothing is saved unless every row is valid."
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            {result?.created ? 'Done' : 'Cancel'}
          </Button>
          <Button
            disabled={!sheet}
            loading={upload.isPending}
            onClick={() => {
              if (!sheet) return;
              setResult(null);
              upload.mutate({ s: sheet, z: zip });
            }}
          >
            Upload
          </Button>
        </>
      }
    >
      <ol className="space-y-4">
        <li>
          <p className="mb-2 text-sm font-semibold text-fg">1. Download the template</p>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
            <div className="flex-1">
              <Select
                label="Question type"
                value={type}
                onChange={(value) => setType(value as QuestionType)}
                options={(types.data ?? []).map((t) => ({ value: t.type, label: t.label }))}
              />
            </div>
            <Button variant="secondary" loading={downloading} onClick={() => void template()}>
              <Download className="size-4" aria-hidden /> Template
            </Button>
          </div>
          <p className="mt-2 text-xs text-fg-subtle">
            It has an example row, an Instructions sheet for every column, and the Catalogue of component, module,
            area and topic names to use. Rows of different types can share one sheet.
          </p>
        </li>
        <li className="space-y-2">
          <p className="text-sm font-semibold text-fg">2. Upload the filled sheet</p>
          <FilePick
            label="Choose the .xlsx file"
            hint="Up to 1000 rows, 5 MB."
            accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            file={sheet}
            icon={<FileSpreadsheet className="size-5" aria-hidden />}
            onPick={setSheet}
          />
          <FilePick
            label="Media zip (optional)"
            hint="Images and audio named in questionImages / audioFile. Up to 50 MB."
            accept=".zip,application/zip"
            file={zip}
            icon={<FileArchive className="size-5" aria-hidden />}
            onPick={setZip}
          />
        </li>
      </ol>

      {result && result.errors.length > 0 && (
        <div className="mt-5">
          <Alert tone="danger">
            Nothing was saved: {result.errors.length} problem{result.errors.length === 1 ? '' : 's'} found. Fix them
            and upload again.
          </Alert>
          <div className="scroll-x mt-3 max-h-72 overflow-y-auto rounded-xl border border-border">
            <table className="w-full min-w-120 text-left text-sm">
              <thead className="sticky top-0 bg-surface-2 text-xs text-fg-muted">
                <tr>
                  <th className="px-3 py-2 font-medium">Row</th>
                  <th className="px-3 py-2 font-medium">Column</th>
                  <th className="px-3 py-2 font-medium">Problem</th>
                </tr>
              </thead>
              <tbody>
                {result.errors.map((e, i) => (
                  <tr key={i} className="border-t border-border">
                    <td className="px-3 py-2 tabular-nums">{e.row || ' - '}</td>
                    <td className="px-3 py-2">
                      <code>{e.column || ' - '}</code>
                    </td>
                    <td className="px-3 py-2 text-fg">{e.message}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      {result && result.errors.length === 0 && (
        <div className="mt-5">
          <Alert tone="success">
            {result.created} question{result.created === 1 ? '' : 's'} added to the bank.
          </Alert>
        </div>
      )}
    </Modal>
  );
}

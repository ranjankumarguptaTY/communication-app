import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { useNavigate } from 'react-router';

import { ROUTES } from '../../../app/routes';
import { Button } from '../../../components/ui/Button';
import { Input, Textarea } from '../../../components/ui/Field';
import { Segmented } from '../../../components/ui/Tabs';
import { toast } from '../../../components/ui/Toast';
import { errorMessage } from '../../../lib/api/errors';
import { startInterview, useInterviewOptions } from '../api';

type ResumeChoice = 'use' | 'skip';

/**
 * Start an AI HR round: the role is typed (required); a job description can be
 * pasted and the saved resume used, both optional. The AI writes the questions
 * from whatever is given.
 */
export function StartInterviewForm({ hasResume }: { hasResume: boolean }) {
  const navigate = useNavigate();
  const options = useInterviewOptions();
  const [role, setRole] = useState('');
  const [jd, setJd] = useState('');
  const [resume, setResume] = useState<ResumeChoice>('use');
  const roleMax = options.data?.role_max ?? 120;
  const jdMax = options.data?.job_description_max ?? 8000;
  const trimmed = role.trim();

  const start = useMutation({
    mutationFn: () =>
      startInterview({
        role: trimmed,
        job_description: jd.trim() || undefined,
        use_resume: hasResume && resume === 'use',
      }),
    onSuccess: (interview) => navigate(ROUTES.interview(interview.id)),
    onError: (error) => toast.error(errorMessage(error)),
  });

  return (
    <form
      className="space-y-4"
      onSubmit={(event) => {
        event.preventDefault();
        if (trimmed.length >= 2) start.mutate();
      }}
    >
      <Input
        label="Role you are preparing for"
        placeholder="e.g. Java developer, Business analyst, Sales executive"
        value={role}
        maxLength={roleMax}
        onChange={(event) => setRole(event.target.value)}
        required
      />
      <Textarea
        label="Job description (optional)"
        hint="Paste the job post to get questions about its requirements."
        value={jd}
        maxLength={jdMax}
        onChange={(event) => setJd(event.target.value)}
        className="min-h-28"
      />
      <div className="space-y-1.5">
        <p className="text-sm font-medium text-fg">Resume</p>
        {hasResume ? (
          <Segmented
            label="Use your resume"
            value={resume}
            onChange={setResume}
            options={[
              { key: 'use', label: 'Use my resume' },
              { key: 'skip', label: 'Leave it out' },
            ]}
          />
        ) : (
          <p className="text-xs text-fg-muted">
            Optional. Add one beside this form to get questions about your projects and skills.
          </p>
        )}
      </div>
      <Button type="submit" className="sm:w-auto" block disabled={trimmed.length < 2} loading={start.isPending}>
        Start HR interview
      </Button>
    </form>
  );
}

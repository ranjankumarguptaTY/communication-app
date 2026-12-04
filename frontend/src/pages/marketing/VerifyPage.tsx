import { useQuery } from '@tanstack/react-query';
import { useState, type FormEvent } from 'react';
import { useNavigate, useParams } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Input } from '../../components/ui/Field';
import { LoadingBlock } from '../../components/ui/States';
import { verifyCertificate, type PublicCertificate } from '../../features/certificate/api';
import { RciBreakdown } from '../../features/certificate/components/RciBreakdown';
import { formatDate } from '../../lib/format';
import { SectionHeading } from './sections/SectionHeading';

export default function VerifyPage() {
  const { code } = useParams<{ code: string }>();
  const navigate = useNavigate();
  // The field shows the code in the URL until the visitor types over it; a new
  // URL code supersedes the draft, so nothing has to be synced in an effect.
  const [draft, setDraft] = useState<{ seed: string; value: string } | null>(null);
  const seed = code ?? '';
  const input = draft?.seed === seed ? draft.value : seed;
  const setInput = (value: string) => setDraft({ seed, value });

  const { data, isPending, isError } = useQuery<PublicCertificate>({
    queryKey: ['certificate', code],
    queryFn: () => verifyCertificate(code as string),
    enabled: Boolean(code),
    retry: false,
  });

  const onSubmit = (event: FormEvent) => {
    event.preventDefault();
    const trimmed = input.trim().toUpperCase();
    if (trimmed) navigate(ROUTES.verify(trimmed));
  };

  return (
    <div className="container-page py-14 lg:py-20">
      <SectionHeading
        eyebrow="Verification"
        title="Check a certificate"
        description="Enter the code printed on an Rhetora certificate to confirm it is genuine."
      />

      <form onSubmit={onSubmit} className="mx-auto mt-8 flex max-w-md flex-col gap-3 sm:flex-row sm:items-end">
        <Input
          label="Certificate code"
          placeholder="RCI-7Q2K-91XF"
          value={input}
          maxLength={20}
          autoComplete="off"
          spellCheck={false}
          onChange={(event) => setInput(event.target.value.toUpperCase())}
        />
        <Button type="submit" className="sm:mb-0 sm:shrink-0">
          Verify
        </Button>
      </form>

      {code && isPending && <LoadingBlock label="Checking the certificate..." />}

      {code && isError && (
        <Card className="mx-auto mt-10 max-w-md text-center">
          <h2 className="text-lg font-semibold text-fg">No certificate found</h2>
          <p className="mt-1.5 text-sm text-fg-muted">
            We have no record of code <span className="font-mono">{code}</span>. Check the code and try again.
          </p>
        </Card>
      )}

      {data && (
        <Card className="mx-auto mt-10 max-w-3xl">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <Badge tone="success">Verified certificate</Badge>
              <h2 className="mt-3 font-display text-2xl font-semibold text-fg">{data.full_name}</h2>
              <p className="mt-1 text-sm text-fg-muted">
                Issued {formatDate(data.issued_at)} | code <span className="font-mono">{data.verify_code}</span>
              </p>
            </div>
            <Badge tone="primary">
              {data.level} | {data.cefr}
            </Badge>
          </div>

          <div className="mt-6">
            <RciBreakdown
              score={data.rci_score}
              level={data.level}
              cefr={data.cefr}
              dimensions={data.dimensions}
              communication={data.communication_score}
              placement={data.placement_score}
            />
          </div>
        </Card>
      )}
    </div>
  );
}

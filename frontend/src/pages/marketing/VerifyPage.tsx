import { useQuery } from '@tanstack/react-query';
import { ShieldCheck, ShieldX } from 'lucide-react';
import { useEffect, useState, type FormEvent } from 'react';
import { useNavigate, useParams } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Input } from '../../components/ui/Field';
import { ProgressBar } from '../../components/ui/ProgressBar';
import { ScoreRing } from '../../components/ui/ScoreRing';
import { LoadingBlock } from '../../components/ui/States';
import { DIMENSION_LABELS, DIMENSION_ORDER } from '../../features/catalog/staticModules';
import { verifyCertificate, type PublicCertificate } from '../../features/certificate/api';
import { DIMENSION_MAX, MAX_SCORE, SCORE_ABBR } from '../../lib/config';
import { formatDate } from '../../lib/format';
import { SectionHeading } from './sections/SectionHeading';

export default function VerifyPage() {
  const { code } = useParams<{ code: string }>();
  const navigate = useNavigate();
  const [input, setInput] = useState(code ?? '');

  useEffect(() => setInput(code ?? ''), [code]);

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
        description="Enter the code printed on an Articula certificate to confirm it is genuine."
      />

      <form onSubmit={onSubmit} className="mx-auto mt-8 flex max-w-md flex-col gap-3 sm:flex-row sm:items-end">
        <Input
          label="Certificate code"
          placeholder="ART-7Q2K-91XF"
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

      {code && isPending && <LoadingBlock label="Checking the certificate…" />}

      {code && isError && (
        <Card className="mx-auto mt-10 max-w-md text-center">
          <ShieldX className="mx-auto size-10 text-danger" aria-hidden />
          <h2 className="mt-3 text-lg font-semibold text-fg">No certificate found</h2>
          <p className="mt-1.5 text-sm text-fg-muted">
            We have no record of code <span className="font-mono">{code}</span>. Check the code and
            try again.
          </p>
        </Card>
      )}

      {data && (
        <Card className="mx-auto mt-10 max-w-3xl">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <Badge tone="success">
                <ShieldCheck className="size-3.5" aria-hidden /> Verified certificate
              </Badge>
              <h2 className="mt-3 font-display text-2xl font-semibold text-fg">{data.full_name}</h2>
              <p className="mt-1 text-sm text-fg-muted">
                Issued {formatDate(data.issued_at)} · code <span className="font-mono">{data.verify_code}</span>
              </p>
            </div>
            <Badge tone="primary">
              {data.level} · {data.cefr}
            </Badge>
          </div>

          <div className="mt-8 grid gap-8 sm:grid-cols-[220px_1fr] sm:items-center">
            <ScoreRing
              value={data.aps_score}
              max={MAX_SCORE}
              caption={`${data.level} · ${data.cefr}`}
              label={`${SCORE_ABBR} score`}
              size={200}
            />
            <div className="grid gap-4 sm:grid-cols-2">
              {DIMENSION_ORDER.map((key) => (
                <ProgressBar
                  key={key}
                  label={DIMENSION_LABELS[key]}
                  value={data.dimensions[key] ?? 0}
                  max={DIMENSION_MAX}
                  valueLabel={`${data.dimensions[key] ?? 0}/${DIMENSION_MAX}`}
                />
              ))}
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}

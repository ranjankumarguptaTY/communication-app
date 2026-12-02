import { Check } from 'lucide-react';
import { Link } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorState, LoadingBlock } from '../../components/ui/States';
import { usePlans } from '../../features/catalog/api';
import { cn } from '../../lib/cn';
import { formatInr } from '../../lib/format';
import { SectionHeading } from './sections/SectionHeading';

export default function PricingPage() {
  const { data, isPending, isError, refetch } = usePlans();

  return (
    <div className="container-page py-14 lg:py-20">
      <SectionHeading
        eyebrow="Pricing"
        title="Simple pricing, full access"
        description="Every plan unlocks all 11 modules, the AI interview simulator and certification. Longer plans cost less per month."
      />

      {isPending && <LoadingBlock label="Loading plans…" />}
      {isError && (
        <div className="mx-auto mt-10 max-w-md">
          <ErrorState message="We could not load the plans." onRetry={() => void refetch()} />
        </div>
      )}

      {data && (
        <>
          <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {data.plans.map((plan) => {
              const total = Math.round(plan.price_inr * (1 + data.gst_rate));
              return (
                <Card
                  key={plan.id}
                  className={cn('relative flex h-full flex-col', plan.popular && 'border-primary shadow-md')}
                >
                  {plan.popular && (
                    <Badge tone="primary" className="absolute -top-3 left-5">
                      Most popular
                    </Badge>
                  )}
                  <h2 className="text-base font-semibold text-fg">{plan.name}</h2>
                  <p className="mt-4 font-display text-3xl font-semibold text-fg">
                    {formatInr(plan.price_inr)}
                  </p>
                  <p className="mt-1 text-xs text-fg-subtle">+ {Math.round(data.gst_rate * 100)}% GST</p>
                  <p className="mt-4 border-t border-border pt-4 text-sm text-fg-muted">
                    {formatInr(plan.monthly_inr)}/month · {formatInr(total)} total
                  </p>
                  <Link to={ROUTES.signUp} className="mt-auto pt-6">
                    <Button block variant={plan.popular ? 'primary' : 'secondary'}>
                      Get started
                    </Button>
                  </Link>
                </Card>
              );
            })}

            <Card className="flex h-full flex-col">
              <h2 className="text-base font-semibold text-fg">Enterprise</h2>
              <p className="mt-4 font-display text-3xl font-semibold text-fg">Custom</p>
              <p className="mt-1 text-xs text-fg-subtle">For colleges &amp; teams</p>
              <ul className="mt-4 space-y-2 border-t border-border pt-4 text-sm text-fg-muted">
                {['Bulk licences for a whole batch', 'Groups, cohorts & analytics', 'Custom mock papers', 'Dedicated support'].map(
                  (item) => (
                    <li key={item} className="flex gap-2">
                      <Check className="mt-0.5 size-4 shrink-0 text-accent" aria-hidden />
                      {item}
                    </li>
                  ),
                )}
              </ul>
              <a href="mailto:sales@articula.app" className="mt-auto pt-6">
                <Button block variant="secondary">
                  Contact sales
                </Button>
              </a>
            </Card>
          </div>

          <Card className="mt-10">
            <h2 className="text-[0.6875rem] font-semibold tracking-[0.12em] text-fg-subtle uppercase">
              Included in every plan
            </h2>
            <ul className="mt-5 grid gap-x-8 gap-y-2.5 text-sm text-fg-muted sm:grid-cols-2 lg:grid-cols-3">
              {data.features.map((feature) => (
                <li key={feature} className="flex gap-2">
                  <Check className="mt-0.5 size-4 shrink-0 text-accent" aria-hidden />
                  {feature}
                </li>
              ))}
            </ul>
          </Card>

          <p className="mt-6 text-center text-xs text-fg-subtle">
            All prices in INR, exclusive of {Math.round(data.gst_rate * 100)}% GST. Access begins as
            soon as your payment is confirmed.
          </p>
        </>
      )}
    </div>
  );
}

import { useState } from 'react';

import { ROUTES } from '../../../app/routes';
import { ButtonLink } from '../../../components/ui/Button';
import { useAuthStore } from '../../../features/auth/store';
import { BILLING_ENABLED } from '../../../lib/config';
import { formatDate } from '../../../lib/format';

const WARN_WITHIN_DAYS = 7;

/** Shows only when the learner has no plan, or it ends within a week. */
export function SubscriptionNotice() {
  const user = useAuthStore((state) => state.user);
  // Read the clock once per mount so the render stays pure.
  const [now] = useState(() => Date.now());
  if (!BILLING_ENABLED || !user || user.role !== 'learner') return null;

  const { active, ends_at } = user.subscription;

  if (!active) {
    return (
      <div className="mb-4 flex flex-col gap-3 rounded-2xl border border-warning/30 bg-warning-soft p-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-sm font-semibold text-warning">You do not have an active plan</p>
          <p className="mt-0.5 text-sm text-fg-muted">
            Choose a plan to practise, take assessments and earn your certificate.
          </p>
        </div>
        <ButtonLink to={ROUTES.pricing} size="sm" block className="sm:w-auto">
            See plans
          </ButtonLink>
      </div>
    );
  }

  if (!ends_at) return null;
  const daysLeft = Math.ceil((new Date(ends_at).getTime() - now) / 86_400_000);
  if (daysLeft > WARN_WITHIN_DAYS) return null;

  return (
    <div className="mb-4 rounded-2xl border border-info/30 bg-info-soft p-4 text-sm">
      <span className="font-medium text-info">Your plan ends in {daysLeft} day(s)</span>
      <span className="text-fg-muted"> - access runs until {formatDate(ends_at)}.</span>
    </div>
  );
}

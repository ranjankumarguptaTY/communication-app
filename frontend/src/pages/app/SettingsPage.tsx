import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';

import { Button } from '../../components/ui/Button';
import { Card, CardHeader } from '../../components/ui/Card';
import { Input } from '../../components/ui/Field';
import { Alert } from '../../components/ui/States';
import { ThemeSwitcher } from '../../components/ui/ThemeSwitcher';
import { toast } from '../../components/ui/Toast';
import { authApi } from '../../features/auth/api';
import { useAuthStore } from '../../features/auth/store';
import { changePasswordSchema, type ChangePasswordValues } from '../../features/auth/validation';
import { errorMessage } from '../../lib/api/errors';
import { BILLING_ENABLED } from '../../lib/config';
import { formatDate } from '../../lib/format';
import { PageHeader } from './components/PageHeader';

export default function SettingsPage() {
  const { user, clear } = useAuthStore();


  const passwordForm = useForm<ChangePasswordValues>({ resolver: zodResolver(changePasswordSchema) });


  const changePassword = useMutation({
    mutationFn: (values: ChangePasswordValues) =>
      authApi.changePassword(values.current_password, values.new_password),
    onSuccess: () => {
      toast.success('Password changed. Please sign in again.');
      clear();
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  if (!user) return null;

  return (
    <div className="mx-auto max-w-2xl">
      <PageHeader title="Settings" description="Security and appearance. Your name and details are on your profile." />

      {user.must_change_password && (
        <div className="mb-4">
          <Alert tone="warning">
            You are using a temporary password issued by your institution. Please set your own below.
          </Alert>
        </div>
      )}


      <Card>
        <CardHeader
          title="Password"
          description="Changing your password signs you out of every device."
        />
        <form
          onSubmit={passwordForm.handleSubmit((values) => changePassword.mutate(values))}
          noValidate
          className="space-y-4"
        >
          <Input
            label="Current password"
            type="password"
            autoComplete="current-password"
            error={passwordForm.formState.errors.current_password?.message}
            {...passwordForm.register('current_password')}
          />
          <Input
            label="New password"
            type="password"
            autoComplete="new-password"
            hint="At least 10 characters, with upper-case, lower-case and a digit."
            error={passwordForm.formState.errors.new_password?.message}
            {...passwordForm.register('new_password')}
          />
          <Input
            label="Confirm new password"
            type="password"
            autoComplete="new-password"
            error={passwordForm.formState.errors.confirm_password?.message}
            {...passwordForm.register('confirm_password')}
          />
          <Button type="submit" loading={changePassword.isPending} className="sm:w-auto" block>
            Change password
          </Button>
        </form>
      </Card>

      <Card className="mt-4">
        <CardHeader title="Appearance" description="Choose a theme or follow your system setting." />
        <ThemeSwitcher />
      </Card>

      {BILLING_ENABLED && (
        <Card className="mt-4">
          <CardHeader title="Plan" />
          {user.subscription.active ? (
            <p className="text-sm text-fg-muted">
              Active{user.subscription.ends_at ? ` until ${formatDate(user.subscription.ends_at)}` : ''}
              {user.subscription.source === 'licence' ? ' (institution licence)' : ''}.
            </p>
          ) : (
            <p className="text-sm text-fg-muted">No active plan.</p>
          )}
        </Card>
      )}
    </div>
  );
}

import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';

import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Field';
import { toast } from '../../components/ui/Toast';
import { authApi } from '../../features/auth/api';
import { useAuthStore } from '../../features/auth/store';
import { changePasswordSchema, type ChangePasswordValues } from '../../features/auth/validation';
import { errorMessage } from '../../lib/api/errors';
import { AuthShell } from './AuthShell';

/**
 * Accounts an admin created (staff, onboarded students) start with a temporary
 * password. Nothing else opens until the user sets their own; the server
 * enforces the same rule.
 */
export default function SetPasswordPage() {
  const { user, clear, logout } = useAuthStore();
  const form = useForm<ChangePasswordValues>({ resolver: zodResolver(changePasswordSchema) });
  const { errors } = form.formState;

  const save = useMutation({
    mutationFn: (values: ChangePasswordValues) => authApi.changePassword(values.current_password, values.new_password),
    onSuccess: () => {
      toast.success('Password set. Sign in with your new password.');
      clear();
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  return (
    <AuthShell
      title="Set your own password"
      subtitle={`${user?.full_name ? `Welcome, ${user.full_name}. ` : ''}You signed in with a temporary password. Choose your own to continue.`}
      footer={
        <button type="button" className="min-h-11 font-medium text-primary hover:underline" onClick={() => void logout()}>
          Sign out
        </button>
      }
    >
      <form onSubmit={form.handleSubmit((values) => save.mutate(values))} noValidate className="space-y-4">
        <Input
          label="Temporary password"
          type="password"
          autoComplete="current-password"
          autoFocus
          error={errors.current_password?.message}
          {...form.register('current_password')}
        />
        <Input
          label="New password"
          type="password"
          autoComplete="new-password"
          hint="At least 10 characters, with upper-case, lower-case and a digit."
          error={errors.new_password?.message}
          {...form.register('new_password')}
        />
        <Input
          label="Confirm new password"
          type="password"
          autoComplete="new-password"
          error={errors.confirm_password?.message}
          {...form.register('confirm_password')}
        />
        <Button type="submit" block size="lg" loading={save.isPending}>
          Set password
        </Button>
      </form>
    </AuthShell>
  );
}

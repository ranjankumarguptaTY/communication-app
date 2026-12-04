import { zodResolver } from '@hookform/resolvers/zod';
import { useState } from 'react';
import { Controller, useForm, useWatch } from 'react-hook-form';
import { Link, useNavigate } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Button } from '../../components/ui/Button';
import { Input, MultiSelect, Select } from '../../components/ui/Field';
import { Alert } from '../../components/ui/States';
import { useAuthStore } from '../../features/auth/store';
import { OTHER_BRANCH, useBranchOptions } from '../../features/branches/api';
import { signUpSchema, type SignUpValues } from '../../features/auth/validation';
import { useOpenCourses } from '../../features/courses/api';
import { errorMessage } from '../../lib/api/errors';
import { AuthShell } from './AuthShell';

const THIS_YEAR = new Date().getFullYear();
const YEARS = Array.from({ length: 12 }, (_, i) => THIS_YEAR - 4 + i).map((y) => ({ value: String(y), label: String(y) }));

/** Student registration: who they are, and the courses they ask for (each needs approval). */
export default function SignUpPage() {
  const registerUser = useAuthStore((state) => state.register);
  const navigate = useNavigate();
  const courses = useOpenCourses();
  const branches = useBranchOptions();
  const [formError, setFormError] = useState<string | null>(null);

  const {
    register,
    control,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<SignUpValues>({
    resolver: zodResolver(signUpSchema),
    defaultValues: { courses: [], branch: '', other_branch: '' },
  });
  const branch = useWatch({ control, name: 'branch' });
  const otherBranch = branch === OTHER_BRANCH;

  const onSubmit = handleSubmit(async ({ other_branch, ...values }) => {
    setFormError(null);
    try {
      await registerUser({
        ...values,
        // "Other": the typed name goes to the server, which checks it again.
        branch: otherBranch ? (other_branch ?? '').trim().replace(/\s+/g, ' ') : values.branch,
        branch_other: otherBranch,
      });
      navigate(ROUTES.dashboard, { replace: true });
    } catch (error) {
      setFormError(errorMessage(error));
    }
  });

  const courseOptions = (courses.data ?? []).map((c) => ({ value: c.key, label: c.title, hint: c.description }));
  const branchOptions = [
    ...(branches.data ?? []).map((name) => ({ value: name, label: name })),
    { value: OTHER_BRANCH, label: 'Other (not listed)' },
  ];

  return (
    <AuthShell
      title="Create your student account"
      subtitle="Pick your courses. You can start right away; each course opens once it is approved."
      footer={
        <>
          Already have an account?{' '}
          <Link to={ROUTES.signIn} className="font-medium text-primary hover:underline">
            Sign in
          </Link>
        </>
      }
    >
      <form onSubmit={onSubmit} noValidate className="space-y-4">
        {formError && <Alert tone="danger">{formError}</Alert>}
        {courses.isError && <Alert tone="danger">We could not load the courses. Refresh the page to try again.</Alert>}
        <Input label="Full name" autoComplete="name" autoFocus error={errors.full_name?.message} {...register('full_name')} />
        <Input
          label="Email"
          type="email"
          autoComplete="email"
          inputMode="email"
          error={errors.email?.message}
          {...register('email')}
        />
        <Controller
          control={control}
          name="courses"
          render={({ field }) => (
            <MultiSelect
              label="Courses"
              placeholder={courses.isPending ? 'Loading courses...' : 'Choose one or more'}
              options={courseOptions}
              values={field.value}
              onChange={field.onChange}
              disabled={courses.isPending}
              hint="You can choose more than one."
              error={errors.courses?.message}
            />
          )}
        />
        <div className="grid grid-cols-[minmax(0,1fr)] gap-4 sm:grid-cols-2">
          <Controller
            control={control}
            name="passout_year"
            render={({ field }) => (
              <Select
                label="Pass-out year"
                options={YEARS}
                value={field.value ? String(field.value) : ''}
                onChange={(value) => field.onChange(Number(value))}
                error={errors.passout_year?.message}
              />
            )}
          />
          <Controller
            control={control}
            name="branch"
            render={({ field }) => (
              <Select
                label="Branch"
                placeholder={branches.isPending ? 'Loading branches...' : 'Choose your branch'}
                options={branchOptions}
                value={field.value}
                disabled={branches.isPending}
                onChange={(value) => {
                  field.onChange(value);
                  // Leaving "Other" drops what was typed, so it is never sent by mistake.
                  if (value !== OTHER_BRANCH) setValue('other_branch', '', { shouldValidate: false });
                }}
                error={errors.branch?.message}
              />
            )}
          />
        </div>
        {branches.isError && (
          <Alert tone="warning">We could not load the branch list. Choose Other and type your branch.</Alert>
        )}
        {otherBranch && (
          <Input
            label="Your branch"
            placeholder="e.g. Aeronautical"
            autoComplete="off"
            autoFocus
            maxLength={60}
            hint="Type it as your college writes it."
            error={errors.other_branch?.message}
            {...register('other_branch')}
          />
        )}
        <Input
          label="Password"
          type="password"
          autoComplete="new-password"
          hint="At least 10 characters, with upper-case, lower-case and a digit."
          error={errors.password?.message}
          {...register('password')}
        />
        <Button type="submit" block size="lg" loading={isSubmitting}>
          Create account
        </Button>
      </form>
    </AuthShell>
  );
}

import { z } from 'zod';

import { OTHER_BRANCH } from '../branches/api';

/** Same rule as the server: letters, digits, spaces and a little punctuation. */
const BRANCH_NAME = /^[A-Za-z0-9][A-Za-z0-9 &().,'/+-]*$/;

/** Mirrors the server policy so the user sees the rule before submitting. */
export const passwordSchema = z
  .string()
  .min(10, 'Use at least 10 characters.')
  .max(128, 'Use at most 128 characters.')
  .regex(/[a-z]/, 'Include a lower-case letter.')
  .regex(/[A-Z]/, 'Include an upper-case letter.')
  .regex(/\d/, 'Include a digit.');

export const signInSchema = z.object({
  email: z.email('Enter a valid email address.'),
  password: z.string().min(1, 'Enter your password.'),
});

/** What is wrong with a branch typed under "Other", or null. */
export function otherBranchIssue(value: string | undefined): string | null {
  const typed = (value ?? '').trim().replace(/\s+/g, ' ');
  if (!typed || typed.toLowerCase() === 'other') return 'Type the name of your branch.';
  if (typed.length > 60) return 'That branch name is too long.';
  if (!BRANCH_NAME.test(typed)) return "Use letters, numbers, spaces and & ( ) . , ' / + - only.";
  return null;
}

export const signUpSchema = z
  .object({
    full_name: z.string().trim().min(2, 'Enter your name.').max(80, 'That name is too long.'),
    email: z.email('Enter a valid email address.'),
    password: passwordSchema,
    courses: z.array(z.string().regex(/^[a-z][a-z0-9_]{1,29}$/)).min(1, 'Choose at least one course.').max(10),
    passout_year: z.number({ error: 'Choose your pass-out year.' }).int().min(2000).max(2100),
    /** A listed branch, or OTHER_BRANCH. */
    branch: z.string({ error: 'Choose your branch.' }).min(1, 'Choose your branch.').max(60),
    /** Typed only when the branch is not listed. */
    other_branch: z.string().optional(),
  })
  .refine((values) => values.branch !== OTHER_BRANCH || otherBranchIssue(values.other_branch) === null, {
    path: ['other_branch'],
    error: (issue) => otherBranchIssue((issue.input as { other_branch?: string }).other_branch) ?? undefined,
    // Checked straight away, not only once every other field is valid.
    when: () => true,
  });

export const changePasswordSchema = z
  .object({
    current_password: z.string().min(1, 'Enter your current password.'),
    new_password: passwordSchema,
    confirm_password: z.string(),
  })
  .refine((values) => values.new_password === values.confirm_password, {
    path: ['confirm_password'],
    message: 'The passwords do not match.',
  })
  .refine((values) => values.new_password !== values.current_password, {
    path: ['new_password'],
    message: 'Choose a password different from the current one.',
  });

export type SignInValues = z.infer<typeof signInSchema>;
export type SignUpValues = z.infer<typeof signUpSchema>;
export type ChangePasswordValues = z.infer<typeof changePasswordSchema>;

import { create } from 'zustand';

import { setCourseKey } from '../../lib/api/client';
import { useAuthStore } from '../auth/store';
import type { User } from '../auth/types';
import type { Feature } from '../courses/api';
import type { Enrollment } from './api';

/**
 * The course a student has chosen to work in. Kept per browser tab
 * (sessionStorage) so two tabs can work in two courses; never a secret, and the
 * server re-checks it on every call.
 */
const STORAGE_KEY = 'rhetora.course';

function stored(): string | null {
  try {
    return sessionStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

interface CourseState {
  chosen: string | null;
  choose: (course: string | null) => void;
}

export const useCourseStore = create<CourseState>((set) => ({
  chosen: stored(),
  choose(course) {
    try {
      if (course) sessionStorage.setItem(STORAGE_KEY, course);
      else sessionStorage.removeItem(STORAGE_KEY);
    } catch {
      /* private mode: the choice lasts until reload */
    }
    set({ chosen: course });
  },
}));

/** Courses a student can open or wait on (rejected requests are left out). */
export function liveEnrollments(user: User | null): Enrollment[] {
  return user?.role === 'learner' ? user.enrollments.filter((e) => e.status !== 'rejected') : [];
}

/** The enrollment the student is working in, or null when they still have to choose. */
export function activeEnrollment(user: User | null, chosen: string | null): Enrollment | null {
  const live = liveEnrollments(user);
  return live.find((e) => e.course === chosen) ?? (live.length === 1 ? live[0] : null) ?? null;
}

// Keep the X-Course header in step with the chosen course and the signed-in student.
function sync(): void {
  const { user, status } = useAuthStore.getState();
  if (status === 'anonymous' && useCourseStore.getState().chosen) {
    useCourseStore.getState().choose(null); // signed out: the next student picks afresh
    return;
  }
  const current = activeEnrollment(user, useCourseStore.getState().chosen);
  setCourseKey(current?.course ?? null);
}
useAuthStore.subscribe(sync);
useCourseStore.subscribe(sync);
sync();

export interface CourseInfo {
  /** null for staff, or a student who still has to pick a course */
  enrollment: Enrollment | null;
  /** the student has more than one course and has not picked one yet */
  needsChoice: boolean;
  enrollments: Enrollment[];
  approved: boolean;
  /** staff are never gated by courses */
  staff: boolean;
  /** the course includes the feature (approved or not): it gets a menu item */
  has: (feature: Feature) => boolean;
  /** the student may open it now: their course is approved and includes it */
  opens: (feature: Feature) => boolean;
  /** part of the course, but the course waits for approval */
  pending: (feature: Feature) => boolean;
  choose: (course: string | null) => void;
}

export function useCourse(): CourseInfo {
  const user = useAuthStore((state) => state.user);
  const { chosen, choose } = useCourseStore();
  const enrollments = liveEnrollments(user);
  const enrollment = activeEnrollment(user, chosen);
  const approved = enrollment?.status === 'approved';
  const staff = Boolean(user && user.role !== 'learner');
  const includes = (feature: Feature) => Boolean(enrollment?.features.some((g) => g.feature === feature));
  return {
    enrollment,
    needsChoice: user?.role === 'learner' && enrollment === null && enrollments.length > 1,
    enrollments,
    approved,
    staff,
    has: (feature) => staff || includes(feature),
    opens: (feature) => staff || (approved && includes(feature)),
    pending: (feature) => !staff && enrollment?.status === 'pending' && includes(feature),
    choose,
  };
}

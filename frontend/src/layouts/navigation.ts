import {
  BarChart3,
  BookOpenText,
  CircleUser,
  Building2,
  Award,
  ClipboardList,
  ClipboardCheck,
  FileSpreadsheet,
  GraduationCap,
  LayoutDashboard,
  Mic,
  Settings,
  ShieldCheck,
  UserCog,
  Users,
  type LucideIcon,
} from 'lucide-react';

import { ROUTES } from '../app/routes';
import { can, canUseOrganization, isPlatformStaff } from '../features/auth/permissions';
import type { User } from '../features/auth/types';
import { IELTS_FEATURES, type Feature } from '../features/courses/api';

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  /** matched with startsWith so child routes stay highlighted */
  match?: string;
  /** Feature the user must be able to read for the item to show. */
  feature?: string;
  /** Student menu: shown only when the active course gives one of these features. */
  courseFeatures?: Feature[];
  /** Extra rule for the item to show. */
  show?: (user: User | null) => boolean;
  /** Student menu: shown but not usable - the active course does not give it. */
  locked?: boolean;
}

export type LayoutVariant = 'learner' | 'institution' | 'admin';

export const LEARNER_NAV: NavItem[] = [
  { to: ROUTES.dashboard, label: 'Home', icon: LayoutDashboard },
  { to: ROUTES.practice, label: 'Modules', icon: ClipboardList, match: '/app/practice', courseFeatures: ['practice'] },
  { to: ROUTES.tests, label: 'Tests', icon: FileSpreadsheet, match: '/app/tests', courseFeatures: ['tests'] },
  { to: ROUTES.myAnalytics, label: 'My analytics', icon: BarChart3 },
  { to: ROUTES.certificate, label: 'RCI certificate', icon: Award, courseFeatures: ['certificate'] },
  { to: ROUTES.interviews, label: 'Interview prep', icon: Mic, match: '/app/interviews', courseFeatures: ['hr_interview', 'group_discussion'] },
  { to: ROUTES.ielts, label: 'IELTS', icon: GraduationCap, match: '/app/ielts', courseFeatures: IELTS_FEATURES },
  { to: ROUTES.dictionary, label: 'Vocabulary', icon: BookOpenText },
  { to: ROUTES.profile, label: 'Profile', icon: CircleUser },
  { to: ROUTES.settings, label: 'Settings', icon: Settings },
];

export const INSTITUTION_NAV: NavItem[] = [
  { to: ROUTES.institution, label: 'Performance', icon: LayoutDashboard, feature: 'analytics' },
  { to: ROUTES.institutionTestAnalytics, label: 'Test analytics', icon: BarChart3, feature: 'analytics' },
  { to: ROUTES.institutionGroups, label: 'Batches', icon: Users, feature: 'groups' },
  { to: ROUTES.institutionLearners, label: 'Students', icon: Building2, feature: 'learners' },
  { to: ROUTES.institutionTests, label: 'Tests', icon: FileSpreadsheet, feature: 'tests' },
  { to: ROUTES.institutionApprovals, label: 'Course approvals', icon: ClipboardCheck, feature: 'enrollments' },
  // The application's own team is managed in the admin console.
  { to: ROUTES.institutionTeam, label: 'Team', icon: UserCog, feature: 'staff', show: (u) => !isPlatformStaff(u) },
  { to: ROUTES.admin, label: 'Admin console', icon: ShieldCheck, show: isPlatformStaff },
];

export const ADMIN_NAV: NavItem[] = [
  { to: ROUTES.admin, label: 'Admin console', icon: ShieldCheck },
  { to: ROUTES.institutionApprovals, label: 'Course approvals', icon: ClipboardCheck, feature: 'enrollments', show: canUseOrganization },
  { to: ROUTES.institutionLearners, label: 'Students', icon: Building2, feature: 'learners', show: canUseOrganization },
  { to: ROUTES.institutionGroups, label: 'Batches', icon: Users, feature: 'groups', show: canUseOrganization },
  { to: ROUTES.institution, label: 'Performance', icon: LayoutDashboard, feature: 'analytics', show: canUseOrganization },
];

const NAV: Record<LayoutVariant, NavItem[]> = {
  learner: LEARNER_NAV,
  institution: INSTITUTION_NAV,
  admin: ADMIN_NAV,
};

/** Course rule for the student menu: does the active course give this feature? */
export type CourseHas = (feature: Feature) => boolean;

/**
 * Navigation for a console, minus the items the user has no permission to read.
 * In the student menu, items the active course does not give stay in the list
 * as `locked`: students see what other courses offer, but cannot open it.
 */
export function navFor(variant: LayoutVariant, user: User | null, has: CourseHas = () => true): NavItem[] {
  return NAV[variant]
    .filter((item) => (!item.feature || can(user, item.feature)) && (!item.show || item.show(user)))
    .map((item) => (item.courseFeatures && !item.courseFeatures.some(has) ? { ...item, locked: true } : item));
}

/** Items shown in the phone bottom bar - the five most used that can be opened. */
export function mobileNavFor(variant: LayoutVariant, user: User | null, has?: CourseHas): NavItem[] {
  return navFor(variant, user, has)
    .filter((item) => !item.locked)
    .slice(0, 5);
}

import {
  BookOpenText,
  Building2,
  ClipboardList,
  FileSpreadsheet,
  LayoutDashboard,
  Mic,
  Settings,
  ShieldCheck,
  Users,
  type LucideIcon,
} from 'lucide-react';

import { ROUTES } from '../app/routes';

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  /** matched with startsWith so child routes stay highlighted */
  match?: string;
}

export type LayoutVariant = 'learner' | 'institution' | 'admin';

export const LEARNER_NAV: NavItem[] = [
  { to: ROUTES.dashboard, label: 'Dashboard', icon: LayoutDashboard },
  { to: ROUTES.practice, label: 'Practice', icon: ClipboardList, match: '/app/practice' },
  { to: ROUTES.interviews, label: 'Interviews', icon: Mic, match: '/app/interviews' },
  { to: ROUTES.mocks, label: 'Mock tests', icon: FileSpreadsheet },
  { to: ROUTES.certificate, label: 'Certificate', icon: ShieldCheck },
  { to: ROUTES.dictionary, label: 'Dictionary', icon: BookOpenText },
  { to: ROUTES.settings, label: 'Settings', icon: Settings },
];

export const INSTITUTION_NAV: NavItem[] = [
  { to: ROUTES.institution, label: 'Overview', icon: LayoutDashboard },
  { to: ROUTES.institutionGroups, label: 'Groups', icon: Users },
  { to: ROUTES.institutionLearners, label: 'Learners', icon: Building2 },
  { to: ROUTES.institutionMocks, label: 'Mock papers', icon: FileSpreadsheet },
];

export const ADMIN_NAV: NavItem[] = [{ to: ROUTES.admin, label: 'Admin console', icon: ShieldCheck }];

export function navFor(variant: LayoutVariant): NavItem[] {
  if (variant === 'institution') return INSTITUTION_NAV;
  if (variant === 'admin') return ADMIN_NAV;
  return LEARNER_NAV;
}

/** Items shown in the phone bottom bar — the five most used. */
export function mobileNavFor(variant: LayoutVariant): NavItem[] {
  return navFor(variant).slice(0, 5);
}

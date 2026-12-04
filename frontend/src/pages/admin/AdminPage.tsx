import { useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { TabbedPage } from '../../components/ui/Tabs';
import { can, isSuperAdmin } from '../../features/auth/permissions';
import { useAuthStore } from '../../features/auth/store';
import type { User } from '../../features/auth/types';
import { StaffPanel } from '../../features/staff/components/StaffPanel';
import { PageHeader } from '../app/components/PageHeader';
import { BranchesPanel } from './components/BranchesPanel';
import { CatalogPanel } from './components/CatalogPanel';
import { CoursesPanel } from './components/CoursesPanel';
import { CreateInstitutionModal } from './components/CreateInstitutionModal';
import { OrganizationsPanel } from './components/OrganizationsPanel';
import { PermissionsPanel } from './components/PermissionsPanel';
import { PassagesPanel } from './components/questions/PassagesPanel';
import { QuestionBankPanel } from './components/questions/QuestionBankPanel';
import { UsersPanel } from './components/UsersPanel';

type TabId = 'organizations' | 'courses' | 'branches' | 'catalog' | 'questions' | 'passages' | 'staff' | 'accounts' | 'permissions';

/** Each tab is shown only to users who can read its feature. */
const TABS: { id: TabId; label: string; visible: (user: User | null) => boolean }[] = [
  { id: 'organizations', label: 'Organisations', visible: (u) => can(u, 'organizations') },
  { id: 'courses', label: 'Courses', visible: (u) => can(u, 'courses') },
  { id: 'branches', label: 'Branches', visible: (u) => can(u, 'branches') },
  { id: 'catalog', label: 'Catalogue', visible: (u) => can(u, 'catalog') },
  { id: 'questions', label: 'Question bank', visible: (u) => can(u, 'questions') },
  { id: 'passages', label: 'Passages', visible: (u) => can(u, 'questions') },
  { id: 'staff', label: 'Staff', visible: (u) => can(u, 'platform_staff') },
  { id: 'accounts', label: 'Accounts', visible: (u) => can(u, 'accounts') },
  { id: 'permissions', label: 'Permissions', visible: isSuperAdmin },
];

export default function AdminPage() {
  const queryClient = useQueryClient();
  const user = useAuthStore((state) => state.user);
  const tabs = TABS.filter((tab) => tab.visible(user));
  const [chosen, setChosen] = useState<TabId | null>(null);
  const tab = tabs.find((t) => t.id === chosen)?.id ?? tabs[0]?.id;
  const [creating, setCreating] = useState(false);

  if (!tab) return <PageHeader title="Admin console" description="You do not have access to any admin section." />;

  return (
    <TabbedPage
      label="Admin sections"
      tabs={tabs.map((t) => ({ key: t.id, label: t.label }))}
      value={tab}
      onChange={setChosen}
      header={
        <PageHeader
          title="Admin console"
          description="Organisations, courses, branches, the catalogue, the question bank, staff, accounts and who can do what."
        />
      }
    >
      {tab === 'organizations' && <OrganizationsPanel onCreate={() => setCreating(true)} />}
      {tab === 'courses' && <CoursesPanel />}
      {tab === 'branches' && <BranchesPanel />}
      {tab === 'catalog' && <CatalogPanel />}
      {tab === 'questions' && <QuestionBankPanel />}
      {tab === 'passages' && <PassagesPanel />}
      {tab === 'staff' && <StaffPanel crossOrg />}
      {tab === 'accounts' && <UsersPanel />}
      {tab === 'permissions' && <PermissionsPanel />}

      <CreateInstitutionModal
        open={creating}
        onClose={() => setCreating(false)}
        onCreated={() => {
          setChosen('organizations');
          void queryClient.invalidateQueries({ queryKey: ['admin', 'institutions'] });
        }}
      />
    </TabbedPage>
  );
}

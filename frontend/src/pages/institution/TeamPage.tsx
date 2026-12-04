import { StaffPanel } from '../../features/staff/components/StaffPanel';
import { FixedPage } from '../../components/ui/PageFrame';
import { PageHeader } from '../app/components/PageHeader';

export default function TeamPage() {
  return (
    <FixedPage
      header={
        <PageHeader
          title="Team"
          description="Admins, managers and trainers in your organisation. What each role can do is set by the platform."
        />
      }
    >
      <StaffPanel crossOrg={false} />
    </FixedPage>
  );
}

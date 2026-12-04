import { FileUser, Users, type LucideIcon } from 'lucide-react';
import { useSearchParams } from 'react-router';

import type { Feature } from '../../features/courses/api';

import { Card, CardHeader } from '../../components/ui/Card';
import { TabbedPage } from '../../components/ui/Tabs';
import { useCourse } from '../../features/enrollments/activeCourse';
import { DiscussionHistory } from '../../features/discussions/components/DiscussionHistory';
import { StartDiscussion } from '../../features/discussions/components/StartDiscussion';
import { useInterviewOptions } from '../../features/interview/api';
import { InterviewHistory } from '../../features/interview/components/InterviewHistory';
import { StartInterviewForm } from '../../features/interview/components/StartInterviewForm';
import { useMyResume } from '../../features/resumes/api';
import { ResumePanel } from '../../features/resumes/components/ResumePanel';
import { PageHeader } from './components/PageHeader';

type Tab = 'hr' | 'gd';

const TABS: { key: Tab; label: string; icon: LucideIcon; feature: Feature }[] = [
  { key: 'hr', label: 'AI HR interview', icon: FileUser, feature: 'hr_interview' },
  { key: 'gd', label: 'AI group discussion', icon: Users, feature: 'group_discussion' },
];

function HrTab() {
  const resume = useMyResume();
  const count = useInterviewOptions().data?.questions_per_interview ?? 7;
  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-4 lg:grid-cols-2">
      <Card>
        <CardHeader
          title="Start an HR round"
          description={`Tell us the role. ${count} questions, answered out loud, each scored with feedback.`}
        />
        <StartInterviewForm hasResume={Boolean(resume.data)} />
      </Card>
      <Card>
        <CardHeader
          title="Your resume (optional)"
          description="With a resume, the interviewer also asks about your projects, skills and choices."
        />
        <ResumePanel />
      </Card>
      <Card className="lg:col-span-2">
        <CardHeader title="Past HR interviews" />
        <InterviewHistory />
      </Card>
    </div>
  );
}

function GdTab() {
  return (
    <div className="space-y-4">
      <Card>
        <CardHeader
          title="Start a group discussion"
          description="A moderator opens, three AI participants take sides, and you speak when you choose."
        />
        <StartDiscussion />
      </Card>
      <Card>
        <CardHeader title="Past discussions" />
        <DiscussionHistory />
      </Card>
    </div>
  );
}

/** Interview prep: the AI HR round and the AI group discussion (requirement A2). */
export default function InterviewsPage() {
  const [params, setParams] = useSearchParams();
  const course = useCourse();
  // Only the kinds of practice the student's course gives get a tab.
  const tabs = TABS.filter((t) => course.opens(t.feature));
  const wanted = params.get('tab') === 'gd' ? 'gd' : 'hr';
  const tab: Tab = tabs.some((t) => t.key === wanted) ? wanted : (tabs[0]?.key ?? 'hr');

  return (
    <TabbedPage
      width="max-w-5xl"
      label="Kind of practice"
      tabs={tabs}
      value={tab}
      onChange={(next) => setParams({ tab: next }, { replace: true })}
      header={<PageHeader title="Interview prep" description="Rehearse with AI before the real thing." />}
    >
      {tab === 'hr' ? <HrTab /> : <GdTab />}
    </TabbedPage>
  );
}

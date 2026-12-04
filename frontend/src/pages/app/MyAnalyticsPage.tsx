import { FixedPage } from '../../components/ui/PageFrame';
import { TestTree } from '../../features/analytics/components/TestTree';
import { PageHeader } from './components/PageHeader';

/** The student's own results, test by test, down to the topic. */
export default function MyAnalyticsPage() {
  return (
    <FixedPage
      width="max-w-4xl"
      header={
        <PageHeader
          title="My analytics"
          description="Open a test to see your score and each question, then go deeper - component, module, area, topic - and take a new test on any weak spot."
        />
      }
    >
      <TestTree who="me" emptyHint="Take a test - assigned or a practice test you make - and your results appear here." />
    </FixedPage>
  );
}

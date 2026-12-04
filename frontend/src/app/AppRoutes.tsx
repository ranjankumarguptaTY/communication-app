import { lazy, Suspense, type ReactNode } from 'react';
import { Navigate, Route, Routes } from 'react-router';

import { LoadingBlock } from '../components/ui/States';
import { AppLayout } from '../layouts/AppLayout';
import { MarketingLayout } from '../layouts/MarketingLayout';
import { can, canUseAdmin, canUseOrganization } from '../features/auth/permissions';
import type { User } from '../features/auth/types';
import { BILLING_ENABLED } from '../lib/config';
import { IELTS_FEATURES, type Feature } from '../features/courses/api';
import { CourseGate } from '../features/enrollments/components/CourseGate';
import { ChoiceFirst, RequireAnonymous, RequireAuth, RequireTemporaryPassword } from './guards';
import { ROUTES } from './routes';

const Home = lazy(() => import('../pages/marketing/HomePage'));
const Modules = lazy(() => import('../pages/marketing/ModulesPage'));
const Pricing = lazy(() => import('../pages/marketing/PricingPage'));
const ScoreInfo = lazy(() => import('../pages/marketing/ScorePage'));
const Verify = lazy(() => import('../pages/marketing/VerifyPage'));
const NotFound = lazy(() => import('../pages/NotFoundPage'));

const SignIn = lazy(() => import('../pages/auth/SignInPage'));
const SignUp = lazy(() => import('../pages/auth/SignUpPage'));
const SetPassword = lazy(() => import('../pages/auth/SetPasswordPage'));

const Dashboard = lazy(() => import('../pages/app/LearnerHomePage'));
const ChooseCourse = lazy(() => import('../pages/app/ChooseCoursePage'));
const PracticeHub = lazy(() => import('../pages/app/PracticeHomePage'));
const PracticeModule = lazy(() => import('../pages/app/BankPracticePage'));
const Tests = lazy(() => import('../pages/app/TestsPage'));
const Attempt = lazy(() => import('../pages/app/AttemptPage'));
const AttemptResult = lazy(() => import('../pages/app/AttemptResultPage'));
const Ielts = lazy(() => import('../pages/app/IeltsPage'));
const IeltsPractice = lazy(() => import('../pages/app/IeltsPracticePage'));
const MyAnalytics = lazy(() => import('../pages/app/MyAnalyticsPage'));
const Interviews = lazy(() => import('../pages/app/InterviewsPage'));
const InterviewRoom = lazy(() => import('../pages/app/InterviewRoomPage'));
const DiscussionRoom = lazy(() => import('../pages/app/DiscussionRoomPage'));
const Certificate = lazy(() => import('../pages/app/CertificatePage'));
const Dictionary = lazy(() => import('../pages/app/DictionaryPage'));
const Settings = lazy(() => import('../pages/app/SettingsPage'));
const Profile = lazy(() => import('../pages/app/ProfilePage'));

const InstitutionPerformance = lazy(() => import('../pages/institution/PerformancePage'));
const InstitutionTestAnalytics = lazy(() => import('../pages/institution/TestAnalyticsPage'));
const InstitutionGroups = lazy(() => import('../pages/institution/GroupsPage'));
const InstitutionLearners = lazy(() => import('../pages/institution/LearnersPage'));
const InstitutionTests = lazy(() => import('../pages/institution/TestsPage'));
const InstitutionTeam = lazy(() => import('../pages/institution/TeamPage'));
const InstitutionApprovals = lazy(() => import('../pages/institution/ApprovalsPage'));

const AdminConsole = lazy(() => import('../pages/admin/AdminPage'));

const INTERVIEW: Feature[] = ['hr_interview', 'group_discussion'];

/** A page that needs read access to one feature. */
function gated(feature: string, page: ReactNode) {
  return <RequireAuth allow={(user: User) => can(user, feature)}>{page}</RequireAuth>;
}

export function AppRoutes() {
  return (
    <Suspense fallback={<LoadingBlock />}>
      <Routes>
        <Route element={<MarketingLayout />}>
          <Route path={ROUTES.home} element={<Home />} />
          <Route path={ROUTES.modules} element={<Modules />} />
          {BILLING_ENABLED && <Route path={ROUTES.pricing} element={<Pricing />} />}
          <Route path={ROUTES.score} element={<ScoreInfo />} />
          <Route path={ROUTES.verify()} element={<Verify />} />
        </Route>

        <Route
          path={ROUTES.signIn}
          element={
            <RequireAnonymous>
              <SignIn />
            </RequireAnonymous>
          }
        />
        <Route
          path={ROUTES.signUp}
          element={
            <RequireAnonymous>
              <SignUp />
            </RequireAnonymous>
          }
        />

        <Route
          path={ROUTES.setPassword}
          element={
            <RequireTemporaryPassword>
              <SetPassword />
            </RequireTemporaryPassword>
          }
        />

        <Route
          element={
            <RequireAuth>
              <AppLayout />
            </RequireAuth>
          }
        >
          <Route path={ROUTES.dashboard} element={<ChoiceFirst page={<Dashboard />} />} />
          <Route path={ROUTES.chooseCourse} element={<ChooseCourse />} />
          <Route path={ROUTES.practice} element={<CourseGate anyOf={['practice']}><PracticeHub /></CourseGate>} />
          <Route path={ROUTES.practiceModule()} element={<CourseGate anyOf={['practice']}><PracticeModule /></CourseGate>} />
          <Route path={ROUTES.interviews} element={<CourseGate anyOf={INTERVIEW}><Interviews /></CourseGate>} />
          <Route path={ROUTES.interview()} element={<CourseGate anyOf={['hr_interview']}><InterviewRoom /></CourseGate>} />
          <Route path={ROUTES.discussion()} element={<CourseGate anyOf={['group_discussion']}><DiscussionRoom /></CourseGate>} />
          <Route path={ROUTES.certificate} element={<CourseGate anyOf={['certificate']}><Certificate /></CourseGate>} />
          <Route path={ROUTES.dictionary} element={<Dictionary />} />
          <Route path={ROUTES.tests} element={<CourseGate anyOf={['tests']}><Tests /></CourseGate>} />
          <Route path={ROUTES.attempt()} element={<CourseGate anyOf={['tests']}><Attempt /></CourseGate>} />
          <Route path={ROUTES.attemptResult()} element={<CourseGate anyOf={['tests']}><AttemptResult /></CourseGate>} />
          <Route path={ROUTES.ielts} element={<CourseGate anyOf={IELTS_FEATURES}><Ielts /></CourseGate>} />
          <Route path={ROUTES.ieltsSection()} element={<CourseGate anyOf={IELTS_FEATURES}><IeltsPractice /></CourseGate>} />
          <Route path={ROUTES.myAnalytics} element={<MyAnalytics />} />
          <Route path={ROUTES.profile} element={<Profile />} />
          <Route path={ROUTES.settings} element={<Settings />} />
        </Route>

        <Route
          element={
            <RequireAuth allow={canUseOrganization}>
              <AppLayout variant="institution" />
            </RequireAuth>
          }
        >
          <Route path={ROUTES.institution} element={gated('analytics', <InstitutionPerformance />)} />
          <Route path={ROUTES.institutionTestAnalytics} element={gated('analytics', <InstitutionTestAnalytics />)} />
          <Route path={ROUTES.institutionGroups} element={gated('groups', <InstitutionGroups />)} />
          <Route path={ROUTES.institutionLearners} element={gated('learners', <InstitutionLearners />)} />
          <Route path={ROUTES.institutionTests} element={gated('tests', <InstitutionTests />)} />
          <Route path={ROUTES.institutionTeam} element={gated('staff', <InstitutionTeam />)} />
          <Route path={ROUTES.institutionApprovals} element={gated('enrollments', <InstitutionApprovals />)} />
        </Route>

        <Route
          element={
            <RequireAuth allow={canUseAdmin}>
              <AppLayout variant="admin" />
            </RequireAuth>
          }
        >
          <Route path={ROUTES.admin} element={<AdminConsole />} />
        </Route>

        <Route path="/app/*" element={<Navigate to={ROUTES.dashboard} replace />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Suspense>
  );
}

import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router';

import { LoadingBlock } from '../components/ui/States';
import { AppLayout } from '../layouts/AppLayout';
import { MarketingLayout } from '../layouts/MarketingLayout';
import { RequireAnonymous, RequireAuth } from './guards';
import { ROUTES } from './routes';

const Home = lazy(() => import('../pages/marketing/HomePage'));
const Modules = lazy(() => import('../pages/marketing/ModulesPage'));
const Pricing = lazy(() => import('../pages/marketing/PricingPage'));
const ScoreInfo = lazy(() => import('../pages/marketing/ScorePage'));
const Verify = lazy(() => import('../pages/marketing/VerifyPage'));
const NotFound = lazy(() => import('../pages/NotFoundPage'));

const SignIn = lazy(() => import('../pages/auth/SignInPage'));
const SignUp = lazy(() => import('../pages/auth/SignUpPage'));

const Dashboard = lazy(() => import('../pages/app/DashboardPage'));
const PracticeHub = lazy(() => import('../pages/app/PracticeHubPage'));
const PracticeModule = lazy(() => import('../pages/app/PracticeModulePage'));
const Assessment = lazy(() => import('../pages/app/AssessmentPage'));
const AssessmentResult = lazy(() => import('../pages/app/AssessmentResultPage'));
const Interviews = lazy(() => import('../pages/app/InterviewsPage'));
const InterviewRoom = lazy(() => import('../pages/app/InterviewRoomPage'));
const Certificate = lazy(() => import('../pages/app/CertificatePage'));
const Dictionary = lazy(() => import('../pages/app/DictionaryPage'));
const Mocks = lazy(() => import('../pages/app/MocksPage'));
const Settings = lazy(() => import('../pages/app/SettingsPage'));

const InstitutionOverview = lazy(() => import('../pages/institution/OverviewPage'));
const InstitutionGroups = lazy(() => import('../pages/institution/GroupsPage'));
const InstitutionLearners = lazy(() => import('../pages/institution/LearnersPage'));
const InstitutionMocks = lazy(() => import('../pages/institution/MocksPage'));

const AdminConsole = lazy(() => import('../pages/admin/AdminPage'));

export function AppRoutes() {
  return (
    <Suspense fallback={<LoadingBlock />}>
      <Routes>
        <Route element={<MarketingLayout />}>
          <Route path={ROUTES.home} element={<Home />} />
          <Route path={ROUTES.modules} element={<Modules />} />
          <Route path={ROUTES.pricing} element={<Pricing />} />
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
          element={
            <RequireAuth>
              <AppLayout />
            </RequireAuth>
          }
        >
          <Route path={ROUTES.dashboard} element={<Dashboard />} />
          <Route path={ROUTES.practice} element={<PracticeHub />} />
          <Route path={ROUTES.practiceModule()} element={<PracticeModule />} />
          <Route path={ROUTES.assessment()} element={<Assessment />} />
          <Route path={ROUTES.assessmentResult()} element={<AssessmentResult />} />
          <Route path={ROUTES.interviews} element={<Interviews />} />
          <Route path={ROUTES.interview()} element={<InterviewRoom />} />
          <Route path={ROUTES.certificate} element={<Certificate />} />
          <Route path={ROUTES.dictionary} element={<Dictionary />} />
          <Route path={ROUTES.mocks} element={<Mocks />} />
          <Route path={ROUTES.settings} element={<Settings />} />
        </Route>

        <Route
          element={
            <RequireAuth roles={['institution_admin', 'super_admin']}>
              <AppLayout variant="institution" />
            </RequireAuth>
          }
        >
          <Route path={ROUTES.institution} element={<InstitutionOverview />} />
          <Route path={ROUTES.institutionGroups} element={<InstitutionGroups />} />
          <Route path={ROUTES.institutionLearners} element={<InstitutionLearners />} />
          <Route path={ROUTES.institutionMocks} element={<InstitutionMocks />} />
        </Route>

        <Route
          element={
            <RequireAuth roles={['super_admin']}>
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

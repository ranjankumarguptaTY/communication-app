/** Every route path in one place — no string literals scattered in components. */
export const ROUTES = {
  home: '/',
  modules: '/modules',
  pricing: '/pricing',
  score: '/score',
  verify: (code = ':code') => `/verify/${code}`,

  signIn: '/sign-in',
  signUp: '/sign-up',

  dashboard: '/app',
  practice: '/app/practice',
  practiceModule: (key = ':moduleKey') => `/app/practice/${key}`,
  assessment: (id = ':sessionId') => `/app/assessment/${id}`,
  assessmentResult: (id = ':sessionId') => `/app/assessment/${id}/result`,
  interviews: '/app/interviews',
  interview: (id = ':interviewId') => `/app/interviews/${id}`,
  certificate: '/app/certificate',
  dictionary: '/app/dictionary',
  mocks: '/app/mocks',
  settings: '/app/settings',

  institution: '/institution',
  institutionGroups: '/institution/groups',
  institutionLearners: '/institution/learners',
  institutionMocks: '/institution/mocks',

  admin: '/admin',
} as const;

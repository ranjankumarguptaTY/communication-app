import { ArrowRight, Award, Mic, Target } from 'lucide-react';
import { Link } from 'react-router';

import { ROUTES } from '../../app/routes';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { PUBLIC_MODULES } from '../../features/catalog/staticModules';
import { MAX_SCORE, MODULE_COUNT, SCORE_ABBR, UNLOCK_THRESHOLD } from '../../lib/config';
import { Hero } from './sections/Hero';
import { ModuleGrid } from './sections/ModuleGrid';
import { SectionHeading } from './sections/SectionHeading';

const PILLARS = [
  {
    eyebrow: 'Practice',
    icon: Target,
    title: `${MODULE_COUNT} AI-scored modules`,
    body: 'Speaking, writing, reading and grammar — each scored the moment you finish, with the specific reason behind every mark.',
    points: [
      'Pronunciation and fluency scored from your own voice',
      'Essays and emails judged on structure, tone and grammar',
      'Unlimited practice; your accuracy score updates live',
    ],
  },
  {
    eyebrow: 'AI interview',
    icon: Mic,
    title: 'Rehearse the real thing',
    body: 'Pick a role, answer seven questions out loud, and get a scored report on how you actually came across.',
    points: [
      'Role-specific questions generated for each attempt',
      'Answer by voice, exactly like a live interview',
      'Per-question feedback plus an overall score',
    ],
  },
  {
    eyebrow: 'Certification',
    icon: Award,
    title: 'A score you can put on a CV',
    body: `Clear every module and earn an ${SCORE_ABBR} score from 0–${MAX_SCORE} across eight measured dimensions.`,
    points: [
      'Eight measured dimensions, not one vague grade',
      'Each dimension scored out of 150 points',
      'Shareable certificate with a verifiable link',
    ],
  },
];

const STEPS = [
  {
    title: 'Practise until you are ready',
    body: 'Work through any module as many times as you like. Every attempt is scored by AI and feeds a live accuracy score.',
  },
  {
    title: `Unlock the assessment at ${UNLOCK_THRESHOLD}%`,
    body: 'Reach the accuracy gate and the module assessment opens. No shortcuts — the gate is what makes the result mean something.',
  },
  {
    title: 'Clear every module',
    body: `Pass at ${UNLOCK_THRESHOLD}% to complete a module. Fall short and your accuracy resets, so you go back and genuinely master it.`,
  },
  {
    title: `Sit the ${SCORE_ABBR} Grand Assessment`,
    body: 'One final assessment across all eight dimensions produces your score and your certificate.',
  },
];

const STATS = [
  { value: `${MAX_SCORE}`, label: 'Maximum score' },
  { value: `${MODULE_COUNT}`, label: 'Learning modules' },
  { value: '8', label: 'Measured dimensions' },
];

export default function HomePage() {
  return (
    <>
      <Hero />

      <section className="border-b border-border bg-surface">
        <ul className="container-page grid grid-cols-3 divide-x divide-border py-8">
          {STATS.map((stat) => (
            <li key={stat.label} className="px-2 text-center">
              <p className="font-display text-2xl font-semibold text-fg sm:text-3xl">{stat.value}</p>
              <p className="mt-1 text-xs text-fg-muted sm:text-sm">{stat.label}</p>
            </li>
          ))}
        </ul>
      </section>

      <section className="container-page py-16 lg:py-24">
        <SectionHeading
          eyebrow="The platform"
          title="Learn it, rehearse it, then prove it"
          description="Most tools stop at practice. Articula takes you all the way to a result you can show someone."
        />
        <div className="mt-12 grid gap-5 lg:grid-cols-3">
          {PILLARS.map((pillar) => (
            <Card key={pillar.title} className="flex h-full flex-col">
              <span className="grid size-11 place-items-center rounded-xl bg-primary-soft text-primary-soft-fg">
                <pillar.icon className="size-5" aria-hidden />
              </span>
              <p className="mt-5 text-[0.6875rem] font-semibold tracking-[0.12em] text-fg-subtle uppercase">
                {pillar.eyebrow}
              </p>
              <h3 className="mt-2 font-display text-xl font-semibold text-fg">{pillar.title}</h3>
              <p className="mt-2 text-sm text-fg-muted">{pillar.body}</p>
              <ul className="mt-5 space-y-2.5 border-t border-border pt-5 text-sm text-fg-muted">
                {pillar.points.map((point) => (
                  <li key={point} className="flex gap-2.5">
                    <span className="mt-2 size-1.5 shrink-0 rounded-full bg-accent" aria-hidden />
                    {point}
                  </li>
                ))}
              </ul>
            </Card>
          ))}
        </div>
      </section>

      <section className="border-y border-border bg-surface py-16 lg:py-24">
        <div className="container-page">
          <SectionHeading
            eyebrow="The modules"
            title="Eleven ways to get better"
            description="Speaking, writing, reading, grammar. Every module is scored by AI the moment you finish, with the reasoning behind the mark."
          />
          <div className="mt-12">
            <ModuleGrid modules={PUBLIC_MODULES} />
          </div>
          <div className="mt-10 text-center">
            <Link to={ROUTES.modules}>
              <Button variant="secondary">
                Explore every module <ArrowRight className="size-4" aria-hidden />
              </Button>
            </Link>
          </div>
        </div>
      </section>

      <section className="container-page py-16 lg:py-24">
        <SectionHeading
          eyebrow="How it works"
          title="A score you have to earn"
          description="You cannot skip ahead. Each stage opens only when the last one is genuinely done — which is exactly why the result means something."
        />
        <ol className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((step, index) => (
            <li key={step.title}>
              <Card className="h-full">
                <span className="font-display text-sm font-semibold text-primary tabular-nums">
                  {String(index + 1).padStart(2, '0')}
                </span>
                <h3 className="mt-3 text-base font-semibold text-fg">{step.title}</h3>
                <p className="mt-2 text-sm text-fg-muted">{step.body}</p>
              </Card>
            </li>
          ))}
        </ol>
      </section>

      <section className="border-y border-border bg-surface py-16 lg:py-24">
        <div className="container-page grid items-center gap-10 lg:grid-cols-2">
          <div>
            <Badge tone="primary">For institutions</Badge>
            <h2 className="mt-4 font-display text-[clamp(1.75rem,4.5vw,2.5rem)] leading-tight font-semibold text-fg">
              Run English proficiency across a whole batch
            </h2>
            <p className="mt-3 text-base text-fg-muted">
              Onboard a cohort in minutes, set your own mock assessments, and watch accuracy climb
              across every group — from one dashboard.
            </p>
            <div className="mt-7 flex flex-col gap-3 sm:flex-row">
              <Link to={ROUTES.pricing}>
                <Button block className="sm:w-auto">
                  View plans
                </Button>
              </Link>
            </div>
          </div>
          <ul className="grid gap-4 sm:grid-cols-2">
            {[
              ['Bulk onboarding', 'Upload a list and issue licences to a whole batch in one go.'],
              ['Groups and cohorts', 'Organise learners by batch, branch or department.'],
              ['Custom mock papers', 'Build a timed paper from any combination of modules.'],
              ['Cohort analytics', 'Track accuracy and completion, and export results any time.'],
            ].map(([title, body]) => (
              <li key={title}>
                <Card className="h-full">
                  <h3 className="text-sm font-semibold text-fg">{title}</h3>
                  <p className="mt-1.5 text-sm text-fg-muted">{body}</p>
                </Card>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="container-page py-16 text-center lg:py-24">
        <h2 className="mx-auto max-w-2xl font-display text-[clamp(1.75rem,5vw,2.75rem)] leading-tight font-semibold text-fg">
          Find out where your English actually stands
        </h2>
        <p className="mx-auto mt-3 max-w-xl text-base text-fg-muted">
          Take a module, hear the feedback, and see your first accuracy score today.
        </p>
        <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
          <Link to={ROUTES.signUp}>
            <Button size="lg" block className="sm:w-auto">
              Get started <ArrowRight className="size-4" aria-hidden />
            </Button>
          </Link>
          <Link to={ROUTES.pricing}>
            <Button size="lg" variant="secondary" block className="sm:w-auto">
              See pricing
            </Button>
          </Link>
        </div>
      </section>
    </>
  );
}

import { Link } from 'react-router';

import { ROUTES } from '../app/routes';
import { Logo } from '../components/brand/Logo';
import { Button } from '../components/ui/Button';

export default function NotFoundPage() {
  return (
    <div className="grid min-h-dvh place-items-center bg-canvas px-4">
      <div className="w-full max-w-md text-center">
        <Logo className="mb-6 justify-center" />
        <p className="font-display text-6xl font-semibold text-primary">404</p>
        <h1 className="mt-3 font-display text-2xl font-semibold text-fg">Page not found</h1>
        <p className="mt-2 text-sm text-fg-muted">
          The page you are looking for has moved or never existed.
        </p>
        <Link to={ROUTES.home} className="mt-7 inline-block">
          <Button>Back to home</Button>
        </Link>
      </div>
    </div>
  );
}

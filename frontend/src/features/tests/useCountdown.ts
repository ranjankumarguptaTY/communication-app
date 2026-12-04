import { useEffect, useRef, useState } from 'react';

function secondsUntil(iso: string | undefined, now: number): number {
  if (!iso) return 0;
  return Math.max(0, Math.floor((new Date(iso).getTime() - now) / 1000));
}

/**
 * Seconds left until `expiresAt`, ticking once a second.
 *
 * The clock itself is the state - the remaining seconds are derived during
 * render - so no state is written synchronously inside the effect.
 */
export function useCountdown(expiresAt: string | undefined, onExpire?: () => void): number {
  const [now, setNow] = useState(() => Date.now());
  const expired = useRef(false);
  const onExpireRef = useRef(onExpire);

  useEffect(() => {
    onExpireRef.current = onExpire;
  }, [onExpire]);

  useEffect(() => {
    expired.current = false;
    if (!expiresAt) return;
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [expiresAt]);

  const remaining = secondsUntil(expiresAt, now);

  useEffect(() => {
    if (!expiresAt || remaining > 0 || expired.current) return;
    expired.current = true;
    onExpireRef.current?.();
  }, [expiresAt, remaining]);

  return remaining;
}

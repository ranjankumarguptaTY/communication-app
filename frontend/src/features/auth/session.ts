import { setAccessToken } from '../../lib/api/client';
import { authApi } from './api';
import type { TokenResponse } from './types';

let inFlight: Promise<TokenResponse | null> | null = null;

/**
 * Spends the refresh cookie at most once at a time.
 *
 * Refresh tokens rotate and the server treats a replayed token as theft,
 * revoking the whole family. Two overlapping refreshes - the boot restore and
 * a 401 retry, or a double-invoked effect in development - would therefore
 * sign the user out. Everything goes through this one promise.
 */
export function refreshSession(): Promise<TokenResponse | null> {
  inFlight ??= authApi
    .refresh()
    .then((response) => {
      setAccessToken(response.access_token);
      return response;
    })
    .catch(() => {
      setAccessToken(null);
      return null;
    })
    .finally(() => {
      inFlight = null;
    });
  return inFlight;
}

export const API_BASE = import.meta.env.VITE_API_BASE ?? '/api/v1';

/**
 * Paid plans are parked for now. While false, pricing pages, plan notices and
 * licence options are hidden; the code stays so it can be switched back on with
 * VITE_BILLING_ENABLED=true (keep it in step with the API's BILLING_ENABLED).
 */
export const BILLING_ENABLED = import.meta.env.VITE_BILLING_ENABLED === 'true';

export const APP_NAME = 'Rhetora';
export const SCORE_NAME = 'Rhetora Communication Index';
export const SCORE_ABBR = 'RCI';
export const MAX_SCORE = 1200;
export const DIMENSION_MAX = 150;
/** The RCI is half communication, half placement readiness. */
export const HALF_MAX = MAX_SCORE / 2;
export const UNLOCK_THRESHOLD = 80;

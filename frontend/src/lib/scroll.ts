/**
 * The app shell keeps its header and navigation fixed; only the main area
 * scrolls. Pages that used to scroll the window scroll this instead.
 */
export const APP_SCROLL_ID = 'app-main';

export function scrollAppToTop(smooth = false): void {
  const main = document.getElementById(APP_SCROLL_ID);
  const behavior: ScrollBehavior = smooth ? 'smooth' : 'auto';
  if (main) main.scrollTo({ top: 0, behavior });
  else window.scrollTo({ top: 0, behavior });
}

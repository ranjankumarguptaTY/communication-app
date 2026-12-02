/**
 * Theme registry — the single place a theme is registered.
 *
 * Adding a theme:
 *   1. copy `light.css` to `<name>.css`
 *   2. change only the values, keep every variable name, and use the
 *      `[data-theme='<name>']` selector
 *   3. import it below and add one entry to THEMES
 * Nothing else in the application changes.
 */
import './light.css';
import './dark.css';

export interface ThemeDefinition {
  /** value written to <html data-theme="..."> and to localStorage */
  readonly id: string;
  /** shown in the theme switcher */
  readonly label: string;
  /** drives the browser UI (scrollbars, form controls) and image handling */
  readonly scheme: 'light' | 'dark';
}

export const THEMES = [
  { id: 'light', label: 'Light', scheme: 'light' },
  { id: 'dark', label: 'Dark', scheme: 'dark' },
] as const satisfies readonly ThemeDefinition[];

export type ThemeId = (typeof THEMES)[number]['id'];

/** 'system' follows the operating system and switches live with it. */
export type ThemePreference = ThemeId | 'system';

export const DEFAULT_PREFERENCE: ThemePreference = 'system';
export const STORAGE_KEY = 'articula.theme';

const LIGHT_FALLBACK: ThemeId = 'light';
const DARK_FALLBACK: ThemeId = 'dark';

export function isThemeId(value: unknown): value is ThemeId {
  return typeof value === 'string' && THEMES.some((theme) => theme.id === value);
}

export function isThemePreference(value: unknown): value is ThemePreference {
  return value === 'system' || isThemeId(value);
}

/** Resolve a preference (which may be 'system') to a concrete theme id. */
export function resolveTheme(preference: ThemePreference, prefersDark: boolean): ThemeId {
  if (preference !== 'system') return preference;
  const wanted = prefersDark ? DARK_FALLBACK : LIGHT_FALLBACK;
  return isThemeId(wanted) ? wanted : THEMES[0].id;
}

export function schemeOf(id: ThemeId): 'light' | 'dark' {
  return THEMES.find((theme) => theme.id === id)?.scheme ?? 'light';
}

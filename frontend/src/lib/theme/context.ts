import { createContext, use } from 'react';

import type { ThemeDefinition, ThemeId, ThemePreference } from '../../styles/themes';

export interface ThemeContextValue {
  /** the theme actually applied right now */
  theme: ThemeId;
  /** what the user chose - may be 'system' */
  preference: ThemePreference;
  setPreference: (preference: ThemePreference) => void;
  themes: readonly ThemeDefinition[];
}

export const ThemeContext = createContext<ThemeContextValue | null>(null);

export function useTheme(): ThemeContextValue {
  const value = use(ThemeContext);
  if (value === null) throw new Error('useTheme must be used inside <ThemeProvider>');
  return value;
}

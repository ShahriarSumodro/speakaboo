import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { useColorScheme, useWindowDimensions } from 'react-native';
import { storage } from '../lib/storage';

import { Palette, dark, light } from './palette';
export type { Palette } from './palette';
export { dark, light } from './palette';

export const fonts = {
  display: 'Fraunces_600SemiBold',
  displayBold: 'Fraunces_700Bold',
  body: 'Inter_400Regular',
  medium: 'Inter_500Medium',
  semibold: 'Inter_600SemiBold',
  bold: 'Inter_700Bold',
};

export const space = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32, huge: 48 };
export const radius = { sm: 8, md: 12, lg: 16, xl: 22, pill: 999 };

export type ThemeMode = 'system' | 'light' | 'dark';

interface ThemeValue {
  c: Palette;
  dark: boolean;
  mode: ThemeMode;
  setMode: (m: ThemeMode) => void;
}

const ThemeContext = createContext<ThemeValue>({ c: light, dark: false, mode: 'system', setMode: () => {} });

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const system = useColorScheme();
  const [mode, setModeState] = useState<ThemeMode>('system');

  useEffect(() => {
    storage.get('theme_mode').then((v) => {
      if (v === 'light' || v === 'dark' || v === 'system') setModeState(v);
    });
  }, []);

  const value = useMemo<ThemeValue>(() => {
    const isDark = mode === 'dark' || (mode === 'system' && system === 'dark');
    return {
      c: isDark ? dark : light,
      dark: isDark,
      mode,
      setMode: (m) => {
        setModeState(m);
        storage.set('theme_mode', m);
      },
    };
  }, [mode, system]);

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export const useTheme = () => useContext(ThemeContext);

/** Wide screens (laptop/desktop browsers) get a sidebar and a roomier layout. */
export function useLayout() {
  const { width } = useWindowDimensions();
  return { width, isWide: width >= 960, isTablet: width >= 700 };
}

export const shadow = (dark: boolean, level: 1 | 2 = 1): string =>
  dark
    ? level === 1
      ? '0 1px 2px rgba(0,0,0,0.4)'
      : '0 10px 30px rgba(0,0,0,0.5)'
    : level === 1
      ? '0 1px 2px rgba(18,20,28,0.06), 0 1px 1px rgba(18,20,28,0.04)'
      : '0 12px 32px rgba(40,34,110,0.14), 0 2px 6px rgba(18,20,28,0.06)';

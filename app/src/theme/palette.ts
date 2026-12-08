export interface Palette {
  bg: string;
  surface: string;
  surfaceMuted: string;
  text: string;
  textSoft: string;
  textFaint: string;
  line: string;
  primary: string;
  primaryBright: string;
  primarySoft: string;
  primaryText: string; // readable accent text on the page background
  accent: string;
  accentSoft: string;
  success: string;
  successSoft: string;
  danger: string;
  dangerSoft: string;
  overlay: string;
  heroFrom: string;
  heroTo: string;
}

export const light: Palette = {
  bg: '#F6F5F1',
  surface: '#FFFFFF',
  surfaceMuted: '#EFEDE6',
  text: '#12141C',
  textSoft: '#5A6072',
  textFaint: '#8A90A0',
  line: '#E3E0D6',
  primary: '#4338CA',
  primaryBright: '#6556F5',
  primarySoft: '#ECEAFD',
  primaryText: '#3F35BF',
  accent: '#E39B2D',
  accentSoft: '#FBF0DA',
  success: '#0B7048',
  successSoft: '#E2F4EA',
  danger: '#B93232',
  dangerSoft: '#FBE8E8',
  overlay: 'rgba(18,20,28,0.45)',
  heroFrom: '#2B2380',
  heroTo: '#5B4DE8',
};

export const dark: Palette = {
  bg: '#0B0D14',
  surface: '#141824',
  surfaceMuted: '#1B2030',
  text: '#F3F4F8',
  textSoft: '#A5ABBE',
  textFaint: '#6F768C',
  line: '#262B3E',
  primary: '#7C70FF',
  primaryBright: '#9087FF',
  primarySoft: '#221F4A',
  primaryText: '#A9A2FF',
  accent: '#F2B04A',
  accentSoft: '#3A2D14',
  success: '#3DD598',
  successSoft: '#10302A',
  danger: '#FF7A7A',
  dangerSoft: '#3A1A1E',
  overlay: 'rgba(0,0,0,0.6)',
  heroFrom: '#1B1659',
  heroTo: '#3F34B8',
};

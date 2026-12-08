import { describe, expect, it } from 'vitest';
import { dark, light, Palette } from '../src/theme/palette';

const lum = (hex: string) => {
  const v = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
};
const contrast = (a: string, b: string) => {
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

describe.each([['light', light], ['dark', dark]] as [string, Palette][])('%s palette is readable (WCAG AA)', (_n, p) => {
  it('body text on page and card', () => {
    expect(contrast(p.text, p.bg)).toBeGreaterThanOrEqual(7);
    expect(contrast(p.text, p.surface)).toBeGreaterThanOrEqual(7);
  });
  it('secondary text on page and card', () => {
    expect(contrast(p.textSoft, p.bg)).toBeGreaterThanOrEqual(4.5);
    expect(contrast(p.textSoft, p.surface)).toBeGreaterThanOrEqual(4.5);
  });
  it('accent text on its soft background and on the page', () => {
    expect(contrast(p.primaryText, p.primarySoft)).toBeGreaterThanOrEqual(4.5);
    expect(contrast(p.primaryText, p.bg)).toBeGreaterThanOrEqual(4.5);
  });
  it('status colours on their soft backgrounds', () => {
    expect(contrast(p.success, p.successSoft)).toBeGreaterThanOrEqual(4.5);
    expect(contrast(p.danger, p.dangerSoft)).toBeGreaterThanOrEqual(4.5);
  });
});

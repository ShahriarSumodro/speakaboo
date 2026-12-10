/** The colours and line style of the drawn world. */
export const LINE = '#33201A';

export const INK = {
  skin: '#FFE1C6', skinShade: '#F2BA9A', skinLine: '#B9725A',
  hair: '#6A4330', hairShade: '#432819', hairLight: '#A5714C',
  shirt: '#F6F8FD', shirtShade: '#C3CFE8',
  vest: '#AC5C3C', vestShade: '#7F3D29', vestLight: '#C9785294',
  tie: '#2E726A', tieShade: '#1E524D', tieDot: '#F2CE6B',
  trousers: '#59586A', trousersShade: '#3F3E50',
  gold: '#E8B84E',
};

/** An open stroke: the usual settings for a drawn line. */
export const line = (width: number, colour: string = LINE) => ({ stroke: colour, strokeWidth: width, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const, fill: 'none' });

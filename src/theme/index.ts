import { Platform, TextStyle } from 'react-native';

// "Heritage bank" palette: ivory paper, forest-green ink, brass accents.
// Calm and bookish — color is used sparingly, hierarchy comes from type.
export const colors = {
  // Surfaces
  paper: '#FAF6EE',
  card: '#FFFDF7',
  parchment: '#F1EADB', // slightly deeper cream for insets
  hairline: '#E4DCC9',
  hairlineDark: '#CFC5AC',

  // Inks
  ink: '#1F2A22', // near-black with a green cast
  inkSoft: '#54604F',
  inkFaint: '#8B8A76',

  // Brand
  green: '#1E4D3B', // forest green — primary actions
  greenDeep: '#143529',
  greenWash: '#E7EEE5', // soft tint for selected/correct fills
  brass: '#A98C4B', // accents, numerals, laurels
  brassSoft: '#C9B686',
  gold: '#B99A5B',

  // Verdicts (muted — no traffic lights)
  correct: '#2E6B4F',
  correctWash: '#E7EEE5',
  wrong: '#9C4A38', // warm brick, not alarm red
  wrongWash: '#F4E4DE',

  // States
  locked: '#EDE6D6',
  lockedInk: '#B4AC97',
  onGreen: '#F7F3E8',
} as const;

export const spacing = {
  xs: 4,
  sm: 8,
  md: 16,
  lg: 24,
  xl: 32,
  xxl: 48,
} as const;

export const radius = {
  sm: 6,
  md: 10,
  lg: 14,
  pill: 999,
} as const;

// Serif display (New York on iOS), quiet sans for body UI.
export const fonts = Platform.select({
  ios: { serif: 'ui-serif', sans: 'system-ui' },
  default: { serif: 'serif', sans: 'sans-serif' },
})!;

export const type: Record<string, TextStyle> = {
  display: { fontFamily: fonts.serif, fontSize: 30, fontWeight: '700', color: colors.ink, letterSpacing: 0.2 },
  title: { fontFamily: fonts.serif, fontSize: 23, fontWeight: '700', color: colors.ink },
  serifBody: { fontFamily: fonts.serif, fontSize: 17, fontWeight: '400', color: colors.ink, lineHeight: 25 },
  body: { fontFamily: fonts.sans, fontSize: 16, fontWeight: '500', color: colors.ink, lineHeight: 23 },
  // Small-caps style labels: uppercase + tracked out
  label: {
    fontFamily: fonts.sans,
    fontSize: 12,
    fontWeight: '700',
    color: colors.inkSoft,
    letterSpacing: 1.6,
    textTransform: 'uppercase',
  },
  numeral: { fontFamily: fonts.serif, fontSize: 20, fontWeight: '600', color: colors.brass },
};

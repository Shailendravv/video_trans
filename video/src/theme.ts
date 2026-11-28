import React from 'react';
import {staticFile} from 'remotion';
import {loadFont as loadArchivo} from '@remotion/google-fonts/ArchivoBlack';
import {loadFont as loadInter} from '@remotion/google-fonts/Inter';
import {loadFont as loadMono} from '@remotion/google-fonts/JetBrainsMono';
import {loadFont as loadCaveat} from '@remotion/google-fonts/Caveat';
import {loadFont as loadEmoji} from '@remotion/google-fonts/NotoColorEmoji';
import {loadFont as loadLocal} from '@remotion/fonts';

const archivo = loadArchivo('normal', {subsets: ['latin']});
const inter = loadInter('normal', {weights: ['400', '500', '600', '700', '800'], subsets: ['latin']});
const mono = loadMono('normal', {weights: ['500', '700', '800'], subsets: ['latin']});
const caveat = loadCaveat('normal', {weights: ['600', '700'], subsets: ['latin']});
const emoji = loadEmoji();

// PehlaClick brand fonts, aliased so any weight maps to the right cut.
loadLocal({family: 'PcDisplay', weight: '100 900', url: staticFile('brand/Poppins-800.ttf')});
loadLocal({family: 'PcLabel', weight: '100 900', url: staticFile('brand/Poppins-600.ttf')});
loadLocal({family: 'PcHand', weight: '100 900', url: staticFile('brand/Mukta-700.ttf')});
loadLocal({family: 'PcBody', weight: '100 550', url: staticFile('brand/Mukta-500.ttf')});
loadLocal({family: 'PcBody', weight: '551 900', url: staticFile('brand/Mukta-700.ttf')});

/* Everything visual goes through CSS variables, so one set of scenes can be drawn in any theme. */
export const FONT = {
  display: 'var(--f-display)',
  body: 'var(--f-body)',
  mono: 'var(--f-mono)',
  hand: 'var(--f-hand)',
  emoji: emoji.fontFamily,
};

export const C = {
  bg: 'var(--bg)',
  orange: 'var(--accent)',
  orangeDeep: 'var(--accent-deep)',
  onAccent: 'var(--on-accent)',
  cta: 'var(--cta)',
  ctaDeep: 'var(--cta-deep)',
  onCta: 'var(--on-cta)',
  white: 'var(--fg)',
  muted: 'var(--muted)',
  card: 'var(--card)',
  cardBorder: 'var(--card-border)',
  surface: 'var(--surface)',
  surface2: 'var(--surface2)',
  track: 'var(--track)',
  frame: 'var(--frame)',
  green: '#22c55e',
  red: '#ef4444',
  paper: '#f2e8cf',
  ink: '#1f2a44',
};

/** Accent colour at an alpha, e.g. glow(0.25). */
export const glow = (a: number) => `rgba(var(--accent-rgb), ${a})`;
/** Tint any colour (hex or var) for chip backgrounds. */
export const tint = (c: string, pct = 12) => `color-mix(in srgb, ${c} ${pct}%, transparent)`;
/** Spread into styles of short labels/titles: ALL CAPS in the orange theme, as written in the brand theme. */
export const CAPS: React.CSSProperties = {textTransform: 'var(--case)' as React.CSSProperties['textTransform']};

export type ThemeName = 'orange' | 'pehla';

export const THEME_VARS: Record<ThemeName, Record<string, string>> = {
  orange: {
    '--bg': '#0a0a0b', '--accent': '#ff6a1a', '--accent-deep': '#e8540c', '--accent-rgb': '255,106,26', '--on-accent': '#140800',
    '--cta': '#ff6a1a', '--cta-deep': '#e8540c', '--on-cta': '#120700',
    '--fg': '#f4f4f5', '--muted': '#8b8b93', '--card': '#141417', '--card-border': '#2a2a30',
    '--surface': '#0f0f12', '--surface2': '#1a1a1f', '--track': '#26262c', '--frame': '#34343a',
    '--f-display': `${archivo.fontFamily}, sans-serif`, '--f-body': `${inter.fontFamily}, sans-serif`,
    '--f-mono': `${mono.fontFamily}, monospace`, '--f-hand': `${caveat.fontFamily}, cursive`,
    '--case': 'uppercase', '--title-fill': 'linear-gradient(180deg,#ffffff,#bdbdc4)',
  },
  pehla: {
    '--bg': '#0A2E2B', '--accent': '#14B8A6', '--accent-deep': '#0F766E', '--accent-rgb': '20,184,166', '--on-accent': '#042F2C',
    '--cta': '#84CC16', '--cta-deep': '#84CC16', '--on-cta': '#1F2937',
    '--fg': '#F0FDFA', '--muted': '#9CC9C2', '--card': '#0F3B37', '--card-border': '#1E5A54',
    '--surface': '#0B2523', '--surface2': '#123F3B', '--track': '#1E4A46', '--frame': '#1E3F3C',
    '--f-display': 'PcDisplay, sans-serif', '--f-body': 'PcBody, sans-serif',
    '--f-mono': 'PcLabel, sans-serif', '--f-hand': 'PcHand, sans-serif',
    '--case': 'none', '--title-fill': 'linear-gradient(180deg,#F0FDFA,#BEF264)',
  },
};

export type ThemeInfo = {name: ThemeName; handle: string; tagline: string; rounded: boolean};

export const THEMES: Record<ThemeName, ThemeInfo> = {
  orange: {name: 'orange', handle: '@engineercodewala', tagline: 'Apps for clinics & businesses', rounded: false},
  pehla: {name: 'pehla', handle: '@pehlaclick', tagline: 'Mobile App · Web & SaaS · AI Automation', rounded: true},
};

export const ThemeCtx = React.createContext<ThemeInfo>(THEMES.orange);
export const useTheme = () => React.useContext(ThemeCtx);

export const FPS = 30;
export const W = 1080;
export const H = 1920;

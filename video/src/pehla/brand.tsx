import React from 'react';
import {AbsoluteFill, Img, interpolate, random, staticFile, useCurrentFrame} from 'remotion';
import {loadFont} from '@remotion/fonts';
import {useIn} from '../components';

/* ---------- PehlaClick brand kit v1.0 ---------- */

const fonts: [string, string, string][] = [
  ['Poppins', '600', 'Poppins-600.ttf'], ['Poppins', '700', 'Poppins-700.ttf'], ['Poppins', '800', 'Poppins-800.ttf'],
  ['Mukta', '400', 'Mukta-400.ttf'], ['Mukta', '500', 'Mukta-500.ttf'], ['Mukta', '600', 'Mukta-600.ttf'], ['Mukta', '700', 'Mukta-700.ttf'],
];
fonts.forEach(([family, weight, file]) => loadFont({family, weight, url: staticFile(`brand/${file}`)}));

export const F = {head: 'Poppins, sans-serif', body: 'Mukta, sans-serif'};

export const B = {
  teal: '#0F766E',
  deep: '#134E4A',
  bright: '#14B8A6',
  lime: '#84CC16',
  limePop: '#BEF264',
  mint: '#F0FDFA',
  ink: '#1F2937',
  night: '#0A2E2B',
  card: 'rgba(240,253,250,0.06)',
  cardBorder: 'rgba(20,184,166,0.28)',
  muted: '#9CC9C2',
  red: '#F87171',
};

export const at = (d: number, f: number) => Math.round(d * f);
export const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/* ---------- background: deep teal + drum sound-waves ---------- */
export const BrandBackground: React.FC = () => {
  const frame = useCurrentFrame();
  const dots = new Array(18).fill(0).map((_, i) => {
    const x = random(`dx${i}`) * 1080;
    const y = ((random(`dy${i}`) * 2000 - frame * (0.3 + random(`ds${i}`) * 0.6)) % 2000 + 2000) % 2000 - 40;
    const r = 3 + random(`dr${i}`) * 5;
    return <div key={i} style={{position: 'absolute', left: x, top: y, width: r, height: r, borderRadius: '50%', background: 'rgba(190,242,100,0.18)'}} />;
  });
  return (
    <AbsoluteFill style={{background: `radial-gradient(110% 65% at 50% 0%, ${B.deep} 0%, ${B.night} 55%, #061f1d 100%)`}}>
      {/* drum sound-wave arcs, bottom-right */}
      {[0, 1, 2, 3].map((k) => {
        const p = ((frame / 70 + k / 4) % 1);
        return (
          <div key={k} style={{position: 'absolute', right: -380, bottom: -380, width: 1100, height: 1100, borderRadius: '50%',
            border: `6px solid rgba(20,184,166,${0.16 * (1 - p)})`, transform: `scale(${0.3 + p * 0.9})`}} />
        );
      })}
      {/* subtle dot grid */}
      <AbsoluteFill style={{backgroundImage: 'radial-gradient(rgba(240,253,250,0.05) 2px, transparent 2px)', backgroundSize: '44px 44px'}} />
      {dots}
    </AbsoluteFill>
  );
};

export const BrandHeader: React.FC<{badge: string; progress: number}> = ({badge, progress}) => (
  <>
    <div style={{position: 'absolute', top: 0, left: 0, height: 8, width: `${progress * 100}%`, background: B.bright, borderRadius: '0 4px 4px 0'}} />
    <div style={{position: 'absolute', top: 88, left: 56, display: 'flex', alignItems: 'center', gap: 14,
      background: 'rgba(240,253,250,0.07)', border: `1.5px solid ${B.cardBorder}`, borderRadius: 40, padding: '8px 24px 8px 8px'}}>
      <Img src={staticFile('brand/pehlaclick-profile-tile-512.png')} style={{width: 52, height: 52, borderRadius: 14}} />
      <span style={{fontFamily: F.head, fontWeight: 600, fontSize: 27, color: B.mint}}>@pehlaclick</span>
    </div>
    <div style={{position: 'absolute', top: 98, right: 56, fontFamily: F.head, fontWeight: 700, fontSize: 24, color: B.deep,
      background: B.limePop, padding: '8px 22px', borderRadius: 30}}>
      {badge}
    </div>
  </>
);

/** Big sentence-case headline; words wrapped in *stars* get the lime-pop accent. */
export const Headline: React.FC<{text: string; top: number; size?: number; delay?: number; align?: 'left' | 'center'}> = ({text, top, size = 92, delay = 0, align = 'left'}) => {
  const words = text.split(' ');
  const frame = useCurrentFrame();
  return (
    <div style={{position: 'absolute', top, left: 64, right: 64, textAlign: align, fontFamily: F.head, fontWeight: 800, fontSize: size, lineHeight: 1.12, color: B.mint}}>
      {words.map((w, i) => {
        const p = interpolate(frame, [delay + i * 3, delay + i * 3 + 10], [0, 1], clamp);
        const accent = w.startsWith('*');
        const clean = w.replace(/\*/g, '');
        return (
          <span key={i} style={{display: 'inline-block', marginRight: size * 0.25, opacity: p, transform: `translateY(${(1 - p) * 30}px)`, color: accent ? B.limePop : undefined}}>
            {clean}
          </span>
        );
      })}
    </div>
  );
};

export const Kicker: React.FC<{text: string; top: number; delay?: number; align?: 'left' | 'center'}> = ({text, top, delay = 0, align = 'left'}) => {
  const p = useIn(delay);
  return (
    <div style={{position: 'absolute', top, left: 64, right: 64, textAlign: align, opacity: p, transform: `translateY(${(1 - p) * 20}px)`}}>
      <span style={{fontFamily: F.head, fontWeight: 600, fontSize: 26, color: B.bright, background: 'rgba(20,184,166,0.12)', border: `1.5px solid ${B.cardBorder}`, padding: '8px 22px', borderRadius: 30}}>
        {text}
      </span>
    </div>
  );
};

export const Panel: React.FC<{style?: React.CSSProperties; children: React.ReactNode; light?: boolean; border?: string}> = ({style, children, light, border}) => (
  <div style={{background: light ? B.mint : B.card, border: `2px solid ${border ?? (light ? 'transparent' : B.cardBorder)}`, borderRadius: 28,
    boxShadow: light ? '0 30px 70px rgba(0,0,0,0.35)' : undefined, ...style}}>
    {children}
  </div>
);

export const Body: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <div style={{fontFamily: F.body, fontWeight: 500, fontSize: 34, color: B.mint, ...style}}>{children}</div>
);

/** Lime "action" chip: ink text on lime — the only place lime fills an area. */
export const ActionChip: React.FC<{children: React.ReactNode; size?: number}> = ({children, size = 64}) => (
  <div style={{display: 'inline-block', fontFamily: F.head, fontWeight: 800, fontSize: size, color: B.ink, background: B.lime, padding: `${size * 0.18}px ${size * 0.6}px`, borderRadius: size * 0.5,
    boxShadow: '0 16px 40px rgba(132,204,22,0.35)'}}>
    {children}
  </div>
);

/** Lime cursor arrow (brand "click" signature). */
export const Cursor: React.FC<{size?: number; style?: React.CSSProperties}> = ({size = 90, style}) => (
  <svg width={size} height={size} viewBox="0 0 40 40" style={style}>
    <path d="M6 4 L32 18 L20 21 L26 34 L21 36 L15 23 L6 31 Z" fill={B.limePop} stroke={B.deep} strokeWidth="2.2" strokeLinejoin="round" />
  </svg>
);

export const Icon: React.FC<{size?: number; style?: React.CSSProperties}> = ({size = 200, style}) => (
  <Img src={staticFile('brand/pehlaclick-icon-transparent.png')} style={{width: size, ...style}} />
);

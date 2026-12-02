import React from 'react';
import {AbsoluteFill, continueRender, delayRender, Img, interpolate, random, spring, staticFile, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {C, CAPS, FONT, useTheme} from './theme';

/* ---------- animation helpers ---------- */

/** 0→1 spring that starts at `delay` frames. */
export const useIn = (delay: number, damping = 14, durationInFrames?: number) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return spring({frame: frame - delay, fps, config: {damping, mass: 0.6}, durationInFrames});
};

/** Element that pops/slides in at `delay`. */
export const Pop: React.FC<{
  delay?: number;
  from?: 'up' | 'down' | 'left' | 'right' | 'scale';
  dist?: number;
  style?: React.CSSProperties;
  children: React.ReactNode;
}> = ({delay = 0, from = 'up', dist = 60, style, children}) => {
  const p = useIn(delay);
  const d = (1 - p) * dist;
  const t =
    from === 'up' ? `translateY(${d}px)` :
    from === 'down' ? `translateY(${-d}px)` :
    from === 'left' ? `translateX(${-d}px)` :
    from === 'right' ? `translateX(${d}px)` :
    `scale(${0.4 + 0.6 * p})`;
  return <div style={{opacity: Math.min(1, p * 1.4), transform: t, ...style}}>{children}</div>;
};

/* Share of the em box an emoji's visible glyph actually fills (largest side), cached per emoji. */
const inkCache = new Map<string, number>();
const measureInk = (e: string): number | null => {
  const hit = inkCache.get(e);
  if (hit) return hit;
  const ctx = typeof document !== 'undefined' ? document.createElement('canvas').getContext('2d') : null;
  if (!ctx) return null;
  ctx.font = `100px ${FONT.emoji}`;
  const m = ctx.measureText(e);
  const ink = Math.max(m.actualBoundingBoxLeft + m.actualBoundingBoxRight, m.actualBoundingBoxAscent + m.actualBoundingBoxDescent) / 100;
  if (!(ink > 0.2 && ink < 2)) return null; // font not ready or bogus metrics
  inkCache.set(e, ink);
  return ink;
};

/** Ink ratio for `e` once the emoji font has loaded; holds the render until then. */
const useInk = (e: string, enabled: boolean) => {
  const [ink, setInk] = React.useState<number | null>(() => (enabled ? inkCache.get(e) ?? null : null));
  React.useEffect(() => {
    if (!enabled || inkCache.has(e)) { if (enabled) setInk(inkCache.get(e)!); return; }
    const handle = delayRender(`emoji ink ${e}`);
    document.fonts.load(`100px ${FONT.emoji}`, e)
      .catch(() => undefined)
      .then(() => setInk(measureInk(e)))
      .finally(() => continueRender(handle));
  }, [e, enabled]);
  return ink;
};

/**
 * `size` is the font size. With `fit`, `size` is instead the box the visible glyph should fill,
 * so narrow emojis (📱, 🧍) come out as big as wide ones (💡, 🚀).
 */
export const Emoji: React.FC<{e: string; size: number; fit?: boolean; style?: React.CSSProperties}> = ({e, size, fit = false, style}) => {
  const ink = useInk(e, fit);
  const fontSize = fit ? size / (ink ?? 0.9) : size;
  return <span style={{fontFamily: FONT.emoji, fontSize, lineHeight: 1, display: 'inline-block', ...style}}>{e}</span>;
};

/** Fades the whole scene out over the last few frames. */
export const SceneFade: React.FC<{d: number; children: React.ReactNode}> = ({d, children}) => {
  const frame = useCurrentFrame();
  const o = interpolate(frame, [d - 7, d], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return <AbsoluteFill style={{opacity: o}}>{children}</AbsoluteFill>;
};

/** Typewriter text (handwritten callouts). */
export const Typed: React.FC<{text: string; delay: number; cps?: number; style?: React.CSSProperties}> = ({text, delay, cps = 18, style}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const n = Math.max(0, Math.floor(((frame - delay) / fps) * cps));
  return <div style={{fontFamily: FONT.hand, fontWeight: 700, ...style}}>{text.slice(0, n)}</div>;
};

export const Count: React.FC<{to: number; delay: number; dur?: number; fmt?: (n: number) => string}> = ({to, delay, dur = 30, fmt}) => {
  const frame = useCurrentFrame();
  const v = interpolate(frame, [delay, delay + dur], [0, to], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic),
  });
  const n = Math.round(v);
  return <>{fmt ? fmt(n) : n}</>;
};

/* ---------- brand ---------- */

export const Logo: React.FC<{size: number}> = ({size}) => {
  const theme = useTheme();
  if (theme.name === 'pehla') {
    return <Img src={staticFile('brand/pehlaclick-profile-tile-512.png')} style={{width: size, height: size, borderRadius: size * 0.22}} />;
  }
  return <OrangeLogo size={size} />;
};

const OrangeLogo: React.FC<{size: number}> = ({size}) => (
  <svg width={size} height={size * 0.62} viewBox="0 0 100 62">
    <defs>
      <linearGradient id="lg" x1="0" x2="1">
        <stop offset="0" stopColor="#ffffff" />
        <stop offset="1" stopColor="#c9c9cf" />
      </linearGradient>
    </defs>
    <rect x="2" y="14" width="44" height="9" rx="4.5" fill="url(#lg)" />
    <rect x="2" y="27" width="34" height="9" rx="4.5" fill="url(#lg)" />
    <rect x="2" y="40" width="40" height="9" rx="4.5" fill="url(#lg)" />
    <path d="M58 8 L90 31 L58 54" stroke={C.orange} strokeWidth="11" fill="none" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

/* ---------- background & chrome ---------- */

export const Background: React.FC = () => {
  const frame = useCurrentFrame();
  const drift = Math.sin(frame / 60) * 14;
  const lines = new Array(14).fill(0).map((_, i) => {
    const y = 150 + random(`ly${i}`) * 1650;
    const len = 60 + random(`ll${i}`) * 160;
    const speed = 0.6 + random(`ls${i}`) * 1.6;
    const x = ((random(`lx${i}`) * 1400 - frame * speed) % 1400 + 1400) % 1400 - 100;
    return <div key={i} style={{position: 'absolute', top: y, left: x, width: len, height: 2, background: 'rgba(255,120,60,0.10)', borderRadius: 2}} />;
  });
  return (
    <AbsoluteFill style={{background: `radial-gradient(120% 70% at 50% 110%, #3a1606 0%, #1a0b05 40%, ${C.bg} 75%)`}}>
      {/* big chevron watermark */}
      <svg style={{position: 'absolute', left: 470 + drift, top: 700}} width={760} height={1100} viewBox="0 0 760 1100">
        <path d="M120 80 L620 550 L120 1020" stroke="rgba(255,106,26,0.09)" strokeWidth="110" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      {/* faint skeleton bars on left */}
      {[0, 1, 2, 3].map((i) => (
        <div key={i} style={{position: 'absolute', left: 60 - i * 10, top: 900 + i * 95, width: 300 + (i % 2) * 120, height: 44, borderRadius: 22, background: 'rgba(255,255,255,0.025)', filter: 'blur(2px)'}} />
      ))}
      {lines}
    </AbsoluteFill>
  );
};

export const Slant: React.FC<{bg: string; color: string; children: React.ReactNode; style?: React.CSSProperties; skew?: number}> = ({bg, color, children, style, skew = 14}) => {
  const {rounded} = useTheme();
  return (
    <div style={{
      display: 'inline-block', background: bg, color, padding: '6px 22px', ...CAPS,
      ...(rounded ? {borderRadius: 999} : {clipPath: `polygon(${skew}px 0, 100% 0, calc(100% - ${skew}px) 100%, 0 100%)`}), ...style,
    }}>{children}</div>
  );
};

export const Header: React.FC<{badge: string; progress: number}> = ({badge, progress}) => {
  const theme = useTheme();
  return (
  <>
    <div style={{position: 'absolute', top: 0, left: 0, height: 7, width: `${progress * 100}%`, background: C.orange}} />
    <div style={{
      position: 'absolute', top: 92, left: 56, display: 'flex', alignItems: 'center', gap: 14,
      background: 'rgba(255,255,255,0.05)', border: '1.5px solid rgba(255,255,255,0.08)', borderRadius: 12, padding: '10px 18px',
    }}>
      <Logo size={40} />
      <span style={{fontFamily: FONT.mono, fontWeight: 500, fontSize: 26, color: C.white}}>{theme.handle}</span>
    </div>
    <Slant bg={C.orange} color={C.onAccent} style={{position: 'absolute', top: 96, right: 56, fontFamily: FONT.mono, fontWeight: 700, fontSize: 24, letterSpacing: 1.5}}>
      {badge}
    </Slant>
  </>
  );
};

/** Problem-style title: small white tag + orange box line + white line + outline number. */
export const ProblemTitle: React.FC<{tag: string; l1: string; l2: string; num: string}> = ({tag, l1, l2, num}) => {
  const a = useIn(0);
  const b = useIn(5);
  const c = useIn(9);
  const n = useIn(12, 20);
  return (
    <>
      <Slant bg={C.white} color="#111" style={{position: 'absolute', top: 195, left: 66, fontFamily: FONT.mono, fontWeight: 700, fontSize: 22, letterSpacing: 2, opacity: a, transform: `translateX(${(1 - a) * -40}px)`}}>
        {tag}
      </Slant>
      <div style={{position: 'absolute', top: 280, left: 20, transform: `translateX(${(1 - b) * -500}px)`}}>
        <Slant bg={`linear-gradient(90deg, ${C.orangeDeep}, ${C.orange})`} color={C.onAccent} skew={34} style={{fontFamily: FONT.display, fontSize: 108, lineHeight: 1, padding: '10px 60px 6px 54px'}}>
          {l1}
        </Slant>
      </div>
      <div style={{position: 'absolute', top: 395, left: 62, fontFamily: FONT.display, fontSize: 108, lineHeight: 1, opacity: c, transform: `translateY(${(1 - c) * 30}px)`,
        background: 'var(--title-fill)', WebkitBackgroundClip: 'text', color: 'transparent', ...CAPS}}>
        {l2}
      </div>
      <div style={{position: 'absolute', top: 290, right: 60, fontFamily: FONT.mono, fontWeight: 800, fontSize: 270, lineHeight: 1,
        color: 'transparent', WebkitTextStroke: `3px ${C.orange}`, opacity: n * 0.85, transform: `scale(${0.8 + 0.2 * n})`}}>
        {num}
      </div>
    </>
  );
};

/** Solution-style title: icon tile + white heading + orange sub tag. */
export const SolutionTitle: React.FC<{icon: string; title: string; sub: string}> = ({icon, title, sub}) => {
  const a = useIn(0);
  const b = useIn(6);
  return (
    <div style={{position: 'absolute', top: 175, left: 56, display: 'flex', alignItems: 'center', gap: 28}}>
      <div style={{width: 120, height: 120, borderRadius: 26, background: C.card, border: `2px solid ${C.cardBorder}`, display: 'flex', alignItems: 'center', justifyContent: 'center',
        transform: `scale(${a})`}}>
        <Emoji e={icon} size={64} />
      </div>
      <div style={{opacity: a, transform: `translateX(${(1 - a) * 40}px)`}}>
        <div style={{fontFamily: FONT.display, fontSize: 70, color: C.white, lineHeight: 1, ...CAPS}}>{title}</div>
        <Slant bg={C.orange} color={C.onAccent} style={{marginTop: 12, fontFamily: FONT.mono, fontWeight: 700, fontSize: 21, letterSpacing: 2, opacity: b}}>
          {sub}
        </Slant>
      </div>
    </div>
  );
};

/** Black/orange hazard-tape banner. */
export const Tape: React.FC<{text: string; delay: number; top: number}> = ({text, delay, top}) => {
  const p = useIn(delay, 11);
  return (
    <div style={{position: 'absolute', top, left: 0, right: 0, display: 'flex', justifyContent: 'center',
      transform: `rotate(-3deg) scale(${0.6 + 0.4 * p})`, opacity: p}}>
      <div style={{background: C.surface, padding: '20px 48px', color: C.white, fontFamily: FONT.display, fontSize: 54, letterSpacing: 1, ...CAPS,
        borderTop: '10px solid transparent', borderBottom: '10px solid transparent',
        borderImage: `repeating-linear-gradient(-45deg, ${C.orange} 0 14px, var(--surface) 14px 28px) 10`}}>
        {text}
      </div>
    </div>
  );
};

export const Card: React.FC<{style?: React.CSSProperties; children: React.ReactNode; border?: string}> = ({style, children, border}) => (
  <div style={{background: C.card, border: `2px solid ${border ?? C.cardBorder}`, borderRadius: 22, ...style}}>{children}</div>
);

export const MonoLabel: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <div style={{fontFamily: FONT.mono, fontWeight: 500, fontSize: 19, letterSpacing: 2, color: C.muted, ...CAPS, ...style}}>{children}</div>
);

export const Phone: React.FC<{w?: number; h?: number; light?: boolean; style?: React.CSSProperties; children: React.ReactNode}> = ({w = 390, h = 760, light, style, children}) => (
  <div style={{
    width: w, height: h, borderRadius: 60, background: light ? '#f5f5f7' : C.surface, border: `7px solid ${C.frame}`,
    boxShadow: '0 40px 80px rgba(0,0,0,0.55)', position: 'relative', overflow: 'hidden', ...style,
  }}>
    <div style={{position: 'absolute', top: 24, left: 40, fontFamily: FONT.body, fontWeight: 700, fontSize: 22, color: light ? '#111' : C.white}}>9:41</div>
    <div style={{position: 'absolute', top: 18, left: '50%', marginLeft: -62, width: 124, height: 36, borderRadius: 18, background: '#000'}} />
    <div style={{position: 'absolute', inset: '78px 0 0 0'}}>{children}</div>
  </div>
);

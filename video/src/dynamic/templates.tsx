/* Generic PehlaClick scene templates. Every template takes its words from props (written by
   planner.py), lays out in a flex column so longer text pushes content down instead of
   overlapping, and times its animations as fractions of the scene length `d` (at(d, f)). */
import React from 'react';
import {AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {Count, Emoji, Pop, useIn} from '../components';
import {ActionChip, at, B, Body, clamp, Cursor, F, Panel} from '../pehla/brand';
import type {
  BeforeAfterProps, ChatProps, CtaProps, FeatureGridProps, HookProps, PainListProps,
  PhoneScreenProps, SolutionProps, StatProps, StepsProps, TemplateName,
} from './types';

type T<P> = React.FC<{d: number; p: P}>;

/* ---------- text helpers ---------- */

const plain = (s: string) => s.replace(/\*/g, '');

/** Shrink a font size for long text: full size up to `ref` characters, then by sqrt, never below 60 %. */
export const fit = (text: string, base: number, ref: number) => {
  const n = plain(text).length;
  return n <= ref ? base : Math.max(base * 0.6, base * Math.sqrt(ref / n));
};

/** Splits "Orders *miss ho* rahe hain" into words, marking the words between stars as accent. */
const tokens = (text: string) => {
  let on = false;
  return text.split(/\s+/).filter(Boolean).map((w) => {
    const starts = w.startsWith('*');
    const ends = w.replace(/[.,!?…:;]+$/, '').endsWith('*');
    const accent = on || starts;
    if (starts) on = true;
    if (ends) on = false;
    return {w: plain(w), accent};
  });
};

/** Inline text with *accent* words in Lime Pop (no animation). */
const Acc: React.FC<{text: string; color?: string}> = ({text, color = B.limePop}) => (
  <>{tokens(text).map((t, i) => <span key={i} style={{color: t.accent ? color : undefined}}>{t.w}{' '}</span>)}</>
);

/** Word-by-word animated headline in flow layout. */
const Words: React.FC<{text: string; size: number; delay?: number; align?: 'left' | 'center'; color?: string}> = ({text, size, delay = 0, align = 'left', color = B.mint}) => {
  const frame = useCurrentFrame();
  return (
    <div style={{textAlign: align, fontFamily: F.head, fontWeight: 800, fontSize: size, lineHeight: 1.12, color}}>
      {tokens(text).map((t, i) => {
        const p = interpolate(frame, [delay + i * 3, delay + i * 3 + 10], [0, 1], clamp);
        return (
          <span key={i} style={{display: 'inline-block', marginRight: size * 0.25, opacity: p, transform: `translateY(${(1 - p) * 30}px)`, color: t.accent ? B.limePop : undefined}}>
            {t.w}
          </span>
        );
      })}
    </div>
  );
};

const KickerChip: React.FC<{text: string; delay?: number; align?: 'left' | 'center'}> = ({text, delay = 0, align = 'left'}) => {
  const p = useIn(delay);
  return (
    <div style={{textAlign: align, opacity: p, transform: `translateY(${(1 - p) * 20}px)`}}>
      <span style={{display: 'inline-block', fontFamily: F.head, fontWeight: 600, fontSize: 26, color: B.bright, background: 'rgba(20,184,166,0.12)', border: `1.5px solid ${B.cardBorder}`, padding: '8px 22px', borderRadius: 30}}>
        {text}
      </span>
    </div>
  );
};

/** Kicker chip + headline, the top block of most templates. */
const Title: React.FC<{kicker?: string; headline: string; base?: number; align?: 'left' | 'center'}> = ({kicker, headline, base = 84, align = 'left'}) => (
  <div style={{display: 'flex', flexDirection: 'column', gap: 26}}>
    {kicker ? <KickerChip text={kicker} align={align} /> : null}
    <Words text={headline} size={fit(headline, base, 24)} delay={4} align={align} />
  </div>
);

/** Page column below the header: top 210, sides 64, bottom 110. */
const Col: React.FC<{children: React.ReactNode; gap?: number; justify?: React.CSSProperties['justifyContent']}> = ({children, gap = 44, justify = 'flex-start'}) => (
  <AbsoluteFill style={{padding: '210px 64px 110px', display: 'flex', flexDirection: 'column', gap, justifyContent: justify}}>
    {children}
  </AbsoluteFill>
);

/** Fills the space under the title and centres the content in it. */
const Stage: React.FC<{children: React.ReactNode; gap?: number}> = ({children, gap = 40}) => (
  <div style={{flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap, paddingBottom: 60}}>{children}</div>
);

const Tile: React.FC<{e: string; size?: number; bg?: string}> = ({e, size = 100, bg = 'rgba(20,184,166,0.16)'}) => (
  <div style={{width: size, height: size, flex: 'none', borderRadius: size * 0.26, background: bg, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
    <Emoji e={e} size={size * 0.58} />
  </div>
);

/* ---------- 1. hook ---------- */
const Hook: T<HookProps> = ({d, p}) => {
  const frame = useCurrentFrame();
  const bulb = useIn(4, 9);
  const glow = 0.5 + 0.5 * Math.sin(frame / 6);
  return (
    <Col justify="center" gap={60}>
      <div style={{display: 'flex', justifyContent: 'center'}}>
        <div style={{width: 460, height: 460, borderRadius: '50%', background: `radial-gradient(circle, rgba(190,242,100,${0.35 * glow}) 0%, transparent 70%)`,
          display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${bulb})`}}>
          <Emoji e={p.emoji || '💡'} size={260} fit />
        </div>
      </div>
      <Words text={p.line1} size={fit(p.line1, 96, 22)} delay={8} align="center" />
      <Words text={p.line2} size={fit(p.line2, 106, 18)} delay={at(d, 0.55)} align="center" />
    </Col>
  );
};

/* ---------- 2. pain_list ---------- */
const PainList: T<PainListProps> = ({d, p}) => {
  const frame = useCurrentFrame();
  const rows = p.rows.slice(0, 5);
  const footerIn = useIn(at(d, 0.72));
  return (
    <Col>
      <Title kicker={p.kicker} headline={p.headline} />
      <Stage>
      <Pop delay={10} from="up" dist={100}>
        <Panel light style={{padding: '40px 44px'}}>
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
            <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 38, color: B.teal}}>{p.title || 'Aaj ka haal'}</div>
            {p.emoji ? <Pop delay={at(d, 0.4)} from="scale"><Emoji e={p.emoji} size={90} /></Pop> : null}
          </div>
          {rows.map((r, i) => (
            <div key={i} style={{display: 'flex', justifyContent: 'space-between', gap: 20, fontFamily: F.body, fontSize: 42, color: B.ink, padding: '22px 0',
              borderBottom: i < rows.length - 1 ? '2px dashed #cfe7e1' : undefined, opacity: interpolate(frame, [14 + i * at(d, 0.07), 22 + i * at(d, 0.07)], [0, 1], clamp)}}>
              <span>{r.label}</span>
              {r.value ? <span style={{fontFamily: F.head, fontWeight: 700, color: '#dc2626', whiteSpace: 'nowrap'}}>{r.value}</span> : null}
            </div>
          ))}
        </Panel>
      </Pop>
      {p.footer ? (
        <Body style={{textAlign: 'center', fontSize: 48, fontWeight: 600, opacity: footerIn}}><Acc text={p.footer} /></Body>
      ) : null}
      </Stage>
    </Col>
  );
};

/* ---------- 3. chat ---------- */
const Chat: T<ChatProps> = ({d, p}) => {
  const msgs = p.messages.slice(0, 4);
  return (
    <Col>
      <Title kicker={p.kicker} headline={p.headline} />
      <Stage>
      <Panel style={{padding: '40px 32px', display: 'flex', flexDirection: 'column', gap: 34}}>
        {msgs.map((m, i) => {
          const me = m.from === 'me';
          return (
            <Pop key={i} delay={at(d, 0.15) + i * at(d, 0.13)} from={me ? 'right' : 'left'} dist={80}
              style={{alignSelf: me ? 'flex-end' : 'flex-start', maxWidth: '82%'}}>
              <div style={{background: me ? B.teal : '#1f3b38', borderRadius: me ? '28px 28px 6px 28px' : '28px 28px 28px 6px', padding: '22px 28px'}}>
                {m.name ? <div style={{fontFamily: F.head, fontWeight: 600, fontSize: 24, color: me ? B.limePop : B.bright, marginBottom: 4}}>{m.name}</div> : null}
                <div style={{fontFamily: F.body, fontWeight: 500, fontSize: 44, lineHeight: 1.25, color: B.mint}}><Acc text={m.text} /></div>
                {m.time ? <div style={{fontFamily: F.body, fontSize: 22, color: me ? '#c7f0e8' : B.muted, textAlign: 'right', marginTop: 4}}>{m.time}</div> : null}
              </div>
            </Pop>
          );
        })}
      </Panel>
      </Stage>
    </Col>
  );
};

/* ---------- 4. stat ---------- */
const Stat: T<StatProps> = ({d, p}) => {
  const n = useIn(at(d, 0.18), 12);
  const label = `${p.prefix ?? ''}${Math.round(p.value).toLocaleString('en-IN')}${p.suffix ?? ''}`;
  return (
    <Col>
      <Title kicker={p.kicker} headline={p.headline} />
      <div style={{flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 20}}>
        <div style={{fontFamily: F.head, fontWeight: 800, fontSize: fit(label, 230, 5), color: B.limePop, lineHeight: 1, opacity: n, transform: `scale(${0.6 + 0.4 * n})`}}>
          {p.prefix}<Count to={p.value} delay={at(d, 0.18)} dur={at(d, 0.3)} fmt={(v) => v.toLocaleString('en-IN')} />{p.suffix}
        </div>
        <Body style={{fontSize: 50, fontWeight: 600, textAlign: 'center', opacity: useIn(at(d, 0.35))}}><Acc text={p.label} /></Body>
        {p.caption ? (
          <Pop delay={at(d, 0.6)} style={{marginTop: 40, alignSelf: 'stretch'}}>
            <Panel style={{padding: '28px 36px', textAlign: 'center'}}>
              <Body style={{fontSize: 38, color: B.muted}}><Acc text={p.caption} color={B.bright} /></Body>
            </Panel>
          </Pop>
        ) : null}
      </div>
    </Col>
  );
};

/* ---------- 5. before_after ---------- */
const BeforeAfter: T<BeforeAfterProps> = ({d, p}) => {
  const box = (label: string, items: string[], good: boolean, delay: number) => (
    <Pop delay={delay} from={good ? 'right' : 'left'} dist={120}>
      <Panel border={good ? B.limePop : 'rgba(248,113,113,0.55)'} style={{padding: '30px 36px', background: good ? 'rgba(190,242,100,0.07)' : 'rgba(248,113,113,0.07)'}}>
        <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 40, color: good ? B.limePop : B.red, marginBottom: 14}}>{label}</div>
        {items.slice(0, 3).map((t, i) => (
          <div key={i} style={{display: 'flex', gap: 20, alignItems: 'baseline', fontFamily: F.body, fontWeight: 500, fontSize: 46, color: B.mint, padding: '12px 0'}}>
            <span style={{fontFamily: F.head, fontWeight: 800, color: good ? B.limePop : B.red}}>{good ? '✓' : '✗'}</span>
            <span><Acc text={t} /></span>
          </div>
        ))}
      </Panel>
    </Pop>
  );
  return (
    <Col>
      <Title headline={p.headline} />
      <Stage gap={50}>
      {box(p.beforeLabel || 'Pehle', p.before, false, 12)}
      {box(p.afterLabel || 'Ab, PehlaClick ke saath', p.after, true, at(d, 0.45))}
      </Stage>
    </Col>
  );
};

/* ---------- 6. solution ---------- */
const Solution: T<SolutionProps> = ({d, p}) => {
  const frame = useCurrentFrame();
  const logo = useIn(4, 10);
  const beat = 1 + 0.035 * Math.max(0, Math.sin(frame / 4.5));
  return (
    <Col gap={50}>
      <KickerChip text="Solution" align="center" />
      <div style={{display: 'flex', justifyContent: 'center', transform: `scale(${logo * beat})`, opacity: logo}}>
        <Img src={staticFile('brand/pehlaclick-logo-on-dark.png')} style={{width: 800, borderRadius: 40}} />
      </div>
      <Words text={p.headline} size={fit(p.headline, 78, 26)} delay={at(d, 0.22)} align="center" />
      <div style={{flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 28, paddingBottom: 60}}>
        {p.pillars.slice(0, 3).map((x, i) => (
          <Pop key={i} delay={at(d, 0.42) + i * 7} from="left" dist={120}>
            <Panel style={{padding: '30px 36px', display: 'flex', alignItems: 'center', gap: 30}}>
              <Tile e={x.emoji} size={116} />
              <div>
                <div style={{fontFamily: F.head, fontWeight: 700, fontSize: fit(x.title, 48, 18), color: B.mint}}>{x.title}</div>
                {x.sub ? <div style={{fontFamily: F.body, fontWeight: 500, fontSize: 30, color: B.bright}}>{x.sub}</div> : null}
              </div>
            </Panel>
          </Pop>
        ))}
      </div>
    </Col>
  );
};

/* ---------- 7. phone_screen ---------- */
const PhoneFrame: React.FC<{w: number; h: number; children: React.ReactNode}> = ({w, h, children}) => (
  <div style={{width: w, height: h, flex: 'none', borderRadius: 64, background: B.mint, border: '10px solid #0d1f1d', boxShadow: '0 40px 90px rgba(0,0,0,0.5)', overflow: 'hidden', position: 'relative'}}>
    <div style={{position: 'absolute', top: 16, left: '50%', marginLeft: -60, width: 120, height: 34, borderRadius: 17, background: '#0d1f1d', zIndex: 2}} />
    <div style={{position: 'absolute', inset: '70px 0 0 0'}}>{children}</div>
  </div>
);

const PhoneScreen: T<PhoneScreenProps> = ({d, p}) => {
  const frame = useCurrentFrame();
  const rows = p.rows.slice(0, 4);
  const tapAt = at(d, 0.45);
  const cur = interpolate(frame, [tapAt - 20, tapAt], [0, 1], clamp);
  const tapped = frame >= tapAt;
  const toast = useIn(at(d, 0.6));
  return (
    <Col gap={50}>
      <Title kicker={p.kicker} headline={p.headline} base={78} />
      <Stage>
      <div style={{display: 'flex', gap: 34, alignItems: 'flex-start', position: 'relative'}}>
        <Pop delay={8} from="up" dist={140}>
          <PhoneFrame w={500} h={940}>
            <div style={{padding: '10px 30px'}}>
              <div style={{fontFamily: F.head, fontWeight: 800, fontSize: fit(p.appTitle, 38, 16), color: B.deep}}>{p.appTitle}</div>
              {p.appSub ? <div style={{fontFamily: F.body, fontSize: 25, color: '#5B6F6B'}}>{p.appSub}</div> : null}
              <div style={{display: 'flex', flexDirection: 'column', gap: 18, marginTop: 26}}>
                {rows.map((r, i) => (
                  <div key={i} style={{background: 'white', borderRadius: 22, padding: 18, display: 'flex', alignItems: 'center', gap: 16, boxShadow: '0 4px 14px rgba(15,118,110,0.1)',
                    opacity: interpolate(frame, [12 + i * 6, 20 + i * 6], [0, 1], clamp)}}>
                    <Tile e={r.emoji} size={78} bg="#E3F1EC" />
                    <div style={{flex: 1, minWidth: 0}}>
                      <div style={{fontFamily: F.head, fontWeight: 600, fontSize: 26, color: B.ink}}>{r.title}</div>
                      {r.sub ? <div style={{fontFamily: F.body, fontSize: 22, color: '#5B6F6B'}}>{r.sub}</div> : null}
                    </div>
                    {r.badge ? (
                      <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 20, color: tapped && i === 0 ? 'white' : B.teal, background: tapped && i === 0 ? B.teal : '#E3F1EC',
                        borderRadius: 14, padding: '8px 12px', whiteSpace: 'nowrap'}}>{tapped && i === 0 ? '✓' : r.badge}</div>
                    ) : null}
                  </div>
                ))}
              </div>
            </div>
          </PhoneFrame>
        </Pop>
        <Cursor size={104} style={{position: 'absolute', left: 400 + (1 - cur) * 200, top: 240 + (1 - cur) * 300, opacity: cur > 0 ? 1 : 0}} />
        <div style={{flex: 1, display: 'flex', flexDirection: 'column', gap: 24, paddingTop: 60}}>
          {(p.chips ?? []).slice(0, 3).map((c, i) => (
            <Pop key={i} delay={at(d, 0.2) + i * 6} from="right">
              <Panel style={{padding: '20px 24px', display: 'flex', alignItems: 'center', gap: 16}}>
                <Emoji e={c.emoji} size={46} /><span style={{fontFamily: F.head, fontWeight: 700, fontSize: fit(c.text, 32, 9), color: B.mint}}>{c.text}</span>
              </Panel>
            </Pop>
          ))}
          {p.toast ? (
            <div style={{marginTop: 30, transform: `scale(${toast})`, opacity: toast}}>
              <Panel border={B.limePop} style={{padding: '24px 26px', background: 'rgba(190,242,100,0.08)'}}>
                <div style={{fontFamily: F.head, fontWeight: 700, fontSize: fit(p.toast.title, 34, 12), color: B.limePop}}>{p.toast.title}</div>
                {p.toast.sub ? <div style={{fontFamily: F.body, fontSize: 27, color: B.mint}}>{p.toast.sub}</div> : null}
              </Panel>
            </div>
          ) : null}
        </div>
      </div>
      </Stage>
    </Col>
  );
};

/* ---------- 8. feature_grid ---------- */
const FeatureGrid: T<FeatureGridProps> = ({d, p}) => {
  const cards = p.cards.slice(0, 4);
  const full = cards.length <= 2;
  return (
    <Col gap={50}>
      <Title kicker={p.kicker} headline={p.headline} base={80} />
      <Stage>
      <div style={{display: 'flex', flexWrap: 'wrap', gap: 28}}>
        {cards.map((c, i) => (
          <Pop key={i} delay={at(d, 0.18) + i * at(d, 0.1)} from="scale"
            style={{width: full || (cards.length === 3 && i === 2) ? '100%' : 'calc(50% - 14px)'}}>
            <Panel style={{padding: '44px 34px', display: 'flex', flexDirection: full || (cards.length === 3 && i === 2) ? 'row' : 'column', gap: 22, alignItems: 'flex-start', height: '100%', boxSizing: 'border-box'}}>
              <Tile e={c.emoji} size={110} />
              <div>
                <div style={{fontFamily: F.head, fontWeight: 700, fontSize: fit(c.title, 46, 14), color: B.mint, lineHeight: 1.15}}>{c.title}</div>
                {c.sub ? <div style={{fontFamily: F.body, fontWeight: 500, fontSize: 32, color: B.bright, marginTop: 8, lineHeight: 1.25}}>{c.sub}</div> : null}
              </div>
            </Panel>
          </Pop>
        ))}
      </div>
      </Stage>
    </Col>
  );
};

/* ---------- 9. steps ---------- */
const Steps: T<StepsProps> = ({d, p}) => {
  const frame = useCurrentFrame();
  const steps = p.steps.slice(0, 5);
  const fill = interpolate(frame, [at(d, 0.12), at(d, 0.68)], [0, 1], clamp);
  const row = steps.length >= 5 ? 200 : 250;
  return (
    <Col>
      <Title kicker={p.kicker} headline={p.headline} />
      <Stage gap={60}>
      <div style={{position: 'relative', height: row * (steps.length - 1) + 108}}>
        <div style={{position: 'absolute', top: 54, left: 50, width: 8, height: row * (steps.length - 1), background: 'rgba(240,253,250,0.1)', borderRadius: 4}}>
          <div style={{width: '100%', height: `${fill * 100}%`, background: B.bright, borderRadius: 4}} />
        </div>
        {steps.map((s, i) => {
          const reached = fill >= i / Math.max(1, steps.length - 1) - 0.001;
          return (
            <Pop key={i} delay={at(d, 0.12) + i * at(d, 0.12)} from="right" style={{position: 'absolute', top: i * row, left: 0, right: 0, display: 'flex', alignItems: 'center', gap: 36}}>
              <div style={{width: 108, height: 108, flex: 'none', borderRadius: '50%', background: reached ? B.teal : '#123c38', border: `4px solid ${reached ? B.bright : B.cardBorder}`,
                display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                <Emoji e={s.emoji} size={54} />
              </div>
              <div style={{flex: 1}}>
                <div style={{fontFamily: F.body, fontWeight: 600, fontSize: 26, color: B.bright}}>Step {i + 1}</div>
                <div style={{fontFamily: F.head, fontWeight: 700, fontSize: fit(s.title, 52, 16), color: B.mint}}>{s.title}</div>
              </div>
              {reached ? <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 52, color: B.limePop}}>✓</span> : null}
            </Pop>
          );
        })}
      </div>
      {p.footer ? (
        <Pop delay={at(d, 0.75)} style={{textAlign: 'center'}}>
          <Body style={{fontSize: 42, fontWeight: 600}}><Acc text={p.footer} /></Body>
        </Pop>
      ) : null}
      </Stage>
    </Col>
  );
};

/* ---------- 10. cta ---------- */
const Cta: T<CtaProps> = ({d, p}) => {
  const frame = useCurrentFrame();
  const tile = useIn(at(d, 0.15), 10);
  const chip = useIn(at(d, 0.45), 9);
  return (
    <Col gap={40}>
      <Words text={p.line} size={fit(p.line, 86, 24)} align="center" />
      <div style={{position: 'relative', alignSelf: 'center', width: 500, height: 500, flex: 'none'}}>
        {[0, 1, 2].map((k) => {
          const q = (frame / 40 + k / 3) % 1;
          return <div key={k} style={{position: 'absolute', inset: 0, borderRadius: '50%', border: `4px solid rgba(190,242,100,${0.5 * (1 - q) * tile})`, transform: `scale(${0.5 + q * 0.5})`}} />;
        })}
        <Img src={staticFile('brand/pehlaclick-profile-tile-512.png')} style={{position: 'absolute', left: 105, top: 105, width: 290, height: 290, borderRadius: 64,
          transform: `scale(${tile})`, boxShadow: '0 30px 80px rgba(0,0,0,0.45)'}} />
      </div>
      <Pop delay={at(d, 0.3)} style={{textAlign: 'center'}}>
        <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 76, color: B.mint}}>{p.handle}</div>
        <div style={{fontFamily: F.body, fontWeight: 500, fontSize: 32, color: B.bright}}>{p.services || 'Mobile App · Web & SaaS · AI Automation'}</div>
      </Pop>
      <div style={{textAlign: 'center', transform: `scale(${chip * (1 + 0.03 * Math.sin(frame / 5))})`, opacity: chip}}>
        <ActionChip size={70}>DM “{p.keyword}”</ActionChip>
      </div>
      <Pop delay={at(d, 0.65)} style={{textAlign: 'center'}}>
        <Body style={{fontSize: 40, fontWeight: 600, color: B.muted}}>{p.slogan || 'Business ka dhindora, online!'}</Body>
      </Pop>
    </Col>
  );
};

/* Shown only if a plan names a template that does not exist (the validator should prevent this). */
const Unknown: T<{headline?: string}> = ({p}) => (
  <Col justify="center"><Words text={p.headline || '…'} size={80} align="center" /></Col>
);

/* eslint-disable @typescript-eslint/no-explicit-any */
export const TEMPLATES: Record<TemplateName, T<any>> = {
  hook: Hook, pain_list: PainList, chat: Chat, stat: Stat, before_after: BeforeAfter,
  solution: Solution, phone_screen: PhoneScreen, feature_grid: FeatureGrid, steps: Steps, cta: Cta,
};
export const UnknownTemplate = Unknown;

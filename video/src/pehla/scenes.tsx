import React from 'react';
import {Img, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {Count, Emoji, Pop, useIn} from '../components';
import {ActionChip, at, B, Body, clamp, Cursor, F, Headline, Kicker, Panel} from './brand';

type P = {d: number};

/* 1. HOOK ------------------------------------------------------------ */
export const Hook: React.FC<P> = ({d}) => {
  const frame = useCurrentFrame();
  const bulb = useIn(4, 9);
  const glow = 0.5 + 0.5 * Math.sin(frame / 6);
  return (
    <>
      <div style={{position: 'absolute', top: 330, left: 0, right: 0, display: 'flex', justifyContent: 'center'}}>
        <div style={{width: 330, height: 330, borderRadius: '50%', background: `radial-gradient(circle, rgba(190,242,100,${0.35 * glow}) 0%, transparent 70%)`,
          display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${bulb})`}}>
          <Emoji e="💡" size={200} />
        </div>
      </div>
      <Headline text="Aapke paas ek *zabardast* idea hai?" top={760} size={96} delay={8} align="center" />
      <Headline text="Par banayega *kaun?*" top={1110} size={110} delay={at(d, 0.55)} align="center" />
    </>
  );
};

/* 2. PROBLEM: quote + jargon ----------------------------------------- */
const JARGON = ['Microservices', 'Kubernetes', 'Tech stack', 'Sprint velocity', 'API gateway', 'Scalability'];

export const Quote: React.FC<P> = ({d}) => {
  const frame = useCurrentFrame();
  const scramble = frame < at(d, 0.42);
  const digits = scramble ? String(100000 + Math.floor(Math.abs(Math.sin(frame * 7.3)) * 899999)) : '?,??,???';
  return (
    <>
      <Kicker text="Problem 1" top={210} />
      <Headline text="Quote dekh ke *hosh* udd gaye" top={280} size={84} delay={4} />
      <Pop delay={10} from="up" dist={100} style={{position: 'absolute', top: 560, left: 90, right: 90}}>
        <Panel light style={{padding: '40px 44px'}}>
          <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 30, color: B.teal}}>Project quotation</div>
          {['App design', 'Development', 'Maintenance', '"Extra" charges'].map((r, i) => (
            <div key={r} style={{display: 'flex', justifyContent: 'space-between', fontFamily: F.body, fontSize: 32, color: B.ink, padding: '14px 0', borderBottom: '2px dashed #cfe7e1',
              opacity: interpolate(frame, [14 + i * 5, 22 + i * 5], [0, 1], clamp)}}>
              <span>{r}</span><span style={{color: '#64748b'}}>₹ ••••</span>
            </div>
          ))}
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginTop: 22}}>
            <span style={{fontFamily: F.head, fontWeight: 700, fontSize: 34, color: B.ink}}>Total</span>
            <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 70, color: '#dc2626'}}>₹{digits}</span>
          </div>
        </Panel>
      </Pop>
      <Pop delay={at(d, 0.4)} from="scale" style={{position: 'absolute', top: 470, right: 70}}>
        <Emoji e="😵" size={130} />
      </Pop>
      {JARGON.map((j, i) => {
        const s = at(d, 0.48) + i * 4;
        const p = useIn(s, 11);
        const x = [70, 520, 150, 600, 80, 470][i];
        const y = [1250, 1240, 1370, 1380, 1500, 1510][i];
        return (
          <div key={j} style={{position: 'absolute', left: x, top: y, opacity: p, transform: `scale(${p}) rotate(${(i % 2 ? 1 : -1) * 4}deg)`,
            fontFamily: F.head, fontWeight: 600, fontSize: 32, color: B.muted, border: `2px solid ${B.cardBorder}`, borderRadius: 30, padding: '10px 26px', background: 'rgba(240,253,250,0.05)'}}>
            {j}?
          </div>
        );
      })}
      <Body style={{position: 'absolute', top: 1650, left: 0, right: 0, textAlign: 'center', fontSize: 44, fontWeight: 600, opacity: useIn(at(d, 0.75))}}>
        …aur samajh kuch nahi aaya
      </Body>
    </>
  );
};

/* 3. PROBLEM: deadlines ---------------------------------------------- */
export const Deadline: React.FC<P> = ({d}) => {
  const frame = useCurrentFrame();
  const prog = interpolate(frame, [10, at(d, 0.3)], [0, 0.6], clamp);
  const msgs = ['Bas 2 din aur sir 🙏', 'Next week pakka', 'Thoda bug fix baaki hai…'];
  return (
    <>
      <Kicker text="Problem 2" top={210} />
      <Headline text="Deadline pe *deadline*" top={280} size={92} delay={4} />
      <Pop delay={8} style={{position: 'absolute', top: 520, left: 64, right: 64}}>
        <Panel style={{padding: '34px 40px'}}>
          <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: F.head, fontWeight: 600, fontSize: 30, color: B.mint}}>
            <span>Project progress</span><span style={{color: B.limePop}}>{Math.round(prog * 100)}%</span>
          </div>
          <div style={{height: 26, borderRadius: 13, background: 'rgba(240,253,250,0.1)', marginTop: 18}}>
            <div style={{height: '100%', width: `${prog * 100}%`, borderRadius: 13, background: B.bright}} />
          </div>
          <div style={{fontFamily: F.body, fontSize: 26, color: B.muted, marginTop: 14}}>Last update: 3 hafte pehle</div>
        </Panel>
      </Pop>
      {/* calendar with dates getting struck */}
      <Pop delay={at(d, 0.12)} style={{position: 'absolute', top: 800, left: 64, width: 440}}>
        <Panel light style={{padding: 26}}>
          <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 28, color: B.teal, marginBottom: 12}}>Launch date</div>
          {['5 March', '20 March', '2 April', '15 April'].map((dt, i) => {
            const strike = interpolate(frame, [at(d, 0.2) + i * 12, at(d, 0.2) + i * 12 + 8], [0, 1], clamp);
            return (
              <div key={dt} style={{position: 'relative', fontFamily: F.head, fontWeight: 600, fontSize: 36, color: i === 3 ? '#dc2626' : B.ink, padding: '8px 0'}}>
                {dt}
                <div style={{position: 'absolute', left: -6, top: '52%', height: 5, width: `${strike * 260}px`, background: '#dc2626', borderRadius: 3}} />
              </div>
            );
          })}
        </Panel>
      </Pop>
      {msgs.map((m, i) => (
        <Pop key={m} delay={at(d, 0.35) + i * 14} from="right" style={{position: 'absolute', top: 820 + i * 150, left: 540, right: 64}}>
          <div style={{background: '#1f3b38', borderRadius: '24px 24px 24px 6px', padding: '20px 26px', fontFamily: F.body, fontWeight: 500, fontSize: 32, color: B.mint}}>
            {m}
            <div style={{fontSize: 20, color: B.muted, textAlign: 'right'}}>Developer · {['Mon', 'Fri', 'Next Tue'][i]}</div>
          </div>
        </Pop>
      ))}
      <Pop delay={at(d, 0.7)} from="scale" style={{position: 'absolute', top: 1400, left: 0, right: 0, textAlign: 'center'}}>
        <Emoji e="⏳" size={150} style={{transform: `rotate(${Math.sin(frame / 5) * 12}deg)`}} />
      </Pop>
    </>
  );
};

/* 4. PROBLEM: manual work -------------------------------------------- */
export const Manual: React.FC<P> = ({d}) => {
  const frame = useCurrentFrame();
  const unread = Math.round(interpolate(frame, [at(d, 0.3), at(d, 0.7)], [3, 99], clamp));
  const rows = ['Lead: Rohit – follow-up?', 'Order #212 – payment?', 'Lead: Meera – call back', 'Invoice – bhejna hai', 'Report – Excel update'];
  return (
    <>
      <Kicker text="Problem 3" top={210} />
      <Headline text="Roz ka kaam, *sab haath se*" top={280} size={86} delay={4} />
      <Pop delay={8} style={{position: 'absolute', top: 560, left: 64, width: 620}}>
        <Panel light style={{padding: '22px 0', overflow: 'hidden'}}>
          <div style={{display: 'flex', gap: 12, padding: '0 26px 14px', fontFamily: F.head, fontWeight: 700, fontSize: 26, color: '#15803d'}}>
            <span>📊</span> leads_final_v3.xlsx
          </div>
          {rows.map((r, i) => (
            <div key={r} style={{display: 'flex', borderTop: '1px solid #d6e7e2', fontFamily: F.body, fontSize: 28, color: B.ink,
              opacity: interpolate(frame, [12 + i * 5, 18 + i * 5], [0, 1], clamp)}}>
              <span style={{width: 60, textAlign: 'center', color: '#94a3b8', borderRight: '1px solid #d6e7e2', padding: '12px 0'}}>{i + 1}</span>
              <span style={{padding: '12px 18px'}}>{r}</span>
            </div>
          ))}
        </Panel>
      </Pop>
      <Pop delay={at(d, 0.25)} from="right" style={{position: 'absolute', top: 640, right: 70}}>
        <div style={{position: 'relative', width: 230, height: 230, borderRadius: 50, background: '#25D366', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
          <Emoji e="💬" size={120} />
          <div style={{position: 'absolute', top: -24, right: -24, minWidth: 96, height: 96, borderRadius: 48, background: '#ef4444', color: 'white', fontFamily: F.head, fontWeight: 800, fontSize: 40,
            display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '0 14px', transform: `scale(${1 + 0.06 * Math.sin(frame / 3)})`}}>
            {unread >= 99 ? '99+' : unread}
          </div>
        </div>
      </Pop>
      <Pop delay={at(d, 0.55)} style={{position: 'absolute', top: 1260, left: 64, right: 64, display: 'flex', gap: 24}}>
        {[['⏰', 'Time gaya'], ['📉', 'Leads gayi']].map(([e, t]) => (
          <Panel key={t} border="rgba(248,113,113,0.5)" style={{flex: 1, padding: '26px 30px', display: 'flex', alignItems: 'center', gap: 20, background: 'rgba(248,113,113,0.08)'}}>
            <Emoji e={e} size={64} />
            <span style={{fontFamily: F.head, fontWeight: 700, fontSize: 40, color: B.mint}}>{t}</span>
          </Panel>
        ))}
      </Pop>
    </>
  );
};

/* 5. SOLUTION -------------------------------------------------------- */
const SERVICES: [string, string, string][] = [['📱', 'Mobile App', 'Android · iOS'], ['🌐', 'Web & SaaS', 'Website · Dashboard'], ['🤖', 'AI Automation', 'Bots · Workflows']];

export const Solution: React.FC<P> = ({d}) => {
  const frame = useCurrentFrame();
  const logo = useIn(4, 10);
  const beat = 1 + 0.035 * Math.max(0, Math.sin(frame / 4.5));
  return (
    <>
      <Kicker text="Solution" top={210} align="center" />
      <div style={{position: 'absolute', top: 300, left: 0, right: 0, display: 'flex', justifyContent: 'center', transform: `scale(${logo * beat})`, opacity: logo}}>
        <Img src={staticFile('brand/pehlaclick-logo-on-dark.png')} style={{width: 860, borderRadius: 40}} />
      </div>
      <Headline text="Idea se *launch* tak, ek team" top={680} size={78} delay={at(d, 0.25)} align="center" />
      <div style={{position: 'absolute', top: 920, left: 64, right: 64, display: 'flex', flexDirection: 'column', gap: 26}}>
        {SERVICES.map(([e, t, s], i) => (
          <Pop key={t} delay={at(d, 0.45) + i * 7} from="left" dist={120}>
            <Panel style={{padding: '30px 36px', display: 'flex', alignItems: 'center', gap: 30}}>
              <div style={{width: 110, height: 110, borderRadius: 28, background: 'rgba(20,184,166,0.16)', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                <Emoji e={e} size={66} />
              </div>
              <div>
                <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 50, color: B.mint}}>{t}</div>
                <div style={{fontFamily: F.body, fontWeight: 500, fontSize: 30, color: B.bright}}>{s}</div>
              </div>
            </Panel>
          </Pop>
        ))}
      </div>
    </>
  );
};

/* phone frame */
const Phone: React.FC<{w: number; h: number; children: React.ReactNode; style?: React.CSSProperties}> = ({w, h, children, style}) => (
  <div style={{width: w, height: h, borderRadius: 64, background: B.mint, border: '10px solid #0d1f1d', boxShadow: '0 40px 90px rgba(0,0,0,0.5)', overflow: 'hidden', position: 'relative', ...style}}>
    <div style={{position: 'absolute', top: 16, left: '50%', marginLeft: -60, width: 120, height: 34, borderRadius: 17, background: '#0d1f1d', zIndex: 2}} />
    <div style={{position: 'absolute', inset: '64px 0 0 0'}}>{children}</div>
  </div>
);

/* 6. MOBILE APP ------------------------------------------------------ */
export const MobileApp: React.FC<P> = ({d}) => {
  const frame = useCurrentFrame();
  const tapAt = at(d, 0.45);
  const tapped = frame >= tapAt;
  const cur = interpolate(frame, [tapAt - 20, tapAt], [0, 1], clamp);
  const live = useIn(at(d, 0.62));
  const items: [string, string, string][] = [['🍕', 'Farmhouse Pizza', '₹249'], ['🥤', 'Cold Coffee', '₹129'], ['🍔', 'Veg Burger', '₹149']];
  return (
    <>
      <Kicker text="Service 1" top={210} />
      <Headline text="*Mobile App* jo log roz kholein" top={280} size={78} delay={4} />
      <Pop delay={8} from="up" dist={140} style={{position: 'absolute', top: 540, left: 90}}>
        <Phone w={480} h={960}>
          <div style={{padding: '10px 30px'}}>
            <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 38, color: B.deep}}>Hello, Riya 👋</div>
            <div style={{fontFamily: F.body, fontSize: 24, color: '#5B6F6B'}}>Aaj kya order karein?</div>
            <div style={{display: 'flex', flexDirection: 'column', gap: 18, marginTop: 26}}>
              {items.map(([e, n, pr], i) => (
                <div key={n} style={{background: 'white', borderRadius: 22, padding: 18, display: 'flex', alignItems: 'center', gap: 18, boxShadow: '0 4px 14px rgba(15,118,110,0.1)'}}>
                  <div style={{width: 84, height: 84, borderRadius: 18, background: '#E3F1EC', display: 'flex', alignItems: 'center', justifyContent: 'center'}}><Emoji e={e} size={50} /></div>
                  <div style={{flex: 1}}>
                    <div style={{fontFamily: F.head, fontWeight: 600, fontSize: 26, color: B.ink}}>{n}</div>
                    <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 24, color: B.teal}}>{pr}</div>
                  </div>
                  <div style={{width: 54, height: 54, borderRadius: 16, background: tapped && i === 0 ? B.teal : '#E3F1EC', color: tapped && i === 0 ? 'white' : B.teal,
                    fontFamily: F.head, fontWeight: 700, fontSize: 32, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{tapped && i === 0 ? '✓' : '+'}</div>
                </div>
              ))}
            </div>
            <div style={{marginTop: 34, background: B.teal, borderRadius: 22, padding: '24px 0', textAlign: 'center', fontFamily: F.head, fontWeight: 700, fontSize: 30, color: 'white'}}>
              {tapped ? 'Cart · 1 item →' : 'Cart khali hai'}
            </div>
          </div>
        </Phone>
      </Pop>
      <Cursor size={110} style={{position: 'absolute', left: 90 + 400 + (1 - cur) * 200, top: 540 + 64 + 180 + 60 + (1 - cur) * 300, opacity: cur > 0 ? 1 : 0}} />
      <div style={{position: 'absolute', top: 640, left: 640, right: 60, display: 'flex', flexDirection: 'column', gap: 24}}>
        {[['🤖', 'Android'], ['🍎', 'iOS'], ['🎨', 'Design']].map(([e, t], i) => (
          <Pop key={t} delay={at(d, 0.2) + i * 6} from="right">
            <Panel style={{padding: '22px 26px', display: 'flex', alignItems: 'center', gap: 18}}>
              <Emoji e={e} size={48} /><span style={{fontFamily: F.head, fontWeight: 700, fontSize: 36, color: B.mint}}>{t}</span>
            </Panel>
          </Pop>
        ))}
      </div>
      <div style={{position: 'absolute', top: 1180, left: 620, right: 50, transform: `scale(${live})`, opacity: live}}>
        <Panel border={B.limePop} style={{padding: '26px 28px', background: 'rgba(190,242,100,0.08)'}}>
          <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 34, color: B.limePop}}>Live ✓</div>
          <div style={{fontFamily: F.body, fontSize: 28, color: B.mint}}>Play Store · App Store</div>
        </Panel>
      </div>
    </>
  );
};

/* 7. WEB & SAAS ------------------------------------------------------ */
export const WebSaas: React.FC<P> = ({d}) => {
  const frame = useCurrentFrame();
  const draw = interpolate(frame, [at(d, 0.2), at(d, 0.6)], [0, 1], clamp);
  const pts = [[0, 210], [90, 180], [180, 195], [270, 140], [360, 150], [450, 90], [540, 70], [630, 30]];
  const path = pts.map(([x, y], i) => `${i ? 'L' : 'M'}${x} ${y}`).join(' ');
  return (
    <>
      <Kicker text="Service 2" top={210} />
      <Headline text="*Web & SaaS* jo business chalaye" top={280} size={78} delay={4} />
      <Pop delay={8} from="up" dist={120} style={{position: 'absolute', top: 560, left: 50, right: 50}}>
        <Panel light style={{overflow: 'hidden', padding: 0}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 12, padding: '18px 24px', background: '#E3F1EC'}}>
            {['#f87171', '#fbbf24', '#4ade80'].map((c) => <div key={c} style={{width: 18, height: 18, borderRadius: 9, background: c}} />)}
            <div style={{flex: 1, marginLeft: 16, background: 'white', borderRadius: 12, padding: '8px 18px', fontFamily: F.body, fontSize: 24, color: '#5B6F6B'}}>app.yourbusiness.in/dashboard</div>
          </div>
          <div style={{padding: '30px 34px'}}>
            <div style={{display: 'flex', gap: 22}}>
              {[['Users', 2480, ''], ['Revenue', 184000, '₹'], ['Plans', 3, '']].map(([l, v, pre], i) => (
                <div key={l as string} style={{flex: 1, background: 'white', borderRadius: 18, padding: '18px 22px', border: '1px solid #D6E7E2'}}>
                  <div style={{fontFamily: F.body, fontSize: 22, color: '#5B6F6B'}}>{l}</div>
                  <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 40, color: B.deep}}>
                    {pre}<Count to={v as number} delay={14 + i * 4} dur={40} fmt={(n) => n.toLocaleString('en-IN')} />
                  </div>
                </div>
              ))}
            </div>
            <div style={{marginTop: 26, background: 'white', borderRadius: 18, padding: 22, border: '1px solid #D6E7E2'}}>
              <div style={{fontFamily: F.head, fontWeight: 600, fontSize: 24, color: B.ink, marginBottom: 10}}>Monthly growth</div>
              <svg width={880} height={240} viewBox="-10 0 660 240" preserveAspectRatio="none">
                <path d={path} fill="none" stroke={B.teal} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} />
              </svg>
            </div>
            <div style={{fontFamily: F.body, fontSize: 18, color: '#94a3b8', textAlign: 'right', marginTop: 8}}>Sample data</div>
          </div>
        </Panel>
      </Pop>
      <div style={{position: 'absolute', top: 1360, left: 64, right: 64, display: 'flex', flexWrap: 'wrap', gap: 18, justifyContent: 'center'}}>
        {['Fast website', 'Admin panel', 'Login & payments', 'Subscription plans'].map((t, i) => (
          <Pop key={t} delay={at(d, 0.45) + i * 6} from="scale">
            <div style={{fontFamily: F.head, fontWeight: 600, fontSize: 32, color: B.mint, border: `2px solid ${B.bright}`, borderRadius: 40, padding: '12px 28px', background: 'rgba(20,184,166,0.1)'}}>{t}</div>
          </Pop>
        ))}
      </div>
    </>
  );
};

/* 8. AI AUTOMATION --------------------------------------------------- */
const FLOW: [string, string, string][] = [['💬', 'Naya lead aaya', 'WhatsApp pe'], ['🤖', 'AI ne turant reply kiya', '24×7, apne aap'], ['📋', 'CRM update ho gaya', 'koi Excel nahi'], ['🔔', 'Follow-up set', 'kal 10 baje']];

export const AiAuto: React.FC<P> = ({d}) => {
  const frame = useCurrentFrame();
  const step = at(d, 0.13);
  const manual = interpolate(frame, [at(d, 0.7), at(d, 0.85)], [1, 0.12], clamp);
  return (
    <>
      <Kicker text="Service 3" top={210} />
      <Headline text="*AI Automation* jo kaam khud kare" top={280} size={78} delay={4} />
      <div style={{position: 'absolute', top: 560, left: 90, right: 90}}>
        {FLOW.map(([e, t, s], i) => {
          const start = 10 + i * step;
          const line = interpolate(frame, [start + 8, start + step], [0, 1], clamp);
          return (
            <div key={t}>
              <Pop delay={start} from="left" dist={80}>
                <Panel style={{padding: '24px 30px', display: 'flex', alignItems: 'center', gap: 26}} border={i === 1 ? B.bright : undefined}>
                  <div style={{width: 92, height: 92, borderRadius: 24, background: i === 1 ? 'rgba(20,184,166,0.25)' : 'rgba(240,253,250,0.08)', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                    <Emoji e={e} size={54} />
                  </div>
                  <div>
                    <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 38, color: B.mint}}>{t}</div>
                    <div style={{fontFamily: F.body, fontSize: 28, color: B.bright}}>{s}</div>
                  </div>
                </Panel>
              </Pop>
              {i < FLOW.length - 1 && (
                <div style={{marginLeft: 76, width: 6, height: 54, background: 'rgba(240,253,250,0.08)', borderRadius: 3}}>
                  <div style={{width: '100%', height: `${line * 100}%`, background: B.limePop, borderRadius: 3}} />
                </div>
              )}
            </div>
          );
        })}
      </div>
      <Pop delay={at(d, 0.66)} style={{position: 'absolute', top: 1450, left: 90, right: 90}}>
        <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: F.head, fontWeight: 600, fontSize: 32, color: B.mint}}>
          <span>Haath ka kaam</span><span style={{color: B.limePop}}>{manual < 0.2 ? 'apne aap ✓' : ''}</span>
        </div>
        <div style={{height: 24, borderRadius: 12, background: 'rgba(240,253,250,0.1)', marginTop: 14}}>
          <div style={{height: '100%', width: `${manual * 100}%`, borderRadius: 12, background: B.red}} />
        </div>
      </Pop>
    </>
  );
};

/* 9. PROCESS --------------------------------------------------------- */
const STEPS: [string, string][] = [['💡', 'Idea samjhein'], ['🎨', 'Design'], ['🛠️', 'Build'], ['🚀', 'Launch']];

export const Process: React.FC<P> = ({d}) => {
  const frame = useCurrentFrame();
  const fill = interpolate(frame, [at(d, 0.12), at(d, 0.65)], [0, 1], clamp);
  return (
    <>
      <Kicker text="Kaam ka tareeka" top={210} />
      <Headline text="Seedhi baat, *pakka kaam*" top={280} size={88} delay={4} />
      <div style={{position: 'absolute', top: 600, left: 150, width: 8, height: 840, background: 'rgba(240,253,250,0.1)', borderRadius: 4}}>
        <div style={{width: '100%', height: `${fill * 100}%`, background: B.bright, borderRadius: 4}} />
      </div>
      {STEPS.map(([e, t], i) => {
        const reached = fill >= i / (STEPS.length - 1) - 0.001;
        return (
          <Pop key={t} delay={at(d, 0.12) + i * at(d, 0.14)} from="right" style={{position: 'absolute', top: 560 + i * 260, left: 100, right: 64, display: 'flex', alignItems: 'center', gap: 40}}>
            <div style={{width: 108, height: 108, borderRadius: '50%', background: reached ? B.teal : '#123c38', border: `4px solid ${reached ? B.bright : B.cardBorder}`,
              display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
              <Emoji e={e} size={54} />
            </div>
            <div style={{flex: 1}}>
              <div style={{fontFamily: F.body, fontWeight: 600, fontSize: 26, color: B.bright}}>Step {i + 1}</div>
              <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 54, color: B.mint}}>{t}</div>
            </div>
            {reached && <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 52, color: B.limePop}}>✓</span>}
          </Pop>
        );
      })}
      <Pop delay={at(d, 0.75)} style={{position: 'absolute', top: 1620, left: 0, right: 0, textAlign: 'center'}}>
        <Body style={{fontSize: 40, fontWeight: 600}}>Clear quote · koi technical jhanjhat nahi</Body>
      </Pop>
    </>
  );
};

/* 10. WHO ------------------------------------------------------------ */
export const Who: React.FC<P> = ({d}) => {
  const frame = useCurrentFrame();
  const click = at(d, 0.55);
  const pulse = interpolate(frame, [click, click + 12], [0, 1], clamp);
  return (
    <>
      <Kicker text="Kiske liye?" top={210} align="center" />
      <div style={{position: 'absolute', top: 330, left: 64, right: 64, display: 'flex', flexDirection: 'column', gap: 26}}>
        {[['🚀', 'Startups'], ['🏪', 'Businesses'], ['🧑‍💼', 'Entrepreneurs']].map(([e, t], i) => (
          <Pop key={t} delay={6 + i * 8} from="scale">
            <Panel style={{padding: '34px 40px', display: 'flex', alignItems: 'center', gap: 34}}>
              <Emoji e={e} size={84} />
              <span style={{fontFamily: F.head, fontWeight: 700, fontSize: 60, color: B.mint}}>{t}</span>
            </Panel>
          </Pop>
        ))}
      </div>
      <Headline text="Pehla click *aapka,*" top={1060} size={92} delay={at(d, 0.4)} align="center" />
      <Headline text="baaki safar *hamara*" top={1180} size={92} delay={at(d, 0.5)} align="center" />
      <div style={{position: 'absolute', top: 1420, left: 0, right: 0, display: 'flex', justifyContent: 'center'}}>
        <div style={{position: 'relative'}}>
          <div style={{position: 'absolute', left: -60, top: -60, width: 160, height: 160, borderRadius: '50%', border: `5px solid ${B.limePop}`,
            opacity: pulse > 0 ? 1 - pulse : 0, transform: `scale(${0.3 + pulse})`}} />
          <Cursor size={120} style={{transform: `scale(${pulse > 0 && pulse < 0.4 ? 0.85 : 1})`, opacity: useIn(at(d, 0.4))}} />
        </div>
      </div>
    </>
  );
};

/* 11. CTA ------------------------------------------------------------ */
export const Cta: React.FC<P> = ({d}) => {
  const frame = useCurrentFrame();
  const tile = useIn(at(d, 0.15), 10);
  const chip = useIn(at(d, 0.45), 9);
  return (
    <>
      <Headline text="Aapka idea, *hamari zimmedari.*" top={260} size={86} delay={0} align="center" />
      <div style={{position: 'absolute', top: 560, left: 540 - 270, width: 540, height: 540}}>
        {[0, 1, 2].map((k) => {
          const p = ((frame / 40 + k / 3) % 1);
          return <div key={k} style={{position: 'absolute', inset: 0, borderRadius: '50%', border: `4px solid rgba(190,242,100,${0.5 * (1 - p) * tile})`, transform: `scale(${0.5 + p * 0.5})`}} />;
        })}
        <Img src={staticFile('brand/pehlaclick-profile-tile-512.png')} style={{position: 'absolute', left: 120, top: 120, width: 300, height: 300, borderRadius: 64,
          transform: `scale(${tile})`, boxShadow: '0 30px 80px rgba(0,0,0,0.45)'}} />
      </div>
      <Pop delay={at(d, 0.3)} style={{position: 'absolute', top: 1140, left: 0, right: 0, textAlign: 'center'}}>
        <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 76, color: B.mint}}>@pehlaclick</div>
        <div style={{fontFamily: F.body, fontWeight: 500, fontSize: 32, color: B.bright}}>Mobile App · Web & SaaS · AI Automation</div>
      </Pop>
      <div style={{position: 'absolute', top: 1380, left: 0, right: 0, textAlign: 'center', transform: `scale(${chip * (1 + 0.03 * Math.sin(frame / 5))})`, opacity: chip}}>
        <ActionChip size={70}>DM “DHINDORA”</ActionChip>
      </div>
      <Pop delay={at(d, 0.65)} style={{position: 'absolute', top: 1620, left: 0, right: 0, textAlign: 'center'}}>
        <Body style={{fontSize: 40, fontWeight: 600, color: B.muted}}>Business ka dhindora, online!</Body>
      </Pop>
    </>
  );
};

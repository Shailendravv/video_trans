import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {C, CAPS, FONT, glow, tint, useTheme} from '../theme';
import {Card, Count, Emoji, Logo, MonoLabel, Phone, Pop, Slant, SolutionTitle, Typed, useIn} from '../components';
import type {SceneProps} from './Problems';
import {useContent} from '../content';

const at = (d: number, f: number) => Math.round(d * f);
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/* ---------------- EK SYSTEM ---------------- */
const ROLES: [string, string][] = [['🧑', 'Patient'], ['🩺', 'Doctor'], ['🖥️', 'Reception'], ['👑', 'Owner']];

export const EkSystem: React.FC<SceneProps> = ({d}) => {
  const frame = useCurrentFrame();
  const k = useContent().system;
  const t = useIn(0);
  const hub = useIn(at(d, 0.55));
  return (
    <>
      <div style={{position: 'absolute', top: 220, left: 0, transform: `translateX(${(1 - t) * -600}px)`}}>
        <Slant bg={`linear-gradient(90deg, ${C.orangeDeep}, ${C.orange})`} color={C.onAccent} skew={34} style={{fontFamily: FONT.display, fontSize: 112, lineHeight: 1, padding: '12px 70px 8px 60px'}}>
          {k.title}
        </Slant>
      </div>
      <Pop delay={at(d, 0.2)} style={{position: 'absolute', top: 380, left: 70, fontFamily: FONT.display, fontSize: 52, color: C.white, ...CAPS}}>
        {k.sub[0]}<span style={{color: C.orange}}>{k.sub[1]}</span>
      </Pop>
      <div style={{position: 'absolute', top: 500, left: 60, width: 960, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 22}}>
        {ROLES.map(([e, name], i) => (
          <Pop key={name} delay={at(d, 0.3) + i * 6} from="scale">
            <Card style={{height: 290, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 20,
              boxShadow: frame > at(d, 0.55) ? `0 0 ${20 + Math.sin(frame / 6 + i) * 10}px ${glow(0.25)}` : undefined}}>
              <Emoji e={e} size={110} />
              <span style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 42, color: C.white}}>{name}</span>
            </Card>
          </Pop>
        ))}
      </div>
      <div style={{position: 'absolute', top: 500 + 290 + 11 - 75, left: 540 - 75, width: 150, height: 150, borderRadius: '50%', background: C.surface,
        border: `4px solid ${C.orange}`, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${hub}) rotate(${(1 - hub) * -90}deg)`,
        boxShadow: `0 0 40px ${glow(0.5)}`}}>
        <Logo size={92} />
      </div>
      <Pop delay={at(d, 0.7)} style={{position: 'absolute', top: 1170, left: 0, right: 0, textAlign: 'center'}}>
        <Slant bg={glow(0.14)} color={C.orange} style={{fontFamily: FONT.mono, fontWeight: 700, fontSize: 28, letterSpacing: 3, padding: '12px 40px', border: `2px solid ${C.orange}`}}>
          {k.pill}
        </Slant>
      </Pop>
    </>
  );
};

/* ---------------- PATIENT ---------------- */
export const PatientScene: React.FC<SceneProps> = ({d}) => {
  const frame = useCurrentFrame();
  const k = useContent().patient;
  const pick = at(d, 0.22);
  const booked = useIn(at(d, 0.32));
  const queueIn = at(d, 0.42);
  const T = k.token, S = k.startServing;
  const cur = Math.min(T - 1, S + Math.floor(Math.max(0, frame - queueIn - 20) / (at(d, 0.5) / (T - S))));
  const ringP = interpolate(cur, [S, T], [0.55, 1]);
  const mins = (T - cur) * k.minsPerToken;
  const slots = k.slots;
  const taken = new Set(k.taken);
  return (
    <>
      <SolutionTitle icon="🧑" title={k.title} sub={k.sub} />
      <Pop delay={6} from="up" dist={140} style={{position: 'absolute', top: 400, left: 40}}>
        <Phone light w={470} h={880}>
          <div style={{padding: '0 30px'}}>
            <div style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 30, color: '#111', marginTop: 8}}>{k.heading}</div>
            <div style={{marginTop: 20, background: 'white', borderRadius: 18, padding: 18, display: 'flex', gap: 16, alignItems: 'center', boxShadow: '0 2px 8px rgba(0,0,0,0.06)'}}>
              <Emoji e={k.doctorEmoji} size={54} />
              <div>
                <div style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 26, color: '#111'}}>{k.doctor}</div>
                <div style={{fontFamily: FONT.body, fontSize: 19, color: '#777'}}>{k.speciality}</div>
              </div>
            </div>
            <div style={{display: 'flex', gap: 12, marginTop: 24}}>
              {k.days.map((x, i) => (
                <div key={x} style={{flex: 1, textAlign: 'center', padding: '12px 0', borderRadius: 14, fontFamily: FONT.body, fontWeight: 600, fontSize: 20,
                  background: i === 1 ? C.green : '#e9e9ee', color: i === 1 ? 'white' : '#444'}}>{x}</div>
              ))}
            </div>
            <div style={{display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 12, marginTop: 22}}>
              {slots.map((s) => {
                const sel = s === k.pick && frame >= pick;
                return (
                  <div key={s} style={{textAlign: 'center', padding: '14px 0', borderRadius: 12, fontFamily: FONT.body, fontWeight: 600, fontSize: 21,
                    background: sel ? C.green : taken.has(s) ? '#dcdce2' : 'white', color: sel ? 'white' : taken.has(s) ? '#aaa' : '#222',
                    transform: sel ? `scale(${1 + 0.08 * Math.max(0, 1 - (frame - pick) / 8)})` : undefined, border: '1px solid #e2e2e8'}}>{s}</div>
                );
              })}
            </div>
            <div style={{marginTop: 40, background: C.green, borderRadius: 18, padding: '22px 0', textAlign: 'center', fontFamily: FONT.body, fontWeight: 700, fontSize: 28, color: 'white',
              opacity: booked, transform: `scale(${0.8 + 0.2 * booked})`}}>
              Booked · Token #{T}
            </div>
          </div>
        </Phone>
      </Pop>
      <Pop delay={queueIn} from="right" dist={200} style={{position: 'absolute', top: 460, left: 560}}>
        <Phone w={470} h={820}>
          <MonoLabel style={{textAlign: 'center', marginTop: 20, fontSize: 22, letterSpacing: 4}}>Live queue</MonoLabel>
          <div style={{position: 'relative', width: 320, height: 320, margin: '40px auto 0'}}>
            <svg width={320} height={320} style={{position: 'absolute', transform: 'rotate(-90deg)'}}>
              <circle cx={160} cy={160} r={140} style={{stroke: C.track}} strokeWidth={14} fill="none" />
              <circle cx={160} cy={160} r={140} stroke={C.green} strokeWidth={14} fill="none" strokeLinecap="round"
                strokeDasharray={2 * Math.PI * 140} strokeDashoffset={2 * Math.PI * 140 * (1 - ringP)} />
            </svg>
            <div style={{position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}}>
              <MonoLabel style={{fontSize: 17}}>Aapka token</MonoLabel>
              <div style={{fontFamily: FONT.display, fontSize: 100, color: C.orange}}>#{T}</div>
            </div>
          </div>
          <Card style={{margin: '50px 30px 0', padding: '22px 24px', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end'}}>
            <div>
              <MonoLabel style={{fontSize: 16}}>Abhi chal raha</MonoLabel>
              <div style={{fontFamily: FONT.display, fontSize: 44, color: C.white}}>#{cur}</div>
            </div>
            <div style={{fontFamily: FONT.body, fontWeight: 800, fontSize: 38, color: C.green}}>~{mins} min</div>
          </Card>
        </Phone>
      </Pop>
      <Typed text={k.hand} delay={at(d, 0.65)} style={{position: 'absolute', top: 1380, left: 60, right: 60, textAlign: 'center', fontSize: 58, color: C.white}} />
      <Pop delay={at(d, 0.8)} from="scale" style={{position: 'absolute', top: 1480, left: 0, right: 0, textAlign: 'center'}}>
        <Emoji e={k.trip[0]} size={100} /> <Emoji e="➡️" size={60} style={{margin: '0 20px'}} /> <Emoji e={k.trip[1]} size={100} />
      </Pop>
    </>
  );
};

/* ---------------- DOCTOR ---------------- */
export const DoctorScene: React.FC<SceneProps> = ({d}) => {
  const frame = useCurrentFrame();
  const k = useContent().doctor;
  const rx = useIn(at(d, 0.45), 12);
  const sent = at(d, 0.78);
  return (
    <>
      <SolutionTitle icon="🩺" title={k.title} sub={k.sub} />
      <Pop delay={6} from="up" dist={140} style={{position: 'absolute', top: 400, left: 40}}>
        <Phone w={470} h={900}>
          <div style={{padding: '0 30px'}}>
            <div style={{display: 'flex', gap: 18, alignItems: 'center', marginTop: 10}}>
              <div style={{width: 76, height: 76, borderRadius: '50%', background: C.surface2, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><Emoji e={k.emoji} size={48} /></div>
              <div>
                <div style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 30, color: C.white}}>{k.name}</div>
                <MonoLabel style={{fontSize: 16}}>{k.meta}</MonoLabel>
              </div>
            </div>
            <div style={{display: 'flex', gap: 10, marginTop: 20}}>
              {k.tags.map(([t, c], i) => (
                <Pop key={t} delay={14 + i * 4} from="scale">
                  <div style={{fontFamily: FONT.body, fontWeight: 600, fontSize: 18, color: c, background: tint(c, 14), padding: '6px 14px', borderRadius: 10}}>{t}</div>
                </Pop>
              ))}
            </div>
            <MonoLabel style={{marginTop: 34, fontSize: 17}}>Visit history</MonoLabel>
            {k.history.map(([date, title, sub], i) => (
              <Pop key={date} delay={at(d, 0.12) + i * 7} from="left" style={{display: 'flex', gap: 18, marginTop: 18}}>
                <div style={{width: 14, height: 14, borderRadius: '50%', background: C.white, marginTop: 30}} />
                <Card style={{flex: 1, padding: '14px 20px', background: C.surface2}}>
                  <div style={{fontFamily: FONT.mono, fontSize: 16, color: C.orange}}>{date}</div>
                  <div style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 26, color: C.white}}>{title}</div>
                  <div style={{fontFamily: FONT.body, fontSize: 18, color: C.muted}}>{sub}</div>
                </Card>
              </Pop>
            ))}
          </div>
        </Phone>
      </Pop>
      <div style={{position: 'absolute', top: 560, left: 560, width: 460, transform: `translateX(${(1 - rx) * 500}px) rotate(${3 * rx}deg)`, opacity: rx}}>
        <div style={{background: 'white', borderRadius: 14, overflow: 'hidden', boxShadow: '0 40px 80px rgba(0,0,0,0.6)'}}>
          <div style={{background: C.orange, padding: '22px 28px'}}>
            <div style={{fontFamily: FONT.body, fontWeight: 800, fontSize: 32, color: 'white'}}>{k.clinic}</div>
            <div style={{fontFamily: FONT.mono, fontSize: 15, color: '#ffffffcc', letterSpacing: 2, ...CAPS}}>{k.doctorLine}</div>
          </div>
          <div style={{padding: '22px 28px 30px'}}>
            <div style={{fontFamily: FONT.display, fontSize: 54, color: C.orange}}>Rx</div>
            {k.rx.map((l, i) => (
              <div key={l} style={{fontFamily: FONT.body, fontWeight: 500, fontSize: 23, color: '#222', padding: '12px 0', borderBottom: '1px solid #eee',
                opacity: interpolate(frame,[at(d, 0.5) + i * 6, at(d, 0.5) + i * 6 + 6], [0, 1], clamp)}}>{l}</div>
            ))}
            <div style={{fontFamily: FONT.hand, fontWeight: 700, fontSize: 52, color: C.ink, textAlign: 'right', marginTop: 40}}>{k.sign}</div>
          </div>
        </div>
      </div>
      <Pop delay={sent} from="up" style={{position: 'absolute', top: 1380, left: 560, width: 460}}>
        <Card border={C.green} style={{padding: '20px 24px', display: 'flex', alignItems: 'center', gap: 16, background: 'rgba(34,197,94,0.08)'}}>
          <Emoji e="📲" size={46} />
          <div>
            <div style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 28, color: C.white}}>{k.sentTitle}</div>
            <div style={{fontFamily: FONT.mono, fontSize: 17, letterSpacing: 2, color: C.green, ...CAPS}}>{k.sentSub}</div>
          </div>
        </Card>
      </Pop>
    </>
  );
};

/* ---------------- RECEPTION ---------------- */
const STATUS_C: Record<string, string> = {'In cabin': C.green, Waiting: C.orange, 'On the way': C.muted};

export const ReceptionScene: React.FC<SceneProps> = ({d}) => {
  const frame = useCurrentFrame();
  const k = useContent().reception;
  const walk = useIn(at(d, 0.35));
  const paid = useIn(at(d, 0.5));
  const callsStart = at(d, 0.62);
  const bar = interpolate(frame, [callsStart, callsStart + 40], [1, 0.25], clamp);
  return (
    <>
      <SolutionTitle icon="🖥️" title={k.title} sub={k.sub} />
      <Pop delay={6} from="up" dist={120} style={{position: 'absolute', top: 420, left: 50, width: 980}}>
        <div style={{background: C.surface, border: `8px solid ${C.frame}`, borderRadius: 26, padding: '30px 34px', height: 760}}>
          <div style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 38, color: C.white}}>{k.heading}</div>
          <MonoLabel style={{fontSize: 17, marginTop: 4}}>{k.meta}</MonoLabel>
          <div style={{marginTop: 24}}>
            {k.queue.map(([n, name, st], i) => (
              <Pop key={n} delay={12 + i * 4} from="left" style={{display: 'flex', alignItems: 'center', background: C.surface2, borderRadius: 12, padding: '18px 24px', marginBottom: 12}}>
                <span style={{fontFamily: FONT.display, fontSize: 28, color: C.orange, width: 90}}>{n}</span>
                <span style={{fontFamily: FONT.body, fontWeight: 600, fontSize: 30, color: C.white, flex: 1}}>{name}</span>
                <span style={{fontFamily: FONT.mono, fontWeight: 700, fontSize: 16, letterSpacing: 2, color: STATUS_C[st], background: tint(STATUS_C[st]), ...CAPS, padding: '6px 14px', borderRadius: 8}}>{st}</span>
              </Pop>
            ))}
            <div style={{display: 'flex', alignItems: 'center', borderRadius: 12, padding: '18px 24px', border: `2px solid ${C.green}`, background: 'rgba(34,197,94,0.08)',
              opacity: walk, transform: `translateY(${(1 - walk) * 30}px)`}}>
              <span style={{fontFamily: FONT.display, fontSize: 28, color: C.green, width: 90}}>{k.walkIn[0]}</span>
              <span style={{fontFamily: FONT.body, fontWeight: 600, fontSize: 30, color: C.white, flex: 1}}>{k.walkIn[1]}</span>
              <span style={{fontFamily: FONT.mono, fontWeight: 700, fontSize: 16, letterSpacing: 2, color: C.green, ...CAPS}}>+ added</span>
            </div>
          </div>
        </div>
        <div style={{width: 40, height: 60, background: C.frame, margin: '0 auto'}} />
        <div style={{width: 260, height: 14, background: C.frame, margin: '0 auto', borderRadius: 7}} />
      </Pop>
      <div style={{position: 'absolute', top: 1110, right: 70, transform: `scale(${paid})`, opacity: paid}}>
        <Card border={C.green} style={{padding: '18px 28px', display: 'flex', alignItems: 'center', gap: 16, background: '#0f1a12'}}>
          <Emoji e="💳" size={42} />
          <span style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 32, color: C.white}}>{k.paid}</span>
        </Card>
      </div>
      <Pop delay={callsStart} style={{position: 'absolute', top: 1400, left: 80, width: 640}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 16}}>
          <Emoji e="☎️" size={50} />
          <span style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 32, color: C.white}}>{k.callsLabel}</span>
        </div>
        <div style={{marginTop: 16, height: 16, borderRadius: 8, background: C.track}}>
          <div style={{height: '100%', width: `${bar * 100}%`, borderRadius: 8, background: C.green}} />
        </div>
      </Pop>
      <Typed text={k.hand} delay={callsStart + 20} style={{position: 'absolute', top: 1500, right: 80, fontSize: 62, color: C.orange, transform: 'rotate(-4deg)'}} />
    </>
  );
};

/* ---------------- REMINDERS ---------------- */
export const RemindersScene: React.FC<SceneProps> = ({d}) => {
  const frame = useCurrentFrame();
  const k = useContent().reminders;
  const alarm = useIn(at(d, 0.15));
  const msg = (delay: number, tag: string, body: React.ReactNode, time: string) => (
    <Pop delay={delay} from="up" style={{margin: '22px 26px 0 26px', width: '82%'}}>
      <div style={{background: 'white', borderRadius: '0 18px 18px 18px', padding: '18px 22px', boxShadow: '0 2px 6px rgba(0,0,0,0.08)', position: 'relative'}}>
        <div style={{position: 'absolute', top: -14, right: 10, background: tint(C.orange, 22), color: C.orangeDeep, ...CAPS, fontFamily: FONT.mono, fontWeight: 700, fontSize: 13, letterSpacing: 1.5, padding: '4px 10px', borderRadius: 6}}>{tag}</div>
        <div style={{fontFamily: FONT.body, fontSize: 24, color: '#111', lineHeight: 1.35}}>{body}</div>
        <div style={{fontFamily: FONT.body, fontSize: 16, color: '#53bdeb', textAlign: 'right', marginTop: 6}}>{time} ✓✓</div>
      </div>
    </Pop>
  );
  return (
    <>
      <SolutionTitle icon="🔔" title={k.title} sub={k.sub} />
      <Pop delay={6} from="up" dist={140} style={{position: 'absolute', top: 400, left: 250}}>
        <Phone light w={580} h={1000} style={{background: '#efeae2'}}>
          <div style={{background: '#128c4a', margin: '-10px 0 0', padding: '20px 26px', display: 'flex', alignItems: 'center', gap: 18}}>
            <div style={{width: 64, height: 64, borderRadius: '50%', background: 'white', display: 'flex', alignItems: 'center', justifyContent: 'center'}}><Emoji e="🏥" size={38} /></div>
            <div>
              <div style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 30, color: 'white'}}>{k.clinic}</div>
              <div style={{fontFamily: FONT.body, fontSize: 17, color: '#d4f5e0'}}>Business account</div>
            </div>
          </div>
          {msg(at(d, 0.12), k.m1.tag, <><b>{k.m1.head}</b><br />{k.m1.body}</>, k.m1.time)}
          {msg(at(d, 0.5), k.m2.tag, <><b>{k.m2.head}</b><br />{k.m2.body}</>, k.m2.time)}
        </Phone>
      </Pop>
      <div style={{position: 'absolute', top: 1260, left: 70, transform: `scale(${alarm}) rotate(${Math.sin(frame * 1.2) * 12}deg)`}}>
        <Emoji e="⏰" size={120} />
      </div>
    </>
  );
};

/* ---------------- OWNER ---------------- */
const BAR_COLORS = [C.orange, C.white, C.green];

export const OwnerScene: React.FC<SceneProps> = ({d}) => {
  const frame = useCurrentFrame();
  const k = useContent().owner;
  const barsAt = at(d, 0.45);
  const inr = (n: number) => '₹' + n.toLocaleString('en-IN');
  return (
    <>
      <SolutionTitle icon="👑" title={k.title} sub={k.sub} />
      <Pop delay={8} from="up" style={{position: 'absolute', top: 400, left: 56, width: 470}}>
        <Card border={C.cardBorder} style={{padding: '28px 30px', height: 220}}>
          <MonoLabel>{k.patientsLabel}</MonoLabel>
          <div style={{fontFamily: FONT.display, fontSize: 110, color: C.orange, lineHeight: 1.2}}><Count to={k.patients} delay={10} dur={at(d, 0.3)} /></div>
        </Card>
      </Pop>
      <Pop delay={at(d, 0.22)} from="up" style={{position: 'absolute', top: 400, left: 552, width: 472}}>
        <Card border="#1f3a2a" style={{padding: '28px 30px', height: 220}}>
          <MonoLabel>{k.earningsLabel}</MonoLabel>
          <div style={{fontFamily: FONT.display, fontSize: 80, color: C.green, lineHeight: 1.6}}><Count to={k.earnings} delay={at(d, 0.22)} dur={at(d, 0.3)} fmt={inr} /></div>
        </Card>
      </Pop>
      <Pop delay={barsAt - 6} from="up" style={{position: 'absolute', top: 660, left: 56, width: 968}}>
        <Card style={{padding: '30px 34px'}}>
          <MonoLabel>{k.barsLabel}</MonoLabel>
          {k.doctors.map(([name, n], i) => {
            const c = BAR_COLORS[i % BAR_COLORS.length];
            const w = interpolate(frame, [barsAt + i * 5, barsAt + i * 5 + 25], [0, n / k.barMax], clamp);
            return (
              <div key={name} style={{marginTop: 30}}>
                <div style={{fontFamily: FONT.body, fontWeight: 600, fontSize: 30, color: C.white}}>{name}</div>
                <div style={{display: 'flex', alignItems: 'center', gap: 24, marginTop: 12}}>
                  <div style={{flex: 1, height: 26, borderRadius: 13, background: C.track}}>
                    <div style={{width: `${w * 100}%`, height: '100%', borderRadius: 13, background: c}} />
                  </div>
                  <span style={{fontFamily: FONT.display, fontSize: 30, color: C.white, width: 50}}>{Math.round(w * k.barMax)}</span>
                </div>
              </div>
            );
          })}
          <div style={{fontFamily: FONT.mono, fontSize: 14, color: '#55555c', textAlign: 'right', marginTop: 20, letterSpacing: 2, ...CAPS}}>Sample data</div>
        </Card>
      </Pop>
    </>
  );
};

/* ---------------- DATA SAFE ---------------- */
export const SecurityScene: React.FC<SceneProps> = ({d}) => {
  const frame = useCurrentFrame();
  const k = useContent().security;
  const shield = useIn(6, 10);
  const backup = useIn(at(d, 0.5));
  return (
    <>
      <SolutionTitle icon="🔒" title={k.title} sub={k.sub} />
      <div style={{position: 'absolute', top: 420, left: 540 - 300, width: 600, height: 600}}>
        {[0, 1, 2].map((k) => {
          const p = ((frame / 50 + k / 3) % 1);
          return <div key={k} style={{position: 'absolute', inset: 0, borderRadius: '50%', border: `2px solid ${glow(0.45 * (1 - p))}`, transform: `scale(${0.35 + p * 0.65})`}} />;
        })}
        <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${shield})`}}>
          <Emoji e="🛡️" size={230} />
        </div>
      </div>
      <div style={{position: 'absolute', top: 1060, left: 60, right: 60, display: 'flex', gap: 26}}>
        {k.units.map((n, i) => (
          <Pop key={n} delay={at(d, 0.15) + i * 7} from="scale" style={{flex: 1}}>
            <Card border={C.muted} style={{height: 200, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 16}}>
              <Emoji e="🔐" size={70} />
              <span style={{fontFamily: FONT.body, fontWeight: 600, fontSize: 30, color: C.white}}>{n}</span>
            </Card>
          </Pop>
        ))}
      </div>
      <div style={{position: 'absolute', top: 1300, left: 80, right: 80, opacity: backup, transform: `translateY(${(1 - backup) * 40}px)`}}>
        <Card border={C.green} style={{padding: '22px 28px', display: 'flex', alignItems: 'center', gap: 20}}>
          <Emoji e="☁️" size={56} />
          <div>
            <div style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 32, color: C.white}}>{k.backupTitle}</div>
            <div style={{fontFamily: FONT.mono, fontSize: 18, letterSpacing: 2, color: C.green, ...CAPS}}>{k.backupSub}</div>
          </div>
        </Card>
      </div>
      <Typed text={k.hand} delay={at(d, 0.66)} style={{position: 'absolute', top: 1500, left: 0, right: 0, textAlign: 'center', fontSize: 66, color: C.orange}} />
    </>
  );
};

/* ---------------- CTA ---------------- */
export const CtaScene: React.FC<SceneProps> = ({d}) => {
  const frame = useCurrentFrame();
  const theme = useTheme();
  const k = useContent().cta;
  const logo = useIn(at(d, 0.2), 10);
  return (
    <>
      <Pop delay={0} style={{position: 'absolute', top: 340, left: 0, right: 0, textAlign: 'center', fontFamily: FONT.body, fontWeight: 700, fontSize: 72, color: C.white}}>
        {k.line1}
      </Pop>
      <Pop delay={8} style={{position: 'absolute', top: 440, left: 0, right: 0, textAlign: 'center', fontFamily: FONT.body, fontWeight: 700, fontSize: 72, color: C.orange}}>
        {k.line2}
      </Pop>
      <div style={{position: 'absolute', top: 600, left: 540 - 260, width: 520, height: 520}}>
        {[0, 1, 2].map((k) => {
          const p = ((frame / 45 + k / 3) % 1);
          return <div key={k} style={{position: 'absolute', inset: 0, borderRadius: '50%', border: `2px solid ${glow(0.5 * (1 - p) * logo)}`, transform: `scale(${0.45 + p * 0.55})`}} />;
        })}
        <div style={{position: 'absolute', left: 140, top: 140, width: 240, height: 240, borderRadius: 48, background: C.card, border: `4px solid ${C.orange}`,
          display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${logo})`, boxShadow: `0 0 60px ${glow(0.35)}`}}>
          <Logo size={170} />
        </div>
      </div>
      <Pop delay={at(d, 0.3)} style={{position: 'absolute', top: 1150, left: 0, right: 0, textAlign: 'center'}}>
        <div style={{fontFamily: FONT.body, fontWeight: 800, fontSize: 64, color: C.white}}>{theme.handle}</div>
        <div style={{fontFamily: FONT.mono, fontWeight: 700, fontSize: 22, letterSpacing: 3, color: C.orange, marginTop: 8, ...CAPS}}>{theme.tagline}</div>
      </Pop>
      <Pop delay={at(d, 0.45)} from="scale" style={{position: 'absolute', top: 1360, left: 0, right: 0, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 24}}>
        <Emoji e="📩" size={86} />
        <Slant bg={`linear-gradient(90deg, ${C.ctaDeep}, ${C.cta})`} color={C.onCta} skew={30} style={{fontFamily: FONT.display, fontSize: 76, padding: '10px 54px 6px'}}>
          {k.dm}
        </Slant>
      </Pop>
      <Typed text={k.follow} delay={at(d, 0.62)} style={{position: 'absolute', top: 1550, left: 0, right: 0, textAlign: 'center', fontSize: 96, color: C.white, transform: 'rotate(-4deg)'}} />
    </>
  );
};

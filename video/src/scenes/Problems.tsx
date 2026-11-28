import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {C, CAPS, FONT} from '../theme';
import {Card, Emoji, MonoLabel, Phone, Pop, ProblemTitle, Slant, Tape, Typed, useIn} from '../components';
import {Hl, useContent} from '../content';

const hhmm = (m: number) => `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`;

export type SceneProps = {d: number};
const at = (d: number, f: number) => Math.round(d * f);

/* ---------------- HOOK ---------------- */
export const Hook: React.FC<SceneProps> = ({d}) => {
  const frame = useCurrentFrame();
  const k = useContent().hook;
  const title = useIn(4);
  const bob = Math.sin(frame / 8) * 8;
  return (
    <>
      <Pop delay={0} style={{position: 'absolute', top: 470, left: 0, right: 0, display: 'flex', justifyContent: 'center'}}>
        <div style={{fontFamily: FONT.mono, fontWeight: 700, fontSize: 24, letterSpacing: 3, color: C.white, background: 'rgba(255,255,255,0.06)', padding: '10px 22px', borderRadius: 8, ...CAPS}}>
          <Hl text={k.kicker.replace(' · ', ' *·* ')} />
        </div>
      </Pop>
      <div style={{position: 'absolute', top: 560, left: 0, right: 0, textAlign: 'center', transform: `scale(${0.7 + 0.3 * title})`, opacity: title}}>
        <Slant bg={`linear-gradient(90deg, ${C.orangeDeep}, ${C.orange})`} color={C.onAccent} skew={34} style={{fontFamily: FONT.display, fontSize: 104, lineHeight: 1, padding: '10px 64px 6px'}}>
          {k.title1}
        </Slant>
        <div style={{fontFamily: FONT.display, fontSize: 92, color: C.white, marginTop: 22, ...CAPS}}>{k.title2}</div>
      </div>
      <Pop delay={14} from="scale" style={{position: 'absolute', top: 960, left: 0, right: 0, textAlign: 'center', transform: `translateY(${bob}px)`}}>
        <Emoji e={k.emoji} size={230} />
      </Pop>
      <Pop delay={at(d, 0.42)} style={{position: 'absolute', top: 1340, left: 80, right: 80, textAlign: 'center'}}>
        <div style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 50, color: C.white, lineHeight: 1.25}}>
          <Hl text={k.question} />
        </div>
        <div style={{marginTop: 24, display: 'flex', gap: 40, justifyContent: 'center'}}>
          <Emoji e={k.qEmojis[0]} size={84} />
          <Emoji e={k.qEmojis[1]} size={84} />
        </div>
      </Pop>
    </>
  );
};

/* ---------------- PROBLEM 1: PHONE CALLS ---------------- */
export const PhoneCalls: React.FC<SceneProps> = ({d}) => {
  const frame = useCurrentFrame();
  const missedAt = at(d, 0.5);
  const missed = frame >= missedAt;
  const ring = (k: number) => ((frame + k * 15) % 45) / 45;
  const shake = missed ? 0 : Math.sin(frame * 1.6) * 3;
  const k = useContent().calls;
  const notes = k.missed.map((name, i) => ({name, t: 0.3 + i * 0.12}));
  return (
    <>
      <ProblemTitle tag={k.tag} l1={k.l1} l2={k.l2} num="01" />
      <Pop delay={10} from="left" dist={120} style={{position: 'absolute', top: 620, left: 64, transform: `rotate(${shake * 0.3}deg)`}}>
        <Phone w={380} h={740}>
          <div style={{textAlign: 'center', fontFamily: FONT.body, color: C.muted, fontSize: 26, marginTop: 50}}>
            {missed ? <span style={{color: C.red, fontWeight: 700}}>Missed call</span> : 'Incoming call...'}
          </div>
          <div style={{position: 'absolute', top: 120, left: '50%', marginLeft: -140, width: 280, height: 280}}>
            {!missed && [0, 1, 2].map((k) => (
              <div key={k} style={{position: 'absolute', inset: 0, borderRadius: '50%', border: `3px solid ${C.green}`,
                transform: `scale(${0.45 + ring(k) * 0.65})`, opacity: 1 - ring(k)}} />
            ))}
            <div style={{position: 'absolute', inset: 80, borderRadius: '50%', background: C.surface2, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
              <Emoji e={k.callerEmoji} size={80} />
            </div>
          </div>
          <div style={{position: 'absolute', top: 420, width: '100%', textAlign: 'center'}}>
            <div style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 38, color: C.white}}>Patient</div>
            <MonoLabel style={{fontSize: 17, marginTop: 6}}>{k.callerNote}</MonoLabel>
          </div>
          <div style={{position: 'absolute', bottom: 70, left: 50, right: 50, display: 'flex', justifyContent: 'space-between', opacity: missed ? 0.25 : 1}}>
            <div style={{width: 92, height: 92, borderRadius: '50%', background: C.red}} />
            <div style={{width: 92, height: 92, borderRadius: '50%', background: C.green, display: 'flex', alignItems: 'center', justifyContent: 'center',
              transform: `scale(${missed ? 1 : 1 + Math.sin(frame / 4) * 0.06})`}}>
              <Emoji e="📞" size={44} />
            </div>
          </div>
        </Phone>
      </Pop>
      {notes.map((n, i) => (
        <Pop key={i} delay={at(d, n.t)} from="right" dist={200} style={{position: 'absolute', top: 640 + i * 120, left: 480, right: 50}}>
          <Card style={{padding: '18px 22px', display: 'flex', gap: 18, alignItems: 'center'}}>
            <div style={{width: 46, height: 46, borderRadius: 12, background: 'rgba(239,68,68,0.18)', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
              <Emoji e="📵" size={26} />
            </div>
            <div>
              <div style={{fontFamily: FONT.body, fontWeight: 600, fontSize: 25, color: C.white}}>{n.name}</div>
              <div style={{fontFamily: FONT.mono, fontWeight: 700, fontSize: 16, letterSpacing: 2, color: C.red, ...CAPS}}>Missed call</div>
            </div>
          </Card>
        </Pop>
      ))}
      <Typed text={k.hand} delay={at(d, 0.4)} style={{position: 'absolute', top: 1040, left: 500, fontSize: 52, color: C.white, transform: 'rotate(-4deg)'}} />
      <Tape text={k.tape} delay={at(d, 0.72)} top={1500} />
    </>
  );
};

/* ---------------- PROBLEM 2: WAITING ROOM ---------------- */
const PEOPLE = ['🧑', '👴', '👨', '🧕', '👱', '👩', '🧔', '👦', '🤰', '👨‍🦳', '👩‍🦱', '👵', '👨‍🦱', '👧', '🧑‍🦰', '🧑‍🦲'];

export const WaitingRoom: React.FC<SceneProps> = ({d}) => {
  const frame = useCurrentFrame();
  const k = useContent().waiting;
  const clockStart = at(d, 0.25);
  const mins = Math.round(interpolate(frame, [clockStart, clockStart + at(d, 0.3)], [k.from[0] * 60 + k.from[1], k.to[0] * 60 + k.to[1]], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  const angry = useIn(at(d, 0.6), 8);
  return (
    <>
      <ProblemTitle tag={k.tag} l1={k.l1} l2={k.l2} num="02" />
      <div style={{position: 'absolute', top: 660, left: 60, display: 'grid', gridTemplateColumns: 'repeat(4, 104px)', gap: 18}}>
        {PEOPLE.map((p, i) => (
          <Pop key={i} delay={8 + i * 2} from="scale">
            <div style={{width: 104, height: 104, borderRadius: 18, background: 'rgba(255,255,255,0.04)', display: 'flex', alignItems: 'center', justifyContent: 'center',
              transform: frame > at(d, 0.55) ? `translateY(${Math.sin(frame / 3 + i) * 3}px)` : undefined}}>
              <Emoji e={p} size={64} />
            </div>
          </Pop>
        ))}
      </div>
      <Pop delay={at(d, 0.12)} from="right" style={{position: 'absolute', top: 670, left: 600, width: 410}}>
        <Card style={{padding: '22px 26px'}}>
          <MonoLabel>{k.arrivedLabel}</MonoLabel>
          <div style={{display: 'flex', alignItems: 'center', gap: 18, marginTop: 10}}>
            <Emoji e="🕘" size={50} />
            <span style={{fontFamily: FONT.display, fontSize: 64, color: C.green}}>{hhmm(k.from[0] * 60 + k.from[1])}</span>
          </div>
        </Card>
      </Pop>
      <Pop delay={at(d, 0.25)} from="right" style={{position: 'absolute', top: 870, left: 600, width: 410}}>
        <Card border={C.red} style={{padding: '22px 26px', background: 'rgba(239,68,68,0.08)'}}>
          <MonoLabel>{k.calledLabel}</MonoLabel>
          <div style={{display: 'flex', alignItems: 'center', gap: 18, marginTop: 10}}>
            <Emoji e="🕚" size={50} />
            <span style={{fontFamily: FONT.display, fontSize: 64, color: '#ff4d6d'}}>{hhmm(mins)}</span>
          </div>
        </Card>
      </Pop>
      <Pop delay={at(d, 0.5)} from="scale" style={{position: 'absolute', top: 1110, left: 560, width: 480, textAlign: 'center'}}>
        <div style={{fontFamily: FONT.display, fontSize: 76, color: C.orange, ...CAPS}}>{k.big}</div>
        <MonoLabel style={{color: C.orange, letterSpacing: 6}}>{k.bigSub}</MonoLabel>
      </Pop>
      <div style={{position: 'absolute', top: 1300, left: 720, transform: `scale(${angry}) rotate(${Math.sin(frame / 2) * 6 * angry}deg)`}}>
        <Emoji e={k.angryEmoji} size={130} />
      </div>
      <Tape text={k.tape} delay={at(d, 0.7)} top={1560} />
    </>
  );
};

/* ---------------- PROBLEM 3: PARCHI & REGISTER ---------------- */
export const ParchiRegister: React.FC<SceneProps> = ({d}) => {
  const frame = useCurrentFrame();
  const k = useContent().records;
  const lostAt = at(d, 0.3);
  const rep = useIn(10);
  const lost = interpolate(frame, [lostAt, lostAt + 18], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const glassIn = useIn(at(d, 0.38));
  return (
    <>
      <ProblemTitle tag={k.tag} l1={k.l1} l2={k.l2} num="03" />
      <Pop delay={6} from="up" dist={120} style={{position: 'absolute', top: 640, left: 70, transform: 'rotate(-2deg)'}}>
        <div style={{width: 520, background: C.paper, borderRadius: 10, boxShadow: '0 30px 60px rgba(0,0,0,0.5)', paddingBottom: 30}}>
          <div style={{background: '#e3d3ad', padding: '16px 0', textAlign: 'center', fontFamily: FONT.body, fontWeight: 800, fontSize: 26, color: '#3a2c12', letterSpacing: 1, borderRadius: '10px 10px 0 0', ...CAPS}}>
            {k.header}
          </div>
          {k.rows.map((r, i) => (
            <div key={i} style={{margin: '0 30px', padding: '12px 4px 6px', borderBottom: '2px solid rgba(60,50,30,0.18)', fontFamily: FONT.hand, fontWeight: 600, fontSize: 40, color: C.ink,
              opacity: interpolate(frame, [12 + i * 5, 20 + i * 5], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>
              {r}
            </div>
          ))}
        </div>
      </Pop>
      {/* PDF report that flies away (gets lost) */}
      <div style={{position: 'absolute', top: 680, left: 690, opacity: rep * (1 - lost),
        transform: `translate(${lost * 300}px, ${-lost * 180}px) rotate(${14 + lost * 50}deg) scale(${rep})`}}>
        <div style={{width: 230, height: 120, background: '#fafafa', borderRadius: 12, display: 'flex', overflow: 'hidden', boxShadow: '0 20px 40px rgba(0,0,0,0.4)'}}>
          <div style={{width: 64, background: '#f87171', color: 'white', fontFamily: FONT.mono, fontWeight: 700, fontSize: 18, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{k.fileTag}</div>
          <div style={{flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: FONT.body, fontWeight: 600, fontSize: 28, color: '#333'}}>{k.fileName}</div>
        </div>
      </div>
      <Typed text={k.hand} delay={at(d, 0.36)} style={{position: 'absolute', top: 700, left: 640, fontSize: 52, color: C.orange, transform: 'rotate(-5deg)'}} />
      <div style={{position: 'absolute', top: 820, left: 780, opacity: glassIn,
        transform: `translate(${Math.sin(frame / 7) * 30}px, ${Math.cos(frame / 9) * 16}px) scale(${glassIn})`}}>
        <Emoji e="🔍" size={110} />
      </div>
      <Pop delay={at(d, 0.6)} from="right" style={{position: 'absolute', top: 1040, left: 640, width: 380}}>
        <Card border={C.red} style={{padding: '20px 24px', background: 'rgba(239,68,68,0.06)'}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
            <Emoji e="📅" size={44} />
            <span style={{fontFamily: FONT.body, fontWeight: 700, fontSize: 32, color: C.white}}>{k.followTitle}</span>
          </div>
          <div style={{fontFamily: FONT.mono, fontWeight: 700, fontSize: 19, letterSpacing: 2, color: C.red, marginTop: 8, ...CAPS}}>{k.followSub}</div>
        </Card>
      </Pop>
      <Tape text={k.tape} delay={at(d, 0.75)} top={1500} />
    </>
  );
};

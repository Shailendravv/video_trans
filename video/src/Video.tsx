import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import voOrange from '../voiceover.json';
import voPehla from '../voiceover_clinic_pehla.json';
import timingOrange from './timing.json';
import timingPehla from './timing_clinic_pehla.json';
import {FPS, THEME_VARS, THEMES, ThemeCtx, ThemeName} from './theme';
import {Background, Header, SceneFade} from './components';
import {CONTENT, ContentCtx} from './content';
import {BrandBackground, BrandHeader} from './pehla/brand';
import {Hook, PhoneCalls, WaitingRoom, ParchiRegister, SceneProps} from './scenes/Problems';
import {EkSystem, PatientScene, DoctorScene, ReceptionScene, RemindersScene, OwnerScene, SecurityScene, CtaScene} from './scenes/Solutions';

const SCENES: Record<string, React.FC<SceneProps>> = {
  hook: Hook, phone: PhoneCalls, waiting: WaitingRoom, register: ParchiRegister,
  system: EkSystem, patient: PatientScene, doctor: DoctorScene, reception: ReceptionScene,
  reminders: RemindersScene, owner: OwnerScene, security: SecurityScene, cta: CtaScene,
};

type Timing = {audio: boolean; scenes: Record<string, number>};
type Scene = {id: string; badge: string; seconds: number};

/** Per theme: script, measured voice timing, and audio folder. */
const VARIANTS: Record<ThemeName, {vo: {scenes: Scene[]}; timing: Timing; audioDir: string}> = {
  orange: {vo: voOrange, timing: timingOrange as Timing, audioDir: 'audio'},
  pehla: {vo: voPehla, timing: timingPehla as Timing, audioDir: 'audio/clinic_pehla'},
};

const plan = (theme: ThemeName) => {
  const {vo, timing: t} = VARIANTS[theme];
  let start = 0;
  return vo.scenes.map((s) => {
    const secs = t.audio && t.scenes[s.id] ? t.scenes[s.id] : s.seconds;
    const len = Math.round(secs * FPS);
    const item = {...s, start, len, hasAudio: Boolean(t.audio && t.scenes[s.id])};
    start += len;
    return item;
  });
};

export const totalFrames = (theme: ThemeName = 'orange') => plan(theme).reduce((a, s) => a + s.len, 0);

const Chrome: React.FC<{badge: string; theme: ThemeName}> = ({badge, theme}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const progress = frame / durationInFrames;
  return theme === 'pehla' ? <BrandHeader badge={badge} progress={progress} /> : <Header badge={badge} progress={progress} />;
};

export const ClinicVideo: React.FC<{theme?: ThemeName}> = ({theme = 'orange'}) => {
  const scenes = plan(theme);
  const {audioDir} = VARIANTS[theme];
  return (
    <ThemeCtx.Provider value={THEMES[theme]}>
    <ContentCtx.Provider value={CONTENT[theme]}>
      <AbsoluteFill style={THEME_VARS[theme] as React.CSSProperties}>
        {theme === 'pehla' ? <BrandBackground /> : <Background />}
        {scenes.map((s) => {
          const Comp = SCENES[s.id];
          return (
            <Sequence key={s.id} from={s.start} durationInFrames={s.len} name={s.id}>
              <SceneFade d={s.len}>
                <Comp d={s.len} />
              </SceneFade>
              {s.hasAudio && <Audio src={staticFile(`${audioDir}/${s.id}.mp3`)} />}
            </Sequence>
          );
        })}
        {scenes.map((s) => (
          <Sequence key={`h-${s.id}`} from={s.start} durationInFrames={s.len} layout="none">
            <Chrome badge={s.badge} theme={theme} />
          </Sequence>
        ))}
      </AbsoluteFill>
    </ContentCtx.Provider>
    </ThemeCtx.Provider>
  );
};

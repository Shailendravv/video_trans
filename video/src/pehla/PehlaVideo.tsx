import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import vo from '../../voiceover_pehla.json';
import timing from '../timing_pehla.json';
import {FPS} from '../theme';
import {SceneFade} from '../components';
import {BrandBackground, BrandHeader} from './brand';
import {AiAuto, Cta, Deadline, Hook, Manual, MobileApp, Process, Quote, Solution, WebSaas, Who} from './scenes';

const SCENES: Record<string, React.FC<{d: number}>> = {
  hook: Hook, quote: Quote, deadline: Deadline, manual: Manual, solution: Solution,
  mobile: MobileApp, web: WebSaas, ai: AiAuto, process: Process, who: Who, cta: Cta,
};

const t = timing as {audio: boolean; scenes: Record<string, number>};

const plan = () => {
  let start = 0;
  return vo.scenes.map((s) => {
    const secs = t.audio && t.scenes[s.id] ? t.scenes[s.id] : s.seconds;
    const len = Math.round(secs * FPS);
    const item = {...s, start, len, hasAudio: Boolean(t.audio && t.scenes[s.id])};
    start += len;
    return item;
  });
};

export const pehlaFrames = () => plan().reduce((a, s) => a + s.len, 0);

const Chrome: React.FC<{badge: string}> = ({badge}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  return <BrandHeader badge={badge} progress={frame / durationInFrames} />;
};

export const PehlaVideo: React.FC = () => {
  const scenes = plan();
  return (
    <AbsoluteFill>
      <BrandBackground />
      {scenes.map((s) => {
        const Comp = SCENES[s.id];
        return (
          <Sequence key={s.id} from={s.start} durationInFrames={s.len} name={s.id}>
            <SceneFade d={s.len}><Comp d={s.len} /></SceneFade>
            {s.hasAudio && <Audio src={staticFile(`audio/pehla/${s.id}.mp3`)} />}
          </Sequence>
        );
      })}
      {scenes.map((s) => (
        <Sequence key={`h-${s.id}`} from={s.start} durationInFrames={s.len} layout="none">
          <Chrome badge={s.badge} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

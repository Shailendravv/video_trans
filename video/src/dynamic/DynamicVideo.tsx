import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {FPS} from '../theme';
import {SceneFade} from '../components';
import {BrandBackground, BrandHeader} from '../pehla/brand';
import {TEMPLATES, UnknownTemplate} from './templates';
import type {DynamicProps, ScenePlan} from './types';

const layout = (scenes: ScenePlan[]) => {
  let start = 0;
  return scenes.map((s) => {
    const len = Math.max(1, Math.round((s.seconds || 6) * FPS));
    const item = {...s, start, len};
    start += len;
    return item;
  });
};

export const dynamicFrames = (scenes: ScenePlan[]) => Math.max(1, layout(scenes).reduce((a, s) => a + s.len, 0));

const Chrome: React.FC<{badge: string}> = ({badge}) => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  return <BrandHeader badge={badge} progress={frame / durationInFrames} />;
};

/** A PehlaClick reel built entirely from props: scene list, template per scene, audio folder. */
export const DynamicVideo: React.FC<DynamicProps> = ({audioBase, scenes}) => {
  const items = layout(scenes);
  return (
    <AbsoluteFill>
      <BrandBackground />
      {items.map((s) => {
        const Comp = TEMPLATES[s.template] ?? UnknownTemplate;
        return (
          <Sequence key={s.id} from={s.start} durationInFrames={s.len} name={`${s.id} (${s.template})`}>
            <SceneFade d={s.len}><Comp d={s.len} p={s.props} /></SceneFade>
            {s.hasAudio && <Audio src={staticFile(`${audioBase}/${s.id}.mp3`)} />}
          </Sequence>
        );
      })}
      {items.map((s) => (
        <Sequence key={`h-${s.id}`} from={s.start} durationInFrames={s.len} layout="none">
          <Chrome badge={s.badge} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

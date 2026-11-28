import React from 'react';
import {Composition} from 'remotion';
import {ClinicVideo, totalFrames} from './Video';
import {PehlaVideo, pehlaFrames} from './pehla/PehlaVideo';
import {DynamicVideo, dynamicFrames} from './dynamic/DynamicVideo';
import type {DynamicProps} from './dynamic/types';
import samplePlan from './dynamic/sample_plan.json';
import {FPS, W, H} from './theme';

const sample = samplePlan as unknown as DynamicProps;

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="ClinicEp02" component={ClinicVideo} defaultProps={{theme: 'orange' as const}} durationInFrames={totalFrames('orange')} fps={FPS} width={W} height={H} />
    <Composition id="ClinicPehla" component={ClinicVideo} defaultProps={{theme: 'pehla' as const}} durationInFrames={totalFrames('pehla')} fps={FPS} width={W} height={H} />
    <Composition id="PehlaClickIntro" component={PehlaVideo} durationInFrames={pehlaFrames()} fps={FPS} width={W} height={H} />
    {/* Dynamic reels: autopilot.py passes the plan with --props; the sample plan is the studio default. */}
    <Composition id="PehlaDynamic" component={DynamicVideo} defaultProps={sample} durationInFrames={dynamicFrames(sample.scenes)} fps={FPS} width={W} height={H}
      calculateMetadata={({props}) => ({durationInFrames: dynamicFrames(props.scenes)})} />
  </>
);

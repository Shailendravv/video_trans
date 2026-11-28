import React from 'react';
import {Composition} from 'remotion';
import {ClinicVideo, totalFrames} from './Video';
import {PehlaVideo, pehlaFrames} from './pehla/PehlaVideo';
import {FPS, W, H} from './theme';

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="ClinicEp02" component={ClinicVideo} defaultProps={{theme: 'orange' as const}} durationInFrames={totalFrames('orange')} fps={FPS} width={W} height={H} />
    <Composition id="ClinicPehla" component={ClinicVideo} defaultProps={{theme: 'pehla' as const}} durationInFrames={totalFrames('pehla')} fps={FPS} width={W} height={H} />
    <Composition id="PehlaClickIntro" component={PehlaVideo} durationInFrames={pehlaFrames()} fps={FPS} width={W} height={H} />
  </>
);

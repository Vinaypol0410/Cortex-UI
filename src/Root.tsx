import {Composition} from 'remotion';
import {Main} from './Main';

export const Root: React.FC = () => (
  <Composition
    id="Main"
    component={Main}
    durationInFrames={90}
    fps={30}
    width={1280}
    height={720}
  />
);

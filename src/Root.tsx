import {Composition} from 'remotion';
import {Main} from './Main';
import {Story} from './Story';

export const Root: React.FC = () => (
  <>
  <Composition id="Story" component={Story} durationInFrames={990} fps={30} width={1280} height={720} />
  <Composition
    id="Main"
    component={Main}
    durationInFrames={90}
    fps={30}
    width={1280}
    height={720}
  />
  </>
);

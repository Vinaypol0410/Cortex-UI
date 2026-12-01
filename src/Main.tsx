import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';

export const Main: React.FC = () => {
  const frame = useCurrentFrame();
  const opacity = interpolate(frame, [0, 30], [0, 1], {extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: '#0b0b12', justifyContent: 'center', alignItems: 'center'}}>
      <h1 style={{color: 'white', fontSize: 100, opacity}}>Cortex UI</h1>
    </AbsoluteFill>
  );
};

import {AbsoluteFill, Sequence, interpolate, useCurrentFrame, Easing} from 'remotion';

const W = 1280, H = 720;
const SCENE = 150; // 5s per scene @30fps

const captions = [
  'Far beyond the edge of the map, a lighthouse stood alone on a rock.',
  'Its keeper, Mira, lit the lamp every night, for ships that never came.',
  'One night, a star slipped from the sky and fell into the sea.',
  'It was tiny, cold, and afraid of the dark. Mira rowed out to find it.',
  'She carried it home and placed it inside the great lamp.',
  'The light reached farther than ever. Ships came, and the sea was never lonely again.',
];

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

const Stars: React.FC<{frame: number; dim: number}> = ({frame, dim}) => (
  <>
    {Array.from({length: 70}).map((_, i) => {
      const x = (i * 197) % W;
      const y = (i * 89) % 380;
      const tw = 0.5 + 0.5 * Math.sin(frame / 12 + i);
      return <circle key={i} cx={x} cy={y} r={1 + (i % 3) * 0.7} fill="#fff" opacity={(0.3 + tw * 0.7) * dim} />;
    })}
  </>
);

export const Story: React.FC = () => {
  const frame = useCurrentFrame();
  const scene = Math.min(5, Math.floor(frame / SCENE));
  const t = frame - scene * SCENE;

  // Shooting star: scene 3 (index 2)
  const fall = interpolate(frame, [2 * SCENE + 20, 2 * SCENE + 110], [0, 1], {...clamp, easing: Easing.in(Easing.quad)});
  const starX = 900 - 330 * fall;
  const starY = 40 + 560 * fall;
  const starVisible = frame > 2 * SCENE + 20 && frame < 3 * SCENE + 60;
  const starInSea = frame >= 2 * SCENE + 110;

  // Boat: scene 4 out, scene 5 back
  const boatOut = interpolate(frame, [3 * SCENE + 10, 3 * SCENE + 110], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const boatBack = interpolate(frame, [4 * SCENE, 4 * SCENE + 80], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const boatX = 520 - 260 * boatOut + 260 * boatBack;
  const bob = Math.sin(frame / 9) * 4;

  // Lamp glow: dim -> lit by star
  const starInLamp = interpolate(frame, [4 * SCENE + 80, 4 * SCENE + 130], [0, 1], clamp);
  const lamp = scene < 4 ? 0.35 + 0.1 * Math.sin(frame / 10) : 0.5 + starInLamp * 0.5;
  const beam = scene >= 5 ? interpolate(frame, [5 * SCENE, 5 * SCENE + 60], [0.15, 0.55], clamp) : 0.1 + starInLamp * 0.25;

  // Ships arrive in final scene
  const ship = (k: number) => interpolate(frame, [5 * SCENE + 30 + k * 25, 5 * SCENE + 140], [W + 80, 120 + k * 360], {...clamp, easing: Easing.out(Easing.cubic)});

  const sky = interpolate(frame, [0, 6 * SCENE], [0, 1], clamp);
  const capOpacity = interpolate(t, [0, 20, SCENE - 20, SCENE], [0, 1, 1, 0], clamp);

  const titleOpacity = interpolate(frame, [0, 25, 70, 95], [0, 1, 1, 0], clamp);
  const endOpacity = interpolate(frame, [6 * SCENE, 6 * SCENE + 30], [0, 1], clamp);

  return (
    <AbsoluteFill style={{background: '#050814', fontFamily: 'Georgia, serif'}}>
      <svg width={W} height={H} style={{position: 'absolute'}}>
        <defs>
          <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#050814" />
            <stop offset="1" stopColor={sky > 0.8 ? '#3a2a5c' : '#14214a'} />
          </linearGradient>
          <linearGradient id="sea" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#0d2447" />
            <stop offset="1" stopColor="#040a1a" />
          </linearGradient>
          <radialGradient id="glow">
            <stop offset="0" stopColor="#ffd86b" stopOpacity="0.95" />
            <stop offset="1" stopColor="#ffd86b" stopOpacity="0" />
          </radialGradient>
        </defs>
        <rect width={W} height={H} fill="url(#sky)" />
        <Stars frame={frame} dim={1 - starInLamp * 0.3} />

        {/* beam */}
        <polygon points={`1000,250 ${W},120 ${W},330`} fill="#ffd86b" opacity={beam} />
        <polygon points={`1000,250 0,170 0,360`} fill="#ffd86b" opacity={beam * 0.6} />

        {/* sea */}
        <rect y={430} width={W} height={H - 430} fill="url(#sea)" />
        {Array.from({length: 9}).map((_, i) => (
          <path key={i} d={`M ${-60 + i * 170 + (frame % 170)} ${470 + (i % 4) * 55} q 40 -12 80 0 t 80 0`} stroke="#4f7fbf" strokeWidth={2} fill="none" opacity={0.35} />
        ))}

        {/* rock + lighthouse */}
        <path d="M 880 460 Q 1000 380 1130 460 L 1170 520 L 840 520 Z" fill="#1a1d2b" />
        <polygon points="970,430 1030,430 1016,260 984,260" fill="#e8e3d8" />
        <polygon points="976,380 1024,380 1021,350 979,350" fill="#c0392b" />
        <polygon points="984,300 1016,300 1013,275 987,275" fill="#c0392b" />
        <rect x={978} y={235} width={44} height={26} fill="#222" />
        <polygon points="970,236 1030,236 1000,208" fill="#c0392b" />
        <circle cx={1000} cy={248} r={90} fill="url(#glow)" opacity={lamp} />
        <rect x={986} y={240} width={28} height={16} fill="#ffd86b" opacity={0.4 + lamp * 0.6} />

        {/* Mira on the rock (scenes 1-3, and after return) */}
        {(scene < 3 || frame > 4 * SCENE + 60) && (
          <g transform="translate(930 450)">
            <circle cx={0} cy={-34} r={7} fill="#f2c9a0" />
            <rect x={-6} y={-27} width={12} height={26} rx={4} fill="#d35400" />
          </g>
        )}

        {/* falling star */}
        {starVisible && !starInSea && (
          <g>
            <line x1={starX} y1={starY} x2={starX + 140 * (fall + 0.2)} y2={starY - 190 * (fall + 0.2)} stroke="#fff6c8" strokeWidth={4} opacity={0.5} />
            <circle cx={starX} cy={starY} r={12} fill="#fff6c8" />
            <circle cx={starX} cy={starY} r={40} fill="url(#glow)" />
          </g>
        )}
        {starInSea && scene < 4 && (
          <g opacity={0.5 + 0.5 * Math.sin(frame / 6)}>
            <circle cx={570} cy={600 + bob} r={26} fill="url(#glow)" />
            <circle cx={570} cy={600 + bob} r={8} fill="#fff6c8" />
          </g>
        )}

        {/* boat */}
        {scene >= 3 && scene <= 4 && (
          <g transform={`translate(${boatX} ${590 + bob})`}>
            <path d="M -50 0 L 50 0 L 34 24 L -34 24 Z" fill="#6b3f1d" />
            <circle cx={0} cy={-26} r={7} fill="#f2c9a0" />
            <rect x={-6} y={-19} width={12} height={19} rx={4} fill="#d35400" />
            {frame > 3 * SCENE + 110 && frame < 4 * SCENE + 80 && <circle cx={22} cy={-6} r={9} fill="#fff6c8" />}
          </g>
        )}

        {/* arriving ships */}
        {scene >= 5 && [0, 1].map((k) => (
          <g key={k} transform={`translate(${ship(k)} ${560 + k * 40 + bob})`}>
            <path d="M -60 0 L 60 0 L 40 26 L -40 26 Z" fill="#2c3e50" />
            <polygon points="0,-70 0,-4 40,-4" fill="#ecf0f1" />
            <circle cx={-20} cy={-8} r={4} fill="#ffd86b" />
          </g>
        ))}
      </svg>

      <Sequence from={0} durationInFrames={95}>
        <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', opacity: titleOpacity}}>
          <div style={{color: '#fff6c8', fontSize: 84, letterSpacing: 4, textShadow: '0 0 30px #ffd86b'}}>The Last Star</div>
          <div style={{color: '#aab4d4', fontSize: 28, marginTop: 12}}>a story about a lighthouse keeper</div>
        </AbsoluteFill>
      </Sequence>

      {frame >= 95 && frame < 6 * SCENE && (
        <div style={{position: 'absolute', bottom: 40, left: 90, right: 90, textAlign: 'center', color: 'white', fontSize: 38, lineHeight: 1.35, opacity: capOpacity, textShadow: '0 2px 12px #000', background: 'rgba(5,8,20,0.45)', padding: '14px 24px', borderRadius: 14}}>
          {captions[scene]}
        </div>
      )}
      {scene === 5 && frame < 6 * SCENE && frame >= 95 && null}

      {frame >= 6 * SCENE && (
        <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', opacity: endOpacity, background: 'rgba(5,8,20,0.55)'}}>
          <div style={{color: '#fff6c8', fontSize: 72, textShadow: '0 0 30px #ffd86b'}}>The End</div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};

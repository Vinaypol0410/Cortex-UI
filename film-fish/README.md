# Leap: a 10-second voxel film

A clownfish swims through a voxel reef. It speeds up, bursts through the surface, and flips in the air. As it falls back into the sea, the camera rides that motion out: past a palm-tree island, past the curve of the horizon, until the fine sea breaks up into planet-sized voxels and the whole little voxel Earth hangs in space.

Everything is written in code. There are no video models, no 3D packages and no templates:

- `film.py`: the picture. It draws instanced cubes with OpenGL (moderngl) and builds the scene with numpy. The fish, reef, kelp, voxel water slabs, island, voxel planet and clouds are all procedural.
- `score.py`: the sound, synthesized with numpy and numba on the same clock as the picture. It reads its cue times from `film.py` and includes a muffled underwater marimba, bubbles, the breach splash, a swish on the flip, the landing splash, a riser through the zoom, sparkle on the voxel dissolve, and a warm chord on the planet reveal.

## Build

Requires Python 3 with `numpy`, `moderngl`, `numba` and `Pillow`, plus `ffmpeg`. On a headless machine, run under a virtual display.

```bash
pip install moderngl numba numpy pillow
```

```bash
xvfb-run -a -s "-screen 0 640x480x24" python3 film.py --out film_silent.mp4
```

```bash
python3 score.py --out score.wav
```

```bash
ffmpeg -i film_silent.mp4 -i score.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -shortest leap.mp4
```

To pull single frames, pass `--stills 1.0,3.4,8.0 --w 960 --h 540` to `film.py`.

## Timeline

| time | what happens |
|---|---|
| 0.0 – 2.4 s | The fish swims through the reef. Bubbles and kelp move in the current. |
| 2.4 – 3.3 s | It speeds up and turns toward the surface, with a rising push in the sound. |
| 3.3 s | It breaks the surface. The splash hits and the muffled music opens up. |
| 3.3 – 5.7 s | It leaps, flips once and falls back with a splash. The camera starts to pull back. |
| 5.7 – 7.6 s | The camera climbs past the island and the horizon curves. The fine sea dissolves into planet-sized voxels. |
| 7.8 – 10 s | The voxel Earth turns in space under a resolving chord. |

"""Synthesised sound for "Leap", on the film's clock (cue times come from film.py).

Underwater: muffled marimba motif, bubbles, low ambience.
Breach: splash, filter opens, airy whoosh and a swish on the flip.
Zoom-out: riser, voxel sparkle ticks through the dissolve, then a warm chord
when the planet is revealed.
    python3 score.py --out score.wav
"""
import argparse, math, wave
import numpy as np
from numba import njit
import film

SR = 48000
DUR = film.DUR
N = int(SR * DUR)
rng = np.random.default_rng(3)


def midi(m): return 440.0 * 2 ** ((m - 69) / 12)


@njit(cache=True)
def lowpass(x, fc):
    """One-pole low-pass with per-sample cutoff."""
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        a = 1.0 - math.exp(-2 * math.pi * fc[i] / 48000.0)
        s += a * (x[i] - s); y[i] = s
    return y


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / max(a, 1e-4), 1.0) * np.exp(-t / d)


def place(buf, sig, t0, pan=0.0, gain=1.0):
    i = int(t0 * SR)
    if i >= N: return
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), N - i)
    l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    buf[0, i:i + n] += sig[:n] * gain * l * 1.414
    buf[1, i:i + n] += sig[:n] * gain * r * 1.414


def marimba(f, dur=0.6):
    n = int(SR * dur); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.22)
            + 0.35 * np.sin(2 * np.pi * f * 4.0 * t) * np.exp(-t / 0.04)) * np.minimum(t / 0.002, 1)


def bell(f, dur=2.5):
    n = int(SR * dur); t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (dd))
            for k, a, dd in [(1, 1, 1.2), (2.76, 0.4, 0.5), (5.40, 0.2, 0.25), (2.0, 0.3, 0.9)])
    return s * np.minimum(t / 0.003, 1)


def pad(freqs, dur, att=0.8, rel=1.2):
    n = int(SR * dur); t = np.arange(n) / SR
    s = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.11):
            ff = f * 2 ** (det / 12)
            for h, a in ((1, 1.0), (2, 0.45), (3, 0.22), (4, 0.12)):
                s += a * np.sin(2 * np.pi * ff * h * t + rng.uniform(0, 6.28))
    e = np.minimum(t / att, 1) * np.minimum((dur - t) / rel, 1)
    return s * np.clip(e, 0, 1) / (len(freqs) * 3)


def noise(n): return rng.standard_normal(n)


def splash(dur, bright):
    n = int(SR * dur); t = np.arange(n) / SR
    x = noise(n) * (np.exp(-t / 0.18) + 0.5 * np.exp(-t / 0.6))
    hi = x - lowpass(x, np.full(n, 1800.0))
    lo = lowpass(x, np.full(n, 700.0))
    # droplets: short pitched blips scattered through the tail
    drops = np.zeros(n)
    for _ in range(40):
        i = int(rng.uniform(0.02, dur * 0.8) * SR); m = min(int(0.03 * SR), n - i)
        tt = np.arange(m) / SR; f = rng.uniform(900, 2600)
        drops[i:i + m] += np.sin(2 * np.pi * (f * tt + 6000 * tt * tt)) * np.exp(-tt / 0.008) * rng.uniform(0.2, 0.6)
    return bright * hi * 0.9 + lo * 0.8 + drops * 0.5


def bubble():
    n = int(0.06 * SR); t = np.arange(n) / SR
    f0 = rng.uniform(500, 900)
    return np.sin(2 * np.pi * (f0 * t + 9000 * t * t)) * np.exp(-t / 0.015) * np.minimum(t / 0.002, 1)


def build():
    T_EXIT, T_LAND = film.T_EXIT, film.T_LAND
    tt = np.arange(N) / SR
    music = np.zeros((2, N)); fx = np.zeros((2, N))

    # underwater marimba motif, C major pentatonic, 8ths at 120 bpm
    motif = [72, 76, 79, 81, 79, 76, 74, 76, 72, 76, 79, 84, 81, 79]
    for k, m in enumerate(motif):
        t0 = 0.10 + 0.25 * k
        if t0 > T_EXIT - 0.15: break
        place(music, marimba(midi(m)), t0, pan=0.25 * math.sin(k), gain=0.55)
        if k % 4 == 0: place(music, marimba(midi(m - 24), 0.9), t0, gain=0.45)
    # muffled while under water: cutoff opens at the breach
    fc = np.where(tt < T_EXIT, 700.0, 700.0 + 15000 * np.clip((tt - T_EXIT) / 0.15, 0, 1))
    music[0] = lowpass(music[0], fc); music[1] = lowpass(music[1], fc)

    # underwater ambience
    amb = lowpass(noise(N), np.full(N, 220.0)) * 2.2
    amb *= np.clip(1 - (tt - T_EXIT) / 0.2, 0, 1) * np.clip(tt / 0.3, 0, 1)
    fx += amb * 0.5
    # bubbles: the fish's breath + a few vent pops
    for ts in np.arange(0.1, T_EXIT - 0.5, 0.33):
        place(fx, bubble(), ts + 0.05, pan=-0.2, gain=0.35)
    for _ in range(14):
        place(fx, bubble(), rng.uniform(0.2, 3.1), pan=rng.uniform(-0.8, 0.8), gain=0.15)

    # rising push into the breach
    n = int(0.95 * SR); t = np.arange(n) / SR
    rise = lowpass(noise(n), 300 + 2500 * (t / 0.95) ** 2) * (t / 0.95) ** 2
    place(fx, rise, T_EXIT - 0.95, gain=0.5)

    # breach splash, air, swish of the flip
    place(fx, splash(1.4, 1.0), T_EXIT, pan=0.05, gain=0.9)
    n = int(2.6 * SR); t = np.arange(n) / SR
    wind = (noise(n) - lowpass(noise(n), np.full(n, 900.0)))
    wind = lowpass(wind, np.full(n, 4000.0)) * np.minimum(t / 0.4, 1) * np.exp(-t / 1.6)
    place(fx, wind, T_EXIT + 0.1, gain=0.18)
    n = int(0.5 * SR); t = np.arange(n) / SR
    sw = lowpass(noise(n), 800 + 5000 * np.sin(np.pi * t / 0.5)) * np.sin(np.pi * t / 0.5) ** 2
    t_flip = 0.5 * (T_EXIT + 0.25 + T_LAND - 0.35)
    place(fx, sw, t_flip - 0.25, pan=-0.4, gain=0.55)
    place(fx, sw[::-1], t_flip + 0.05, pan=0.4, gain=0.35)
    # a bright sting on the apex
    for m, d in ((84, 0.0), (88, 0.07), (91, 0.14)):
        place(music, bell(midi(m), 1.6), film.T_APEX - 0.05 + d, pan=0.3, gain=0.10)

    # landing splash, further away
    sp2 = splash(1.2, 0.5)
    place(fx, lowpass(sp2, np.full(len(sp2), 3500.0)), T_LAND, pan=0.15, gain=1.1)

    # zoom-out: riser + chords resolving on the planet reveal
    z0, z1 = film.Z0, film.Z1
    n = int((z1 - z0 + 0.3) * SR); t = np.arange(n) / SR; T = n / SR
    ph = 2 * np.pi * np.cumsum(midi(48) * 2 ** (2 * (t / T) ** 2)) / SR
    riser = (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)) * (t / T) ** 1.5 * np.clip((T - t) / 0.3, 0, 1)
    riser += lowpass(noise(n), 400 + 6000 * (t / T) ** 2) * (t / T) ** 2 * 0.6
    place(fx, riser, z0, gain=0.32)
    chords = [(4.6, 1.8, [53, 57, 60, 64]),      # Fmaj7
              (6.3, 1.6, [55, 59, 62, 67]),      # G
              (7.8, 2.2, [48, 55, 60, 64, 67, 72])]   # C — the planet
    for t0, d, notes in chords:
        place(music, pad([midi(m) for m in notes], d + 0.6, att=0.5 if t0 < 7 else 0.25, rel=0.6), t0,
              gain=0.85 if t0 < 7 else 0.8)
    # voxel sparkle through the dissolve
    for _ in range(70):
        ts = rng.uniform(6.75, 7.7)
        m = rng.choice([84, 86, 88, 91, 93, 96])
        n = int(0.05 * SR); t = np.arange(n) / SR
        blip = np.sign(np.sin(2 * np.pi * midi(m) * t)) * np.exp(-t / 0.012)
        place(fx, lowpass(blip, np.full(n, 6000.0)), ts, pan=rng.uniform(-0.9, 0.9), gain=0.05)
    # reveal: low boom + bell arpeggio
    n = int(2.0 * SR); t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * (45 * t - 8 * t * t)) * np.exp(-t / 0.7) * np.minimum(t / 0.01, 1)
    place(fx, boom, 7.8, gain=0.5)
    for k, m in enumerate([72, 76, 79, 84, 88, 91]):
        place(music, bell(midi(m), 2.2), 7.85 + 0.17 * k, pan=-0.6 + 0.24 * k, gain=0.13)

    mix = music + fx
    # simple stereo reverb tail from a few delays
    out = mix.copy()
    for dl, g in ((0.031, 0.35), (0.047, 0.3), (0.071, 0.25), (0.113, 0.2), (0.167, 0.15)):
        k = int(dl * SR)
        out[0, k:] += g * mix[1, :-k]; out[1, k:] += g * mix[0, :-k]
    # fade in/out
    out *= np.clip(tt / 0.05, 0, 1) * np.clip((DUR - tt) / 0.6, 0, 1)
    # master: gain up, soft knee limiter, leave headroom for the AAC encode
    out /= np.max(np.abs(out)) / 1.8
    knee = 0.5
    mag = np.abs(out)
    over = mag > knee
    out[over] = np.sign(out[over]) * (knee + (1 - knee) * np.tanh((mag[over] - knee) / (1 - knee)))
    out *= 0.60 / np.max(np.abs(out))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default='score.wav'); a = ap.parse_args()
    out = build()
    pcm = (np.clip(out.T, -1, 1) * 32767).astype('<i2')
    with wave.open(a.out, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


if __name__ == '__main__':
    main()

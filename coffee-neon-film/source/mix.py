#!/usr/bin/env python3
"""coffee-neon: score, neon foley, rain and transformer hum -> out/mix.wav (all synthesised, driven by events.json)."""
import json, os, sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ev = json.load(open(os.path.join(HERE, 'events.json')))
DUR = float(ev['dur']); EV = ev['ev']
SR = 44100; N = int((DUR + 1.5) * SR)
rng = np.random.default_rng(2026)

def bufs(): return [np.zeros(N), np.zeros(N)]
STEM = {k: bufs() for k in ('bed', 'fx', 'bell', 'music')}
def tarr(d): return np.arange(int(d * SR)) / SR
def put(stem, sig, t, gain=1.0, pan=0.0):
    i = int(round(t * SR))
    if i >= N or i < 0: return
    n = min(len(sig), N - i); a = (pan + 1) * np.pi / 4
    STEM[stem][0][i:i + n] += sig[:n] * gain * np.cos(a); STEM[stem][1][i:i + n] += sig[:n] * gain * np.sin(a)
def lp(x, fc, o=2): return sosfilt(butter(o, fc, 'low', fs=SR, output='sos'), x)
def hp(x, fc, o=2): return sosfilt(butter(o, fc, 'high', fs=SR, output='sos'), x)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def noise(d): return rng.standard_normal(int(d * SR))
def midi(m): return 440.0 * 2 ** ((m - 69) / 12)
def saw(f, t): return 2 * ((f * t) % 1) - 1

# ---- A-minor pentatonic line (each sign strike plays the next note) ----
PENT = [57, 60, 62, 64, 67]  # A3 C4 D4 E4 G4
def line(n):
    return midi(PENT[n % 5] + 12 * (n // 5))

# ---- sounds ----
def bell(f, d=1.6):
    t = tarr(d); mod = np.sin(2 * np.pi * f * 3.5 * t) * 2.6 * np.exp(-t * 5)
    x = np.sin(2 * np.pi * f * t + mod) * np.exp(-t * 3.0) + .25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 6)
    x *= np.minimum(1, t / .004); return x
def click(f=2400, d=.012):
    t = tarr(d); return np.sin(2 * np.pi * f * t) * np.exp(-t * 420) + .4 * noise(d) * np.exp(-t * 600)
def zzt(d=.14):
    t = tarr(d); x = hp(saw(100, t) * np.exp(-t * 28), 300) + .6 * noise(d) * np.exp(-t * 90); return x * np.minimum(1, t / .002)
def thump(f0=110, f1=45, d=.25):
    t = tarr(d); ph = 2 * np.pi * (f1 * t + (f0 - f1) * (1 - np.exp(-t * 28)) / 28); return np.sin(ph) * np.exp(-t * 11)
def whoosh(d=.3, up=True):
    x = bp(noise(d), 500, 5000); t = tarr(d); e = (t / d) if up else (1 - t / d); return x * np.sin(np.pi * np.clip(e, 0, 1)) ** 1.5
def glass(d=1.2):
    t = tarr(d); return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * r) for f, r in [(3100, 5), (4700, 7), (6300, 9), (7900, 12)]) / 4
def crackle(d, dens=60, g=1.0):
    x = np.zeros(int(d * SR)); k = int(dens * d)
    for _ in range(k):
        i = rng.integers(0, len(x) - 80); a = rng.random() ** 2 * g; c = click(rng.uniform(1500, 5000), 60 / SR); x[i:i + len(c)] += c * a
    return x

# ---- beds: transformer hum, rain, drips, fire ----
t_all = np.arange(N) / SR
lit = np.zeros(N)
for e in EV:
    d = 0
    if e['type'] == 'strike' and e.get('n', 0) >= 0: d = 1
    elif e['type'] in ('frost', 'revive'): d = 1
    elif e['type'] == 'off': d = -1
    if d: lit[int(e['t'] * SR):] += d
hum_g = np.clip(.012 + .0028 * np.clip(lit, 0, 14), .012, .05)
hum_g = lp(hum_g, 2, 1)
hum_g = hum_g * (1 + .25 * ((t_all > 15.5) & (t_all < 18.0)))   # "when the music stops, the transformers are left"
hum = sum(a * np.sin(2 * np.pi * 100 * k * t_all + k * 1.3) for k, a in enumerate([1, .55, .42, .3, .22, .17, .12, .09], 1))
hum = lp(hum * (1 + .3 * np.sin(2 * np.pi * 200 * t_all)), 2600) * hum_g
STEM['bed'][0] += hum * .95; STEM['bed'][1] += hum
for ch in (0, 1):
    r = hp(lp(noise(N / SR), 9000), 1400) * .03; r *= 1 + .25 * np.sin(2 * np.pi * .13 * t_all + ch); STEM['bed'][ch] += r[:N] if len(r) >= N else np.pad(r, (0, N - len(r)))
for i in range(int(DUR * 1.4)):
    tt = rng.uniform(.3, DUR); f = rng.uniform(1800, 3400); d = tarr(.09)
    put('bed', np.sin(2 * np.pi * f * d) * np.exp(-d * 55) * .5, tt, .03, rng.uniform(-.8, .8))
fire = crackle(35.0 - 17.6, 70, .8) * .12; fire = lp(fire, 7000)
put('bed', fire * np.linspace(0, 1, len(fire)) ** .5, 17.6, 1, 0)
put('bed', lp(noise(35.0 - 17.6), 600) * .02 * np.minimum(1, tarr(35.0 - 17.6)), 17.6, 1, .3)

# ---- events ----
pan_of = lambda x: np.clip((x - 17) / 20, -.8, .8)
SIGX = dict(hills=0, rain=3.2, bloom=6.4, sun=9.6, family=13.6, tree=18, fire=21.2, basket=24.8, roast=28.2, cup=31.6, cherry=24.8, refl=0)
step_i = 0; off_n = 9; letter_n = 0
for e in EV:
    t = e['t']; ty = e['type']
    if ty == 'strike':
        sg = e.get('sign'); p = pan_of(SIGX.get(sg, 17)); n = e.get('n', 0)
        for k, (dt, a) in enumerate([(0, 1), (.12, .6), (.24, .8)]): put('fx', zzt() * a, t + dt, .22, p)
        if n >= 0: put('bell', bell(line(n + (5 if sg == 'cherry' else 0))), t + .02, .16 if sg != 'cherry' else .1, p)
        elif n == -1: put('bell', bell(line(0) * .5, 2.0), t + .02, .06, p)
        put('fx', thump(90, 50, .2), t + .24, .03, p)
    elif ty == 'wake':
        for k in range(6): put('bell', bell(midi(88 + k * 2), .5), t + k * .05, .035, rng.uniform(-.4, .4))
        put('fx', zzt() , t, .12, -.5); put('fx', zzt(), t + .24, .1, -.5)
    elif ty == 'ripen':
        put('fx', whoosh(.7, True), t - .5, .1, 0); put('fx', zzt(), t, .25, 0); put('fx', zzt(), t + .24, .2, 0)
        for k, m in enumerate([69, 73, 76, 81]): put('bell', bell(midi(m), 1.2), t + .05 + k * .07, .06, 0)
    elif ty == 'bean':
        put('fx', zzt(), t, .25, .5); put('fx', thump(150, 70, .2), t, .1, .5)
        for k, m in enumerate([64, 69, 72, 76]): put('bell', bell(midi(m), 1.2), t + .05 + k * .07, .06, .3)
    elif ty == 'pose': put('fx', click(2200 + rng.uniform(-300, 300), .01), t, .08, rng.uniform(-.2, .2))
    elif ty == 'launch': put('fx', whoosh(.25, True), t - .02, .035, 0); put('fx', click(1700), t, .07, 0)
    elif ty == 'land': put('fx', thump(120, 55, .22), t, .11, 0); put('fx', click(900, .015), t, .05, 0)
    elif ty == 'frost':
        d = tarr(1.4); x = sum(np.sin(2 * np.pi * f * d) * np.exp(-d * r) for f, r in [(2200, 3), (3300, 4), (4400, 5)]) / 3
        put('fx', x, t, .09, .1); put('fx', hp(noise(.8), 3000) * np.exp(-tarr(.8) * 4), t, .05, 0); put('fx', zzt(), t, .15, .1)
    elif ty == 'flicker':
        for k in range(15): put('fx', click(rng.uniform(1500, 4500), .015), t + rng.uniform(0, .5), rng.uniform(.04, .12), .1)
    elif ty == 'crack':
        put('fx', glass(1.2), t, .22, 0); put('fx', hp(noise(.12), 3000) * np.exp(-tarr(.12) * 35), t, .22, 0); put('fx', thump(70, 38, .6), t, .2, 0)
        put('fx', lp(noise(1.0), 5000) * np.exp(-tarr(1.0) * 4) * .3, t + .02, .08, 0)
    elif ty == 'drain':
        put('fx', crackle(.5, 90, 1) * np.linspace(1, 0, int(.5 * SR)), t, .12, .1)
        d = tarr(.35); put('fx', np.sin(2 * np.pi * np.cumsum(np.linspace(900, 260, len(d))) / SR) * np.exp(-d * 6), t, .05, .1)
    elif ty == 'step':
        put('fx', click(1900 if step_i % 2 else 1500, .012), t, .08, -.3 if step_i % 2 else .3)
        put('fx', lp(noise(.08), 1400) * np.exp(-tarr(.08) * 40), t, .05, 0); step_i += 1
    elif ty == 'revive':
        put('fx', whoosh(.8, True), t - .8, .12, 0)
        for k, (dt, a) in enumerate([(0, 1), (.12, .6), (.24, .9)]): put('fx', zzt(.2) * a, t + dt, .4, 0)
        put('fx', thump(95, 38, .9), t, .35, 0); put('fx', glass(1.5), t, .07, 0)
        for k, m in enumerate([57, 64, 69, 72, 76, 81]): put('bell', bell(midi(m), 2.0), t + .04 + k * .05, .1, 0)
    elif ty == 'splash':
        d = tarr(.15); put('fx', np.sin(2 * np.pi * np.cumsum(np.linspace(900, 300, len(d))) / SR) * np.exp(-d * 28), t, .12, .4)
        put('fx', lp(noise(.2), 3500) * np.exp(-tarr(.2) * 22), t, .06, .4)
    elif ty == 'chase':
        put('fx', click(2600 + (e['k'] % 5) * 120, .01), t, .05, rng.uniform(-.5, .5))
        put('bell', bell(line(5 + (e['k'] % 8)), .5), t, .04, rng.uniform(-.6, .6))
    elif ty == 'off':
        put('fx', zzt(.3) * np.linspace(1, 0, int(.3 * SR)), t, .2, pan_of(SIGX.get(e['sign'], 17)))
        put('bell', bell(line(max(0, 10 - e['i'])), 1.4), t + .1, .09, pan_of(SIGX.get(e['sign'], 17)))
    elif ty == 'letter':
        k = e['k']; put('fx', click(2800, .012), t, .06, -.2 + .02 * k)
        put('bell', bell(midi(81 + [0, 3, 5, 7, 10][k % 5] + 12 * ((k // 5) % 2)), 1.6), t + .01, .06, -.4 + .05 * k)
        put('fx', zzt(.1), t, .06, -.2 + .02 * k)

# ---- music ----
BPM = 120; B = 60 / BPM; BAR = 4 * B; S8 = B / 2
CH = [(45, [57, 60, 64, 67]), (41, [57, 60, 65, 69]), (38, [57, 62, 65, 69]), (40, [56, 59, 62, 64])]   # Am7 Fmaj7(no root) Dm7 E7
def bass_note(m, t, g=.2):
    f = midi(m + 12); d = tarr(.3); x = (np.sin(2 * np.pi * f * d) + .35 * np.sin(4 * np.pi * f * d) + .2 * np.sin(6 * np.pi * f * d)) * np.exp(-d * 7) * np.minimum(1, d / .004)
    put('music', lp(x, 900), t, g, 0)
def kick(t, g=.3):
    x = thump(125, 45, .3); c = click(1800, .008); x[:len(c)] += .3 * c; put('music', x, t, g, 0)
def clap(t, g=.1):
    x = np.zeros(int(.22 * SR)); d = tarr(.22)
    for o in (0, .01, .02): i = int(o * SR); x[i:] += bp(noise(.22), 1400, 6500)[:len(x) - i] * np.exp(-d[:len(x) - i] * 24)
    put('music', x, t, g, .1)
def hat(t, g=.03, o=False): d = tarr(.12 if o else .04); put('music', hp(noise(len(d) / SR), 7500) * np.exp(-d * (12 if o else 70)), t, g, rng.uniform(-.3, .3))
def pad(notes, t, g=.05):
    d = tarr(BAR + .5); x = 0
    for m in notes:
        f = midi(m)
        for dt in (-.003, .003): x = x + saw(f * (1 + dt), d)
    env = np.minimum(1, d / .3) * np.clip((BAR + .5 - d) / .5, 0, 1); put('music', lp(x * env, 1700) / (len(notes) * 2), t, g, 0)
def pluck(m, t, g=.04, pan=0):
    f = midi(m); d = tarr(.24); x = saw(f, d) * np.exp(-d * 15) + .5 * np.sin(2 * np.pi * f * d) * np.exp(-d * 9); put('music', lp(x, 3200), t, g, pan)
LEAD = [  # (step8 within the 4-bar loop, scale idx)
    (0, 10), (1, 9), (2, 7), (4, 9), (6, 7), (7, 6), (8, 7), (10, 9), (11, 10), (12, 12), (14, 10), (16, 9), (17, 7), (18, 6), (20, 7), (22, 4), (24, 6), (25, 7), (26, 9), (28, 7), (30, 6)]
def lead(idx, t, g=.05):
    f = line(idx); d = tarr(.3); vib = np.sin(2 * np.pi * 5.5 * d) * .004
    x = np.sign(np.sin(2 * np.pi * f * (d + vib * 4))) * .5 + .5 * saw(f, d); x *= np.exp(-d * 5) * np.minimum(1, d / .005); put('music', lp(x, 2600), t, g, .2)

def play_music(t0, t1, kit, arp_from, pad_from, lead_on, hat16=False, g=1.0):
    t = t0
    while t < t1 - 1e-6:
        bar = int(round(t / BAR)); root, tones = CH[bar % 4]
        if pad_from is not None and t >= pad_from: pad(tones, t, .05 * g)
        for s in range(8):
            tt = t + s * S8
            if tt >= t1 or tt < t0: continue
            if kit:
                if s in (0, 3, 4): kick(tt, .27 * g)
                if s in (2, 6): clap(tt, .1 * g)
                hat(tt, .03 * g, o=(s == 7))
                if hat16: hat(tt + S8 / 2, .02 * g)
            if s in (0, 2, 3, 4, 6, 7) or not kit: bass_note(root, tt, .18 * g)
            if arp_from is not None and tt >= arp_from:
                for q in range(2): pluck(tones[(s * 2 + q) % 4] + 12 * (1 + ((s * 2 + q) // 4) % 2), tt + q * S8 / 2, .035 * g, -.4 if q == 0 else .4)
            if lead_on:
                ls = (int(round((tt - lead_on) / S8))) % 32
                for st, ix in LEAD:
                    if st == ls: lead(ix, tt, .05 * g)
        t += BAR

play_music(4.0, 15.5, True, 8.0, 6.0, None)
play_music(18.0, 26.0, True, 18.0, 18.0, None, True, 1.0)
play_music(26.0, 33.0, True, 26.0, 26.0, 26.0, True, 1.1)
# slam at 18.0
x = sum(saw(midi(m), tarr(1.6)) for m in (45, 57, 64, 69, 72)) * np.exp(-tarr(1.6) * 2.2); put('music', lp(x, 2400) / 5, 18.0, .12, 0)
put('music', hp(noise(1.2), 4000) * np.exp(-tarr(1.2) * 3.5), 18.0, .08, 0)
put('music', whoosh(.9, True), 25.1, .06, 0)

# ---- master ----
def verb(stem, wet, tail=1.4):
    ir = noise(tail) * np.exp(-tarr(tail) * 3.2); ir = lp(ir, 5000); ir[:int(.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())
    return [fftconvolve(stem[ch], ir)[:N] * wet for ch in (0, 1)]
out = [np.zeros(N), np.zeros(N)]
mus = STEM['music']; bl = STEM['bell']
# music hard-stops at 15.5 and 33.0 (silences); tails of the reverb are trimmed too
g_m = np.ones(N); g_m[int(15.5 * SR):int(18.0 * SR)] = 0; g_m[int(33.0 * SR):] = 0
for ch in (0, 1):
    mus[ch] *= g_m
vm = verb(mus, .16); vb = verb(bl, .35)
for ch in (0, 1):
    out[ch] = STEM['bed'][ch] * 1.0 + STEM['fx'][ch] * 1.0 + bl[ch] * 1.0 + vb[ch] + mus[ch] * .9 + vm[ch]
    out[ch][int(15.5 * SR):int(15.52 * SR)] *= 1.0
mix = np.stack(out, 1); mix = np.tanh(mix * 1.2) / 1.2; mix = mix / max(1e-6, np.abs(mix).max()) * .9
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'mix.wav'), mix[:int((DUR + .5) * SR)], SR, subtype='PCM_16')
print('mix.wav', mix.shape, 'peak', np.abs(mix).max())

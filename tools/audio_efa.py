"""Original soundtrack + synced sound effects for the Elite Finance Academy Shorts.

Everything is synthesized here (royalty-free by construction): a modern "luxury trap" beat
(kick, 808, clap, rolling hi-hats, dark pad, gold bell lead) built around the scene changes,
plus sound effects placed on the animations of tools/short_efa.py:
  - whoosh + riser into every scene change, impact on the change itself
  - a soft "pop" + bell when a gold keyword appears, ticks while a number counts up
  - a click when a pill appears, a chime on the EFA logo
Usage from code: soundtrack(spec) -> int16 stereo numpy array (44.1 kHz)
CLI: python3 tools/audio_efa.py scene.json out.wav
"""
import json, sys, wave, zlib
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100
STYLES = {
    # name: (bpm, root midi, progression as semitone offsets of minor chords/majors)
    'onyx':   (140, 45, [[0, 3, 7, 10], [-4, 0, 3, 7], [-9, -5, -2, 2], [-2, 2, 5, 9]]),   # A minor
    'gilded': (144, 43, [[0, 3, 7, 10], [5, 8, 12, 15], [-4, 0, 3, 7], [-2, 2, 5, 9]]),    # G minor
    'vault':  (136, 47, [[0, 3, 7, 10], [-5, -2, 2, 5], [-4, 0, 3, 7], [-7, -3, 0, 4]]),   # B minor
}


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def filt(x, kind, f, order=2):
    sos = butter(order, f, btype=kind, fs=SR, output='sos')
    return sosfilt(sos, x)


def env_exp(n, tau, attack=0.002):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-t / tau)


def place(buf, x, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= len(buf) or i + len(x) <= 0:
        return
    s = max(0, -i)
    x = x[s:]
    i = max(0, i)
    e = min(len(buf), i + len(x))
    l, r = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
    buf[i:e, 0] += gain * l * x[:e - i] * 1.414
    buf[i:e, 1] += gain * r * x[:e - i] * 1.414


# ------------------------------------------------------------------ instruments
def kick():
    n = int(SR * 0.45)
    t = np.arange(n) / SR
    f = 46 + 120 * np.exp(-t * 32)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6.5)
    click = filt(np.random.default_rng(1).standard_normal(n), 'highpass', 3000) * np.exp(-t * 400) * 0.35
    return np.tanh((body + click) * 1.6)


def sub808(m, length, glide_from=None):
    n = int(SR * length)
    t = np.arange(n) / SR
    f0 = hz(m)
    f = np.full(n, f0)
    if glide_from is not None:
        g = np.exp(-t * 18)
        f = f0 + (hz(glide_from) - f0) * g
    f = f * (1 + 0.6 * np.exp(-t * 40))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    x = np.tanh(x * 2.2) * env_exp(n, length * 0.55, 0.004)
    x[-int(SR * 0.02):] *= np.linspace(1, 0, int(SR * 0.02))
    return x


def clap(rng):
    n = int(SR * 0.35)
    t = np.arange(n) / SR
    noise = filt(rng.standard_normal(n), 'bandpass', [900, 4200])
    e = np.zeros(n)
    for d in (0.0, 0.011, 0.022):
        e += np.where(t >= d, np.exp(-(t - d) * (90 if d < 0.02 else 18)), 0)
    snap = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 35) * 0.5
    return (noise * e * 0.7 + snap)


def hat(rng, open_=False):
    n = int(SR * (0.22 if open_ else 0.05))
    x = filt(rng.standard_normal(n), 'highpass', 7500, 3)
    return x * env_exp(n, 0.07 if open_ else 0.012, 0.0005) * 0.55


def pad(midis, length):
    n = int(SR * length)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for m in midis:
        for det in (-0.08, 0.0, 0.09):
            f = hz(m) * 2 ** (det / 12)
            ph = np.random.default_rng(m).uniform(0, 6.28)
            # soft saw from 6 harmonics
            for k in range(1, 7):
                out += np.sin(2 * np.pi * f * k * t + ph * k) / k
    out = filt(out, 'lowpass', 1600)
    a = np.minimum(1, t / 0.35) * np.minimum(1, (length - t) / 0.3 + 1e-6)
    return out * a / (len(midis) * 9)


def bell(m, length=0.9):
    n = int(SR * length)
    t = np.arange(n) / SR
    f = hz(m)
    idx = 2.2 * np.exp(-t * 6)
    x = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * 3.5 * t))
    x += 0.25 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 9)
    return x * env_exp(n, 0.28, 0.002)


# ------------------------------------------------------------------ sound effects
def whoosh(rng, length=0.55, up=True):
    n = int(SR * length)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    # sweep a band-pass by mixing two low-passes
    lo = filt(x, 'lowpass', 900)
    hi = filt(x, 'highpass', 2500)
    k = t / length if up else 1 - t / length
    y = lo * (1 - k) + hi * k
    shape = np.sin(np.pi * np.clip(t / length, 0, 1)) ** 1.6
    return y * shape * 0.9


def riser(rng, length=0.9):
    n = int(SR * length)
    t = np.arange(n) / SR
    x = filt(rng.standard_normal(n), 'highpass', 1500) * (t / length) ** 2.2 * 0.6
    f = 220 * 2 ** (2.5 * t / length)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * (t / length) ** 2 * 0.18
    return x + tone


def impact(rng):
    n = int(SR * 1.1)
    t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-t * 14)) / SR) * np.exp(-t * 3.2)
    crack = filt(rng.standard_normal(n), 'lowpass', 5000) * np.exp(-t * 28) * 0.5
    return np.tanh((boom + crack) * 1.5)


def pop():
    n = int(SR * 0.18)
    t = np.arange(n) / SR
    f = 380 + 900 * np.exp(-t * 60)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 26)


def tick():
    n = int(SR * 0.03)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * 2600 * t) * np.exp(-t * 220)


def chime(root):
    out = np.zeros(int(SR * 1.6))
    for i, m in enumerate((root + 24, root + 31, root + 36)):
        b = bell(m, 1.3)
        s = int(SR * 0.07 * i)
        out[s:s + len(b)] += b * (0.8 - 0.15 * i)
    return out


# ------------------------------------------------------------------ reverb / master
def reverb(st, seconds=1.8, wet=0.22, seed=3):
    rng = np.random.default_rng(seed)
    n = int(SR * seconds)
    t = np.arange(n) / SR
    out = np.zeros_like(st)
    for ch in range(2):
        ir = filt(rng.standard_normal(n), 'lowpass', 6000) * np.exp(-t / (seconds / 5))
        ir /= np.sqrt(np.sum(ir ** 2))
        out[:, ch] = fftconvolve(st[:, ch], ir)[:len(st)]
    return st + wet * out


def soundtrack(spec):
    dur = spec['duration']
    name = spec.get('music') if spec.get('music') in STYLES else None
    seed = spec.get('seed', 7)
    if not name:
        name = sorted(STYLES)[zlib.crc32(json.dumps(spec.get('elements', [])[:2]).encode()) % len(STYLES)]
    bpm, root, prog = STYLES[name]
    rng = np.random.default_rng(seed)
    n = int(SR * (dur + 0.5))
    drums = np.zeros((n, 2))
    bass = np.zeros((n, 2))
    music = np.zeros((n, 2))
    sfx = np.zeros((n, 2))

    els = spec['elements']
    cuts = sorted({round(e['out'], 2) for e in els if e.get('out', dur + 1) < dur})
    drop = cuts[0] if cuts else 0.0
    last = cuts[-1] if len(cuts) > 1 else dur

    beat = 60.0 / bpm
    step = beat / 4                     # 16th notes
    # align the grid so a bar starts exactly on the first scene change (the "drop")
    bar = beat * 4
    t0 = drop - np.ceil(drop / bar) * bar
    k_s, c_s = kick(), clap(rng)
    hats = [hat(rng) for _ in range(4)]
    ohat = hat(rng, True)
    i = 0
    while True:
        t = t0 + i * step
        if t >= dur:
            break
        pos16 = i % 16
        bar_i = int(np.floor((t - t0 + 1e-6) / bar))
        chord = prog[bar_i % len(prog)]
        in_break = last - 0.42 <= t < last          # short gap before the last scene
        full = t >= drop - 1e-6
        if t >= -0.01 and not in_break:
            # kick: half-time trap pattern
            if pos16 in (0, 10) or (full and pos16 in (7,) and bar_i % 2):
                place(drums, k_s, t, 0.95)
            # clap on beat 3 once the drop hits, also a lighter one in the hook
            if pos16 == 8:
                place(drums, c_s, t, 0.75 if full else 0.35)
            # hats: 8ths in the hook, 16ths + rolls after the drop
            if full:
                place(drums, hats[i % 4], t, 0.45 + 0.25 * (pos16 % 4 == 0), pan=0.25)
                if pos16 in (14,) and bar_i % 2 == 1:      # 32nd-note roll
                    place(drums, hats[1], t + step / 2, 0.38, pan=0.25)
                if pos16 == 6 and bar_i % 4 == 3:
                    place(drums, ohat, t, 0.4, pan=-0.2)
            elif pos16 % 2 == 0:
                place(drums, hats[i % 4], t, 0.38, pan=0.25)
            # 808 on the root, with a glide on the last bar of each phrase
            if pos16 in (0, 10) and t >= drop - bar - 1e-6:
                m = root - 12 + chord[0]
                g = m + 5 if (pos16 == 10 and bar_i % 4 == 3) else None
                place(bass, sub808(m, beat * (2.4 if pos16 == 0 else 1.5), glide_from=g), t, 0.9)
            # gold bell arpeggio (pentatonic) every 8th, sparser in the hook
            if pos16 % 2 == 0 and (full or pos16 % 4 == 0):
                notes = [root + 24 + x for x in (0, 3, 5, 7, 10, 12)]
                m = notes[(i // 2 * 3 + bar_i) % len(notes)]
                if rng.random() < (0.75 if full else 0.55):
                    pan = -0.35 if (i // 2) % 2 else 0.35
                    b = bell(m, 0.8)
                    place(music, b, t, 0.22, pan)
                    place(music, b, t + beat * 0.75, 0.08, -pan)       # dotted-8th echo
        # pad, one per bar
        if pos16 == 0 and t > -bar:
            p = pad([root + 12 + x for x in chord], bar + 0.25)
            place(music, p, max(t, 0) if t < 0 else t, 0.9 if full else 0.6)
        i += 1

    # sidechain the pad/bell under the kick
    kick_env = np.abs(filt(drums[:, 0], 'lowpass', 120))
    kick_env = np.convolve(kick_env, np.ones(int(SR * 0.08)) / (SR * 0.08), mode='same')
    duck = 1 - 0.55 * np.clip(kick_env / (kick_env.max() + 1e-9) * 2.2, 0, 1)
    music *= duck[:, None]

    # filter sweep in the hook: the music opens up at the drop
    if drop > 0:
        di = int(drop * SR)
        music[:di] = np.stack([filt(music[:di, c], 'lowpass', 2200) for c in range(2)], 1)

    # ---------------- sound effects on the animations
    for c in cuts:
        place(sfx, riser(rng, 0.85), c - 0.85, 0.42)
        place(sfx, whoosh(rng, 0.55), c - 0.18, 0.65)
        place(sfx, impact(rng), c + 0.02, 0.6)
    for el in els:
        a0 = el['in']
        if a0 >= dur:
            continue
        if el['kind'] == 'gold':
            place(sfx, pop(), a0 + 0.02, 0.35)
            place(sfx, bell(root + 36, 0.7), a0 + 0.05, 0.18)
            if 'count' in el:
                for j in range(9):
                    place(sfx, tick(), a0 + j * 0.12, 0.12 * (1 - j / 12), pan=0.2)
        elif el['kind'] == 'logo':
            place(sfx, chime(root), a0 + 0.05, 0.22)
        elif el.get('pill'):
            place(sfx, pop() * 0.6, a0 + 0.05, 0.25, pan=-0.1)
        elif el.get('color') == 'vio' or el.get('kick'):
            place(sfx, whoosh(rng, 0.35), a0, 0.18, pan=-0.3)

    mix = drums * 0.9 + bass * 0.85 + reverb(music, 2.2, 0.35) * 0.8 + reverb(sfx, 1.2, 0.18) * 0.9
    mix = filt(mix.T, 'highpass', 28).T
    # master: normalise loudness, soft limiter, fades
    rms = np.sqrt(np.mean(mix ** 2)) + 1e-9
    mix *= 10 ** (-14 / 20) / rms
    mix = np.tanh(mix * 1.1) * 0.89
    n_out = int(SR * dur)
    mix = mix[:n_out]
    fi, fo = int(SR * 0.04), int(SR * 1.0)
    mix[:fi] *= np.linspace(0, 1, fi)[:, None]
    mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return (np.clip(mix, -1, 1) * 32767).astype(np.int16)


def write_wav(data, path):
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


if __name__ == '__main__':
    write_wav(soundtrack(json.load(open(sys.argv[1]))), sys.argv[2])

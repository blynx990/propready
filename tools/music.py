"""Synthesize short original background tracks (royalty-free by construction) as 44.1 kHz stereo WAV."""
import sys, wave
import numpy as np

SR = 44100


def env(n, a=0.01, r=0.3):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.exp(-t / r)
    return e


def kick(n):
    t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)


def hat(n, rng):
    x = rng.standard_normal(n)
    x = np.diff(np.concatenate([[0], x]))  # crude high-pass
    return x * np.exp(-np.arange(n) / SR * 60) * 0.25


def pad(freqs, n):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.12):
            ff = f * 2 ** (det / 12)
            out += np.sin(2 * np.pi * ff * t) + 0.3 * np.sin(4 * np.pi * ff * t)
    a = np.minimum(1, t / 0.25) * np.minimum(1, (t[-1] - t) / 0.25 + 1e-9)
    return out * a / (len(freqs) * 3)


def note(m):
    return 440 * 2 ** ((m - 69) / 12)


TRACKS = {
    # name: (bpm, chord progression as MIDI root+intervals, bass roots)
    'night': (90, [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 65]]),
    'focus': (100, [[50, 53, 57, 60], [46, 50, 53, 57], [43, 46, 50, 53], [45, 48, 52, 55]]),
    'gold': (84, [[52, 55, 59, 62], [48, 52, 55, 59], [55, 59, 62, 66], [50, 54, 57, 61]]),
}


def make(name, seconds=16.0, seed=1):
    bpm, chords = TRACKS[name]
    rng = np.random.default_rng(seed)
    n = int(SR * seconds)
    L = np.zeros(n)
    beat = 60 / bpm
    bar = int(SR * beat * 4)
    # pads + bass
    for i in range(0, n, bar):
        ch = chords[(i // bar) % len(chords)]
        seg = min(bar, n - i)
        p = pad([note(m) for m in ch], seg)
        L[i:i + seg] += 0.22 * p
        t = np.arange(seg) / SR
        b = np.sin(2 * np.pi * note(ch[0] - 12) * t) * np.minimum(1, t / 0.02)
        L[i:i + seg] += 0.28 * b * (0.6 + 0.4 * np.cos(2 * np.pi * t / (beat * 2)) ** 2)
    # drums
    step = int(SR * beat / 2)
    k = kick(int(SR * 0.4))
    for j, s in enumerate(range(0, n, step)):
        pos = j % 8
        if pos in (0, 3, 4) and s + len(k) < n:
            L[s:s + len(k)] += 0.55 * k
        if pos in (2, 6):  # soft clap/snare
            sn = rng.standard_normal(int(SR * 0.18)) * np.exp(-np.arange(int(SR * 0.18)) / SR * 22) * 0.18
            e = min(n, s + len(sn)); L[s:e] += sn[:e - s]
        h = hat(int(SR * 0.08), rng)
        e = min(n, s + len(h)); L[s:e] += h[:e - s] * (1.0 if pos % 2 else 0.6)
    # simple stereo width + soft clip + fades
    R = np.roll(L, int(SR * 0.012))
    st = np.stack([L, R], axis=1)
    st = np.tanh(st * 1.4) / np.tanh(1.4)
    fade = np.ones(n)
    fi, fo = int(SR * 0.3), int(SR * 1.5)
    fade[:fi] = np.linspace(0, 1, fi)
    fade[-fo:] = np.linspace(1, 0, fo)
    st *= fade[:, None] * 0.8
    return (st * 32767).astype(np.int16)


if __name__ == '__main__':
    name, out = sys.argv[1], sys.argv[2]
    data = make(name, seed=sum(map(ord, name)))
    with wave.open(out, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(data.tobytes())

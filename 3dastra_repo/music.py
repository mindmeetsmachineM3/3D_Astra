"""Royalty-free upbeat background beat made by code (no samples, no copyright): kick, hat, bass, a bright pluck melody. Different key/tempo per seed."""
import numpy as np, wave, random
SR = 44100


def _env(n, a=.004, d=.2):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def _tone(f, n, kind="sine", d=.2):
    t = np.arange(n) / SR
    if kind == "saw":
        x = 2 * ((t * f) % 1) - 1
        x = (x + np.sin(2 * np.pi * f * t)) / 2
    else:
        x = np.sin(2 * np.pi * f * t) + .25 * np.sin(2 * np.pi * 2 * f * t)
    return x * _env(n, .003, d)


def make(total, seed, out):
    rg = random.Random(seed)
    bpm = rg.choice([104, 110, 116, 122])
    root = rg.choice([196.0, 220.0, 233.08, 246.94])          # G A A# B
    scale = [0, 2, 4, 7, 9, 12, 14, 16]                       # major pentatonic (bright)
    prog = rg.choice([[0, -3, -5, -7], [0, -5, -3, -7], [0, -3, -7, -5]])
    beat = 60 / bpm
    n = int((total + 1) * SR)
    x = np.zeros(n)
    step = beat / 2
    nstep = int(total / step) + 2
    mel = rg.choices(range(len(scale)), k=8)
    for i in range(nstep):
        s0 = int(i * step * SR)
        if s0 >= n:
            break
        bar = (i // 8) % 4
        ch = prog[bar]
        def put(sig, g):
            e = min(n, s0 + len(sig))
            x[s0:e] += sig[:e - s0] * g
        if i % 4 == 0:                                         # kick
            L = int(.22 * SR); t = np.arange(L) / SR
            put(np.sin(2 * np.pi * (45 + 90 * np.exp(-t * 28)) * t) * np.exp(-t * 11), .9)
        if i % 2 == 1:                                         # hat
            L = int(.05 * SR)
            put(np.random.RandomState(i).randn(L) * np.exp(-np.arange(L) / SR * 90), .10)
        if i % 8 == 4:                                         # clap
            L = int(.12 * SR)
            put(np.random.RandomState(i + 7).randn(L) * np.exp(-np.arange(L) / SR * 38), .16)
        if i % 2 == 0:                                         # bass
            f = root / 2 * 2 ** (ch / 12)
            put(_tone(f, int(step * 1.8 * SR), "saw", .25), .28)
        if i % 8 == 0:                                         # warm chord
            for k in (0, 4, 7):
                put(_tone(root * 2 ** ((ch + k) / 12), int(beat * 3.5 * SR), "sine", .9), .05)
        if i % 2 == 0 or rg.random() < .35:                    # pluck melody
            deg = mel[(i + bar) % len(mel)]
            f = root * 2 * 2 ** ((ch + scale[deg]) / 12)
            put(_tone(f, int(.35 * SR), "sine", .16), .12)
    x = x[:int(total * SR)]
    x /= max(np.abs(x).max(), 1e-6) / .85
    fade = int(.8 * SR)
    x[-fade:] *= np.linspace(1, 0, fade)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    return out

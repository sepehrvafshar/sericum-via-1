"""Original trailer music + game SFX, synthesised from scratch with numpy (no samples, no third-party music).

usage: python music.py sv1|sv2 events.json out.wav
The score follows a 120 BPM grid; SFX are placed at the real event times logged while recording.
"""
import json, sys, wave
import numpy as np

SR = 48000
BEAT = 0.5           # 120 BPM
E8 = BEAT / 2        # eighth note
rng = np.random.default_rng(7)


def hz(m): return 440.0 * 2 ** ((m - 69) / 12)


class Mix:
    def __init__(self, dur):
        self.L = np.zeros(int(SR * (dur + 2))); self.R = np.zeros_like(self.L); self.dur = dur

    def add(self, t, sig, gain=1.0, pan=0.0):
        i = int(t * SR)
        if i < 0: sig = sig[-i:]; i = 0
        n = min(len(sig), len(self.L) - i)
        if n <= 0: return
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        self.L[i:i + n] += sig[:n] * gain * l * 1.414; self.R[i:i + n] += sig[:n] * gain * r * 1.414

    def write(self, path, fade_out=None):
        n = int(SR * self.dur); L, R = self.L[:n], self.R[:n]
        if fade_out:
            k = int(SR * fade_out); ramp = np.linspace(1, 0, k) ** 1.6; L[-k:] *= ramp; R[-k:] *= ramp
        st = np.stack([L, R], 1)
        st = np.tanh(st * 1.15) / np.tanh(1.15)               # soft limiter
        st *= 0.93 / max(1e-9, np.abs(st).max())
        fi = int(SR * 0.02); st[:fi] *= np.linspace(0, 1, fi)[:, None]
        with wave.open(path, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((st * 32767).astype('<i2').tobytes())


def env(n, a=0.004, d=0.08, s=0.6, r=0.05, length=None):
    t = np.arange(n) / SR; length = length or n / SR
    e = np.where(t < a, t / a, s + (1 - s) * np.exp(-(t - a) / max(d, 1e-4)))
    rel = np.clip((length - t) / r, 0, 1) if r > 0 else 1
    return e * rel


def osc(kind, f, dur, duty=0.5, vib=0.0, vib_rate=5.5, glide=None):
    n = int(SR * dur); t = np.arange(n) / SR
    fr = np.full(n, f) if glide is None else np.geomspace(f, glide, n)
    if vib: fr = fr * (1 + vib * np.sin(2 * np.pi * vib_rate * t) * np.clip(t / 0.25, 0, 1))
    ph = np.cumsum(fr) / SR
    if kind == 'sq': return np.where((ph % 1) < duty, 1.0, -1.0)
    if kind == 'tri': return 2 * np.abs(2 * (ph % 1) - 1) - 1
    if kind == 'saw': return 2 * (ph % 1) - 1
    return np.sin(2 * np.pi * ph)


def noise(dur, color=0.0):
    n = int(SR * dur); x = rng.standard_normal(n)
    if color > 0:  # simple one-pole low-pass
        y = np.empty(n); a = color; acc = 0.0
        for i in range(n): acc = a * acc + (1 - a) * x[i]; y[i] = acc
        return y / (np.abs(y).max() + 1e-9)
    return x / 3


def lp(x, a):
    """vectorised-ish one pole low-pass via cumulative filter (scipy-free)."""
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc = a * acc + (1 - a) * x[i]; y[i] = acc
    return y


def pluck(f, dur, bright=0.5, decay=0.996):
    """Karplus-Strong string (saz-like)."""
    n = int(SR * dur); P = max(2, int(SR / f)); y = np.zeros(n + P + 1)
    y[:P + 1] = rng.uniform(-1, 1, P + 1) * (0.5 + bright / 2)
    y[:P + 1] = y[:P + 1] - y[:P + 1].mean()
    k = P + 1
    while k < len(y):
        e = min(k + P, len(y)); idx = np.arange(k, e)
        y[idx] = decay * (bright * y[idx - P] + (1 - bright) * 0.5 * (y[idx - P] + y[idx - P - 1]))
        k = e
    out = y[P + 1:P + 1 + n]
    return out * env(len(out), a=0.001, d=dur, s=0.0, r=0.03)


# ---------------------------------------------------------------- drums
def kick(chip=True):
    d = 0.22; s = osc('sin' if not chip else 'tri', 150, d, glide=42); return s * env(len(s), a=0.001, d=0.09, s=0, r=0.02)
def snare(chip=True):
    d = 0.16; s = noise(d) * 1.6 + 0.4 * osc('tri', 190, d); return s * env(len(s), a=0.001, d=0.05, s=0, r=0.02)
def hat(open_=False):
    d = 0.12 if open_ else 0.04; s = noise(d); s = s - np.concatenate([[0], s[:-1]]) * 0.9
    return s * env(len(s), a=0.0005, d=0.05 if open_ else 0.012, s=0, r=0.01)
def crash():
    d = 1.6; s = noise(d); s = s - np.concatenate([[0], s[:-1]]) * 0.7; return s * env(len(s), a=0.001, d=0.5, s=0, r=0.2)
def doum():
    d = 0.35; s = osc('sin', 95, d, glide=60) + 0.25 * noise(d) * env(int(SR * d), d=0.01, s=0, r=0)
    return s * env(len(s), a=0.001, d=0.16, s=0, r=0.05)
def tek():
    d = 0.09; s = noise(d) * 0.8 + 0.5 * osc('sin', 1850, d) + 0.3 * osc('sin', 2900, d); return s * env(len(s), a=0.0005, d=0.018, s=0, r=0.01)
def ka():
    d = 0.06; s = noise(d) * 0.7 + 0.3 * osc('sin', 1400, d); return s * env(len(s), a=0.0005, d=0.01, s=0, r=0.01)


# ---------------------------------------------------------------- note helpers
def chip_note(m, dur, duty=0.25, vib=0.0, a=0.003, d=0.12, s=0.55, r=0.04):
    x = osc('sq', hz(m), dur, duty=duty, vib=vib); return x * env(len(x), a=a, d=d, s=s, r=r, length=dur)
def tri_note(m, dur):
    x = osc('tri', hz(m), dur); return x * env(len(x), a=0.002, d=0.1, s=0.75, r=0.03, length=dur)
def ney(m, dur):
    x = osc('sin', hz(m), dur, vib=0.006, vib_rate=5) + 0.18 * osc('sin', hz(m) * 2, dur, vib=0.006, vib_rate=5) + 0.06 * osc('sin', hz(m) * 3, dur)
    br = noise(dur) * 0.06; x = x + br
    return x * env(len(x), a=0.06, d=0.3, s=0.8, r=0.12, length=dur)
def bell(m, dur=0.9):
    t = np.arange(int(SR * dur)) / SR; f = hz(m)
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 9) + 0.25 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 14)
    return x * np.exp(-t * 4.5) * np.clip(t / 0.002, 0, 1)
def pad(ms, dur, kind='saw', a=0.4, r=0.6, cut=0.985):
    x = sum(osc(kind, hz(m), dur, vib=0.002, vib_rate=0.3 + 0.1 * i) for i, m in enumerate(ms)) / len(ms)
    x = lp(x, cut) * 3; return x * env(len(x), a=a, d=1, s=1, r=r, length=dur)


def seq(mix, t0, notes, step, fn, gain, pan=0.0):
    """notes: list of midi / None (rest) / '-' (tie)."""
    i = 0
    while i < len(notes):
        m = notes[i]
        if m is None or m == '-': i += 1; continue
        L = 1
        while i + L < len(notes) and notes[i + L] == '-': L += 1
        mix.add(t0 + i * step, fn(m, L * step * 0.95), gain, pan); i += L


# ================================================================ SV1: chiptune, D Hijaz
def sv1(events, dur):
    mx = Mix(dur)
    D, Eb, Fs, G, A, Bb, C = 62, 63, 66, 67, 69, 70, 72
    chords = {'D': [62, 66, 69], 'Eb': [63, 67, 70], 'C': [60, 63, 67], 'G': [55, 58, 62]}
    loop = ['D', 'Eb', 'C', 'D']
    _ = None
    melA = [74, '-', 72, 70, 69, '-', 66, 69,  70, '-', 69, 67, 70, '-', 72, '-',  72, 70, 67, '-', 63, '-', 67, 70,  69, '-', '-', 66, 62, '-', '-', '-']
    melA2 = melA[:24] + [69, 70, 72, 74, '-', '-', '-', _]
    melB = [81, '-', 79, 78, '-', 79, 81, '-',  82, '-', 81, 79, '-', 75, 79, '-',  84, '-', 82, 79, '-', 75, 72, '-',  81, 79, 78, 75, 74, '-', '-', _]
    melB2 = melB[:24] + [78, 79, 81, 82, 84, '-', 86, '-']
    START = 6.0
    # --- intro 0..6: shimmering arpeggio + rising sweep
    for b in range(3):
        for k in range(16):
            m = [62, 66, 69, 74][k % 4] + (12 if b == 2 and k >= 8 else 0)
            g = 0.05 + 0.03 * b
            mx.add(b * 2 + k * 0.125, chip_note(m, 0.11, duty=0.125, d=0.05, s=0.3), g, -0.3)
        mx.add(b * 2, tri_note(38, 1.9), 0.22)
    sw = osc('sq', hz(50), 1.0, duty=0.5, glide=hz(86)); mx.add(4.6, sw * env(len(sw), a=0.6, d=1, s=1, r=0.05), 0.05, 0.2)
    # --- main body: bars of 2 s from 6 s to 62 s (28 bars)
    sections = ['A'] * 8 + ['B'] * 8 + ['A2'] * 8 + ['C'] * 4
    for bar, sec in enumerate(sections):
        t = START + bar * 2; ch = loop[bar % 4]; root = chords[ch][0]
        # bass
        bl = [root - 24, root - 24, root - 12, root - 24, root - 24, root - 12, root - 17, root - 12]
        for k, m in enumerate(bl): mx.add(t + k * E8, tri_note(m, E8 * 0.9), 0.34)
        # drums
        for k in range(4):
            if k in (0, 2): mx.add(t + k * BEAT, kick(), 0.55)
            if k in (1, 3): mx.add(t + k * BEAT, snare(), 0.32)
        if sec in ('B', 'C'): mx.add(t + 2.5 * BEAT, kick(), 0.4)
        hats = 16 if sec == 'C' else 8
        for k in range(hats): mx.add(t + k * (2 / hats), hat(k % 4 == 2 and hats == 8), 0.12 if k % 2 == 0 else 0.07, 0.4)
        if sec == 'C' and bar == 27:
            for k in range(8): mx.add(t + 1 + k * 0.125, snare(), 0.12 + 0.03 * k)
        # arpeggio layer
        if sec in ('B', 'C', 'A2'):
            for k in range(16):
                m = chords[ch][k % 3] + 12 + (12 if (k // 3) % 2 and sec == 'C' else 0)
                mx.add(t + k * 0.125, chip_note(m, 0.1, duty=0.125, d=0.04, s=0.25), 0.05 if sec == 'A2' else 0.07, -0.45)
        # chord stabs on A sections
        if sec in ('A', 'A2'):
            for k in (1, 3):
                for m in chords[ch]: mx.add(t + k * BEAT + E8, chip_note(m + 12, 0.12, duty=0.5, d=0.04, s=0.2), 0.03, -0.2)
    # melodies, 4-bar phrases
    def phrase(bar0, mel, oct_=0, gain=0.11):
        seq(mx, START + bar0 * 2, [m + oct_ if isinstance(m, int) else m for m in mel], E8, lambda m, d: chip_note(m, d, duty=0.25, vib=0.004), gain, 0.25)
    phrase(0, melA); phrase(4, melA2); phrase(8, melB); phrase(12, melB2)
    phrase(16, melA); phrase(20, melA2)
    phrase(24, melA, 12, 0.1); seq(mx, START + 24 * 2, melA, E8, lambda m, d: chip_note(m, d, duty=0.5), 0.05, -0.2)
    # --- outro from 62: fanfare and held chord
    fan = [62, 66, 69, 74, 78, 81]
    for k, m in enumerate(fan): mx.add(62 + k * 0.1, chip_note(m, 0.5 if k < 5 else 1.4, duty=0.25), 0.1, 0.2)
    mx.add(62, crash(), 0.35)
    mx.add(62, kick(), 0.6)
    for m in [62, 66, 69, 74]: mx.add(62.6, chip_note(m, 5.2, duty=0.5, d=0.6, s=0.45, r=1.2), 0.06, -0.1)
    mx.add(62.6, tri_note(38, 5.2), 0.3)
    seq(mx, 63.0, [74, '-', 72, 70, 69, '-', 66, 69, 74, '-', '-', '-', '-', '-', '-', '-'], E8, lambda m, d: chip_note(m, d, duty=0.25, vib=0.006), 0.09, 0.25)
    for k in range(10): mx.add(62.6 + k * 0.125, chip_note([74, 78, 81, 86][k % 4], 0.1, duty=0.125, s=0.2), 0.04, -0.4)
    sfx_chip(mx, events)
    mx.write(sys.argv[3], fade_out=1.6)


def sfx_chip(mx, events):
    last_click = -1
    for e in events:
        t, ty = e['t'], e['type']
        if ty == 'click' and t - last_click > 0.15:
            mx.add(t, chip_note(96, 0.025, duty=0.5, d=0.01, s=0), 0.06, 0.1); last_click = t
        elif ty == 'blip':
            mx.add(t, chip_note(84, 0.05, duty=0.5, d=0.02, s=0), 0.05)
        elif ty == 'start':  # insert-coin style two-note
            mx.add(t, chip_note(83, 0.08, duty=0.5, s=0.7), 0.12); mx.add(t + 0.08, chip_note(88, 0.35, duty=0.5, d=0.2, s=0.3), 0.12)
        elif ty == 'wipe':
            s = osc('sq', hz(90), 0.6, duty=0.5, glide=hz(50)); mx.add(t, s * env(len(s), d=0.3, s=0.2, r=0.1), 0.05)
            mx.add(t + 0.7, crash(), 0.25)
        elif ty == 'headline':
            mx.add(t + 0.2, chip_note(81, 0.06, duty=0.125, s=0.3), 0.04, -0.3); mx.add(t + 0.27, chip_note(86, 0.1, duty=0.125, s=0.3), 0.04, -0.3)
        elif ty == 'toast':
            for k, m in enumerate([74, 78, 81, 86]): mx.add(t + k * 0.07, chip_note(m + 12, 0.16 if k < 3 else 0.5, duty=0.5, d=0.1, s=0.4), 0.09, 0.3)
        elif ty == 'quest':
            mx.add(t + 0.35, chip_note(91, 0.25, duty=0.5, d=0.1, s=0.3), 0.05, -0.2)
        elif ty == 'stat':
            k, d = e['k'], e['d']
            if k == 'coins' and d < 0:
                mx.add(t, chip_note(83, 0.06, duty=0.5, s=0.7), 0.08, 0.2); mx.add(t + 0.06, chip_note(88, 0.25, duty=0.5, d=0.1, s=0.3), 0.08, 0.2)
            elif d > 0: mx.add(t + 0.03, chip_note(79, 0.05, duty=0.25), 0.05); mx.add(t + 0.08, chip_note(84, 0.08, duty=0.25), 0.05)
            elif k == 'health':
                s = osc('sq', hz(55), 0.25, duty=0.5, glide=hz(40)); mx.add(t, s * env(len(s), d=0.1, s=0.3, r=0.05), 0.06)
        elif ty == 'score':
            for k in range(25): mx.add(t + k * 0.06, chip_note(72 + int(k * 0.8), 0.04, duty=0.125, s=0), 0.05)
        elif ty == 'scoreDone':
            for m in [74, 78, 81, 86]: mx.add(t, chip_note(m, 0.7, duty=0.5, d=0.3, s=0.3), 0.06)
            mx.add(t, crash(), 0.3)


# ================================================================ SV2: Anatolian, A Hicaz, saz + ney + darbuka
def sv2(events, dur):
    mx = Mix(dur)
    # A Hicaz: A Bb C# D E F G
    A3 = 57
    chords = {'A': [57, 61, 64], 'Bb': [58, 62, 65], 'Gm': [55, 58, 62], 'Dm': [50, 53, 57]}
    loop = ['A', 'Bb', 'Gm', 'A']
    START = 6.0
    _ = None
    # ney / saz melody material (eighths)
    melA = [69, '-', 70, 73, 74, '-', 73, 70,  70, '-', '-', 69, 70, 74, 73, 70,  67, '-', 69, 70, 67, '-', 65, 64,  69, '-', '-', '-', _, _, _, _]
    melA2 = melA[:24] + [64, 65, 67, 69, 70, '-', 73, 69]
    melB = [76, '-', 74, 73, 74, '-', 76, 77,  77, '-', 76, 74, 73, '-', 70, '-',  74, 73, 70, 69, 70, '-', 67, '-',  69, '-', '-', 73, 76, '-', '-', _]
    melB2 = melB[:24] + [69, 70, 73, 74, 76, '-', 81, '-']
    # intro 0..6: drone + free ney phrase + saz tremolo
    mx.add(0.0, pad([45, 52, 57], 6.4, kind='saw', a=1.5, r=0.6, cut=0.99), 0.12)
    seq(mx, 0.4, [69, '-', '-', 70, '-', 73, '-', '-', '-', 74, '-', '-', 73, 70, '-', '-', 69, '-', '-', '-', '-', '-'], E8, ney, 0.16, 0.2)
    for k in range(10): mx.add(3.6 + k * 0.1, pluck(hz(57 + (k % 2) * 12), 0.3, bright=0.6), 0.06 + 0.01 * k, -0.3)
    sections = ['A'] * 8 + ['B'] * 8 + ['A2'] * 8 + ['C'] * 4
    for bar, sec in enumerate(sections):
        t = START + bar * 2; ch = loop[bar % 4]; root = chords[ch][0]
        # darbuka: maqsum D t t D t (8ths: D . t t D . t .)
        pat = ['D', None, 'T', 'k', 'D', None, 'T', None] if sec in ('A', 'A2') else ['D', 'k', 'T', 'k', 'D', 'D', 'T', 'k']
        for half in range(2):
            for k, p in enumerate(pat):
                tt = t + half * 1.0 + k * 0.125
                if p == 'D': mx.add(tt, doum(), 0.6)
                elif p == 'T': mx.add(tt, tek(), 0.22, 0.25)
                elif p == 'k': mx.add(tt, ka(), 0.1, -0.25)
        if sec == 'C':
            for k in range(16): mx.add(t + k * 0.125, ka(), 0.07, 0.4)
        # bass (low saz / plucked)
        for k, m in enumerate([root - 12, None, root - 12, root - 5, root - 12, None, root, root - 5]):
            if m: mx.add(t + k * E8, pluck(hz(m), 0.4, bright=0.3, decay=0.995), 0.45, -0.05)
        # saz strum pattern on chord tones
        if sec != 'A' or bar >= 4:
            for k in range(8):
                for j, m in enumerate(chords[ch]):
                    if k in (0, 3, 6) or sec in ('B', 'C'):
                        mx.add(t + k * E8 + j * 0.012, pluck(hz(m + 12), 0.35, bright=0.55), 0.05 if k not in (0, 3, 6) else 0.08, -0.35)
        # warm drone pad
        mx.add(t, pad([m - 12 for m in chords[ch]], 2.05, kind='saw', a=0.25, r=0.25, cut=0.992), 0.06)
    def phrase(bar0, mel, fn, gain, oct_=0, pan=0.2):
        seq(mx, START + bar0 * 2, [m + oct_ if isinstance(m, int) else m for m in mel], E8, fn, gain, pan)
    saz = lambda m, d: pluck(hz(m), max(d, 0.35), bright=0.65)
    phrase(0, melA, saz, 0.16); phrase(4, melA2, saz, 0.16)
    phrase(8, melB, ney, 0.15); phrase(8, melB, saz, 0.07, -12, -0.2); phrase(12, melB2, ney, 0.15); phrase(12, melB2, saz, 0.07, -12, -0.2)
    phrase(16, melA, ney, 0.13); phrase(16, melA, saz, 0.1); phrase(20, melA2, ney, 0.13); phrase(20, melA2, saz, 0.1)
    phrase(24, melB, ney, 0.15, 0); phrase(24, melB, saz, 0.1, -12)
    # outro from 62
    mx.add(62, doum(), 0.8); mx.add(62, crash(), 0.18)
    for k, m in enumerate([57, 61, 64, 69, 73, 76]): mx.add(62 + k * 0.08, pluck(hz(m), 2.5, bright=0.6), 0.12, -0.2 + k * 0.08)
    mx.add(62.2, pad([45, 52, 57, 61, 64], 8.0, kind='saw', a=0.6, r=2.0, cut=0.99), 0.14)
    seq(mx, 62.8, [69, '-', 70, 73, 74, '-', 73, 70, 69, '-', '-', '-', '-', '-', '-', '-'], E8, ney, 0.16, 0.2)
    sfx_soft(mx, events)
    mx.write(sys.argv[3], fade_out=2.0)


def sfx_soft(mx, events):
    last_click = -1
    for e in events:
        t, ty = e['t'], e['type']
        if ty == 'click' and t - last_click > 0.15:
            mx.add(t, ka(), 0.1, 0.1); last_click = t
        elif ty == 'blip': mx.add(t, pluck(hz(81), 0.2, bright=0.7), 0.05)
        elif ty == 'key': mx.add(t, ka(), 0.06, 0.2)
        elif ty == 'start': mx.add(t, bell(81), 0.16); mx.add(t + 0.1, bell(88), 0.16)
        elif ty == 'wipe':
            s = noise(0.9) * env(int(SR * 0.9), a=0.4, d=1, s=1, r=0.4); mx.add(t - 0.1, lp(s, 0.9), 0.25)
        elif ty == 'headline': mx.add(t + 0.25, bell(93, 0.6), 0.025, -0.3)
        elif ty == 'toast':
            for k, m in enumerate([81, 85, 88, 93]): mx.add(t + k * 0.08, bell(m, 1.1), 0.09, 0.3)
        elif ty == 'quest': mx.add(t + 0.35, bell(88, 0.8), 0.06, -0.2)
        elif ty == 'stat':
            k, d = e['k'], e['d']
            if k == 'coins' and d > 0:
                for j in range(3): mx.add(t + j * 0.06, bell(93 + 3 * j, 0.5), 0.07, 0.2)
            elif k == 'coins' and d < 0: mx.add(t, bell(86, 0.5), 0.07, 0.2); mx.add(t + 0.07, bell(81, 0.5), 0.07, 0.2)
            elif d > 0: mx.add(t + 0.03, bell(88, 0.4), 0.05)
        elif ty == 'score':
            for k in range(22): mx.add(t + k * 0.068, pluck(hz(69 + [0, 1, 4, 5, 7, 8, 10, 12][k % 8] + 12 * (k // 8)), 0.25, bright=0.7), 0.06)
        elif ty == 'scoreDone':
            for m in [69, 73, 76, 81]: mx.add(t, bell(m + 12, 1.4), 0.07)
            mx.add(t, crash(), 0.15)


if __name__ == '__main__':
    ev = json.load(open(sys.argv[2]))
    dur = next((e['t'] for e in ev if e['type'] == 'end'), 68.0)
    {'sv1': sv1, 'sv2': sv2}[sys.argv[1]](ev, dur)
    print('wrote', sys.argv[3], round(dur, 2), 's')

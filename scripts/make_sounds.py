"""Synthesise the app's UI sounds into app/assets/sounds (no external assets). Run: python scripts/make_sounds.py

Design: soft, short, warm. Wooden/marimba-like tones (not bells or beeps), a low-pass on everything, quiet taps,
and a clear difference between right (bright, rising), wrong (muted, falling) and finished (a warm chord).
"""
import math
import random
import struct
import wave
from pathlib import Path

RATE = 44100
OUT = Path(__file__).resolve().parent.parent / "app" / "assets" / "sounds"
TAU = 2 * math.pi
rnd = random.Random(7)


def lowpass(x, cutoff):
    a = 1 - math.exp(-TAU * cutoff / RATE)
    y, out = 0.0, []
    for v in x:
        y += a * (v - y)
        out.append(y)
    return out


def tone(freq, dur, vol=0.5, decay=9.0, attack=0.003, partials=((1, 1.0),), glide_to=None):
    n = int(RATE * dur)
    out, phase = [], [0.0] * len(partials)
    for i in range(n):
        t = i / RATE
        f = freq if glide_to is None else freq + (glide_to - freq) * min(1, t / dur)
        env = min(1.0, t / attack) * math.exp(-decay * t)
        s = 0.0
        for j, (k, a) in enumerate(partials):
            phase[j] += TAU * f * k / RATE
            s += a * math.sin(phase[j])
        out.append(vol * env * s)
    return out


# A marimba-like note: a strong fundamental plus the inharmonic 4x partial that decays fast.
def marimba(freq, dur=0.5, vol=0.5, decay=7.0):
    return tone(freq, dur, vol, decay=decay, attack=0.002, partials=((1, 1.0), (4.0, 0.22), (9.2, 0.05)))


def noise(dur, vol=0.5, decay=60.0):
    return [vol * math.exp(-decay * (i / RATE)) * rnd.uniform(-1, 1) for i in range(int(RATE * dur))]


def mix(parts):
    length = max(start + len(s) for start, s in parts)
    buf = [0.0] * length
    for start, s in parts:
        for i, v in enumerate(s):
            buf[start + i] += v
    return buf


def at(sec):
    return int(RATE * sec)


def save(name, samples, gain=0.8):
    peak = max(1e-9, max(abs(v) for v in samples))
    scale = gain / peak
    fade = int(RATE * 0.015)
    for i in range(fade):
        samples[-1 - i] *= i / fade
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v * scale)) * 32767)) for v in samples))


# tap: a soft "thock", like a finger on wood
save("tap", mix([(0, lowpass(noise(0.03, 0.5, 140), 1800)), (0, tone(190, 0.06, 0.8, decay=70))]), 0.55)
# select: a light, dry tick for choosing an option or ticking a box
save("select", lowpass(tone(880, 0.07, 0.6, decay=55, partials=((1, 1.0), (2, 0.2))), 3500), 0.5)
# flip: a short airy swish for turning a card or a page
save("flip", lowpass([v * (0.4 + 0.6 * math.sin(math.pi * i / (RATE * 0.12))) for i, v in enumerate(noise(0.12, 0.7, 6))], 2600), 0.45)
# reveal: a small rising "bloop" when a hint or an answer opens
save("reveal", lowpass(tone(420, 0.16, 0.7, decay=14, glide_to=760), 3000), 0.55)
# correct: two bright marimba notes, a fifth apart, rising
save("correct", mix([(0, marimba(784, 0.45, 0.6)), (at(0.085), marimba(1175, 0.7, 0.7, decay=5.5))]), 0.8)
# wrong: a muted low note that sags; clear but never harsh
save("wrong", lowpass(tone(247, 0.28, 0.8, decay=10, glide_to=196, partials=((1, 1.0), (2, 0.12))), 1400), 0.6)
# locked: two dull knocks ("not yet")
save("locked", mix([(0, tone(150, 0.07, 0.8, decay=60)), (at(0.09), tone(130, 0.09, 0.8, decay=55))]), 0.55)
# record start / stop: a small up-blip and a small down-blip
save("rec_start", mix([(0, marimba(660, 0.18, 0.5, decay=14)), (at(0.07), marimba(990, 0.25, 0.55, decay=11))]), 0.6)
save("rec_stop", mix([(0, marimba(990, 0.18, 0.5, decay=14)), (at(0.07), marimba(660, 0.25, 0.55, decay=11))]), 0.6)
# complete: a warm rising arpeggio that blooms into a soft major chord
chord = [(at(0.40), marimba(f, 1.3, 0.35, decay=3.2)) for f in (523, 659, 784, 1047)]
pad = (at(0.38), lowpass(tone(523, 1.4, 0.25, decay=2.6, attack=0.08, partials=((1, 1.0), (2, 0.4), (3, 0.2))), 2200))
save("complete", mix([(0, marimba(392, 0.5, 0.5)), (at(0.11), marimba(523, 0.5, 0.5)), (at(0.22), marimba(659, 0.5, 0.55)), (at(0.33), marimba(784, 0.6, 0.6)), *chord, pad]), 0.85)
print("ok")

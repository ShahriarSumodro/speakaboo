"""Synthesise the app's tiny UI sounds (tap, correct, wrong, complete) into app/assets/sounds. No external assets."""
import math
import struct
import wave
from pathlib import Path

RATE = 44100
OUT = Path(__file__).resolve().parent.parent / "app" / "assets" / "sounds"


def note(freq, dur, vol=0.5, attack=0.004, decay=6.0, partials=((1, 1.0), (2, 0.28), (3, 0.1))):
    n = int(RATE * dur)
    out = []
    for i in range(n):
        t = i / RATE
        env = min(1.0, t / attack) * math.exp(-decay * t)
        s = sum(a * math.sin(2 * math.pi * freq * k * t) for k, a in partials)
        out.append(vol * env * s)
    return out


def mix(parts):
    length = max(start + len(s) for start, s in parts)
    buf = [0.0] * length
    for start, s in parts:
        for i, v in enumerate(s):
            buf[start + i] += v
    return buf


def save(name, samples):
    peak = max(1e-9, max(abs(v) for v in samples))
    scale = min(1.0, 0.85 / peak)
    fade = int(RATE * 0.01)
    for i in range(fade):  # no clicks at the end
        samples[-1 - i] *= i / fade
    with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v * scale)) * 32767)) for v in samples))


at = lambda sec: int(RATE * sec)
# tap: a soft, dry wooden tick
save("tap", note(1500, 0.05, 0.5, attack=0.001, decay=80, partials=((1, 1.0), (2.4, 0.35))))
# correct: a bright two-note rise (a "ding-ding" up a fifth)
save("correct", mix([(0, note(784, 0.35, 0.5, decay=7)), (at(0.09), note(1175, 0.5, 0.55, decay=6))]))
# wrong: a gentle low note stepping down; clear but never harsh
save("wrong", mix([(0, note(330, 0.22, 0.45, decay=9, partials=((1, 1.0), (2, 0.15)))), (at(0.1), note(262, 0.3, 0.45, decay=8, partials=((1, 1.0), (2, 0.15))))]))
# complete: a rising major arpeggio with a shimmering top note
save("complete", mix([(at(0.0), note(523, 0.5, 0.45, decay=5)), (at(0.11), note(659, 0.5, 0.45, decay=5)), (at(0.22), note(784, 0.55, 0.45, decay=5)), (at(0.36), note(1047, 1.0, 0.55, decay=3.2)), (at(0.36), note(1568, 1.0, 0.18, decay=3.5))]))
print("ok")

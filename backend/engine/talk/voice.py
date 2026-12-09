"""
Character voices. A voice spec is a provider voice, optionally with a pitch factor: "hannah@1.4".

A pitch above 1 makes the voice higher and a little quicker (resampling), which gives small, squeaky creature
characters a voice that sounds like them without a separate voice model. Provider voices are never invented;
this only reshapes the audio the provider returned.
"""

import array
import io
import wave
from typing import Any

MAX_PITCH = 2.0
MIN_PITCH = 0.6


def split_voice(spec: str) -> tuple[str, float]:
    """"hannah@1.4" -> ("hannah", 1.4); "hannah" -> ("hannah", 1.0)."""
    base, _, pitch = spec.partition("@")
    try:
        factor = float(pitch) if pitch else 1.0
    except ValueError:
        factor = 1.0
    return base, max(MIN_PITCH, min(MAX_PITCH, factor))


def pitch_shift_wav(wav_bytes: bytes, factor: float) -> bytes:
    """Resample a PCM16 WAV so it plays `factor` times faster and that much higher. Returns the input if it cannot."""
    if abs(factor - 1.0) < 0.01:
        return wav_bytes
    try:
        with wave.open(io.BytesIO(wav_bytes)) as w:
            if w.getsampwidth() != 2:
                return wav_bytes
            channels, rate, raw = w.getnchannels(), w.getframerate(), w.readframes(w.getnframes())
    except (wave.Error, EOFError):
        return wav_bytes
    src = array.array("h")
    src.frombytes(raw[: len(raw) // 2 * 2])
    frames = len(src) // channels
    if frames < 2:
        return wav_bytes
    out_frames = int(frames / factor)
    out = array.array("h")
    for i in range(out_frames):
        pos = i * factor
        j = int(pos)
        frac = pos - j
        k = min(j + 1, frames - 1)
        for ch in range(channels):
            a, b = src[j * channels + ch], src[k * channels + ch]
            out.append(int(a + (b - a) * frac))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(out.tobytes())
    return buf.getvalue()


def normalize_wav(wav_bytes: bytes) -> bytes:
    """Rewrite a WAV with a correct header.

    Some TTS services stream WAVs whose header says "unknown length" (0xFFFFFFFF). Players cope, but anything that
    reads the length (the character's timeline) would think the clip lasts about 25 hours.
    """
    try:
        with wave.open(io.BytesIO(wav_bytes)) as w:
            params = w.getparams()
            frames = w.readframes(w.getnframes())  # reads only what is really there
    except (wave.Error, EOFError):
        return wav_bytes
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setnchannels(params.nchannels)
        out.setsampwidth(params.sampwidth)
        out.setframerate(params.framerate)
        out.writeframes(frames)
    return buf.getvalue()


async def say(tts: Any, text: str, voice_spec: str) -> bytes:
    """Synthesize text in a character's voice (provider voice plus optional pitch) and return a well-formed WAV."""
    base, pitch = split_voice(voice_spec)
    result = await tts.synthesize(text, base)
    return pitch_shift_wav(normalize_wav(result.audio), pitch)

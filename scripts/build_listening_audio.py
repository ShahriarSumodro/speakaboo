"""Pre-build every Listening part's audio ONCE (run before release, or after adding content).

Usage: python scripts/build_listening_audio.py [--force]

Groq's TTS allows roughly 1,200 characters per minute on the free tier, so this paces itself and
retries on rate limits. Output: backend/audio/listening/<test_id>_part<N>.wav (git-ignored; ship it
with the server or upload to storage). Fails loudly if any part cannot be built.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("TEST_MODE", "false")

from backend.engine.ielts_listening import LISTENING_DATA_DIR, build_listening_part_audio, listening_audio_path  # noqa: E402
from backend.providers.base import RateLimitError  # noqa: E402
from backend.providers.registry import get_ai_switchboard  # noqa: E402


async def main(force: bool) -> int:
    voice = get_ai_switchboard().voice
    failures = 0
    for test_file in sorted(LISTENING_DATA_DIR.glob("listen_set_*.json")):
        data = json.loads(test_file.read_text(encoding="utf-8"))
        for part in data["parts"]:
            n = part["part_number"]
            target = listening_audio_path(test_file.stem, n)
            if target.exists() and not force:
                print(f"skip   {target.name} (exists)")
                continue
            for attempt in range(1, 8):
                try:
                    out = await build_listening_part_audio(test_file.stem, n, voice, force=True)
                    print(f"built  {out.name} ({out.stat().st_size // 1024} KB)")
                    break
                except RateLimitError as exc:
                    wait = max(30.0, float(exc.retry_after or 60.0))
                    print(f"rate-limited on {target.name}; waiting {wait:.0f}s (attempt {attempt})")
                    await asyncio.sleep(wait)
                except Exception as exc:  # report and continue with next part
                    print(f"FAILED {target.name}: {exc}")
                    failures += 1
                    break
            else:
                print(f"FAILED {target.name}: still rate-limited after retries")
                failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main("--force" in sys.argv)))

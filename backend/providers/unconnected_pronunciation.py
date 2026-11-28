"""
Unconnected pronunciation socket.

Returned when PRONUNCIATION_PROVIDER=none so all Speaking reports honestly
communicate that pronunciation is not scored and excluded from band estimates.
"""

from backend.providers.base import PronunciationProvider, PronunciationResult


class UnconnectedPronunciationProvider(PronunciationProvider):
    """Socket placeholder until a real pronunciation assessment provider is configured."""

    async def score(
        self,
        audio: bytes,
        reference_text: str = "",
        language: str = "en",
        format: str = "wav",
    ) -> PronunciationResult:
        return PronunciationResult(
            scored=False,
            overall_score=None,
            phoneme_accuracy=None,
            fluency_score=None,
            prosody_score=None,
            note="Pronunciation not scored — speaking estimate excludes pronunciation.",
            word_scores=[],
        )

    @property
    def is_connected(self) -> bool:
        return False

    @property
    def name(self) -> str:
        return "unconnected_pronunciation"

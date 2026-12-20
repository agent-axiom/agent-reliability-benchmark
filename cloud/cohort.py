"""Explicit publication manifest. Never select models automatically by score."""

from .protocol import RATES

COHORT = tuple(m for m, rate in RATES.items() if rate.provider in ("openai", "zai"))
REF = "v0.2.1-rc.1"
NOTICE_EN = "**Preview · 4 of 6 planned models.** The QwenCloud pair is pending API access and has no score. "
NOTICE_RU = "**Предварительная публикация · 4 из 6 моделей.** Две модели QwenCloud ожидают доступа к API и пока не оценены. "

"""Pluggable LLM layer used only for *phrasing* — never for money math or
compliance decisions (those stay deterministic Python; see the Guardrail and
Compliance Wrapper modules). This keeps Hemara's AI-accountability surface
small: if the LLM is wrong, the worst case is an awkwardly-worded sentence,
never a wrong number or a compliance bypass.

Uses the official Anthropic SDK (`anthropic`), never raw HTTP. Falls back to
deterministic template phrasing automatically when no ANTHROPIC_API_KEY is
set, or if a call fails — so Hemara is fully workable with zero setup, and
gets nicer natural-language output the moment a key is added.
"""
from __future__ import annotations

from hemara.config import ANTHROPIC_API_KEY, HEMARA_LLM_MODEL
from hemara.logging_setup import get_logger

logger = get_logger("llm")


class HemaraLLM:
    def __init__(self) -> None:
        self.provider: str | None = None
        self.client = None
        self.model = HEMARA_LLM_MODEL

        if ANTHROPIC_API_KEY:
            try:
                import anthropic

                self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
                self.provider = "anthropic"
                logger.info("LLM provider active: anthropic (%s)", self.model)
            except ImportError:
                logger.warning("ANTHROPIC_API_KEY set but 'anthropic' package missing; running offline")
        if not self.provider:
            logger.info("No ANTHROPIC_API_KEY set — running in offline (deterministic) phrasing mode")

    def available(self) -> bool:
        return self.provider is not None

    def complete(self, *, system: str, user: str, effort: str = "low", max_tokens: int = 500) -> str | None:
        """Returns generated text, or None if the LLM is unavailable / the call failed.

        `effort` is accepted for call-site readability (agents pass "low" for
        short phrasing passes) but is not forwarded to the API — it isn't a
        real Messages API parameter, and sending unknown fields would just
        error. Callers MUST have a deterministic template fallback for None
        — the LLM is an enhancement, never a dependency, for anything
        user-facing.
        """
        if not self.available():
            return None
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            for block in response.content:
                if block.type == "text":
                    return block.text.strip()
            logger.warning("LLM call returned no text block — falling back to deterministic phrasing")
            return None
        except Exception as exc:  # noqa: BLE001 - any SDK/network failure degrades to offline mode
            logger.warning("LLM call failed (%s) — falling back to deterministic phrasing", exc)
            return None


llm = HemaraLLM()

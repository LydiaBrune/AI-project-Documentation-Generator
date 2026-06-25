"""Gemini API client with environment loading, retries, and helpful errors."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

DEFAULT_MODEL = "gemini-2.5-flash"

DEFAULT_FALLBACK_MODELS = (
    "gemini-2.5-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-flash-latest",
    "gemini-2.0-flash-lite",
)


class GeminiConfigurationError(RuntimeError):
    """Raised when Gemini API configuration is missing or invalid."""


class GeminiGenerationError(RuntimeError):
    """Raised when Gemini returns an unusable response."""


@dataclass(frozen=True)
class GeminiSettings:
    """Runtime settings for Gemini generation."""

    api_key: str
    model_name: str = DEFAULT_MODEL


class GeminiClient:
    """Reusable Gemini client for text generation."""

    def __init__(self, model_name: str = DEFAULT_MODEL) -> None:
        load_dotenv()
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise GeminiConfigurationError(
                "GEMINI_API_KEY is missing. Add it to your .env file before generating documentation."
            )

        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise GeminiConfigurationError(
                "The google-genai package is not installed. Run: pip install -r requirements.txt"
            ) from exc

        self.settings = GeminiSettings(api_key=api_key, model_name=model_name)
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=120000,
                clientArgs={"trust_env": False},
                asyncClientArgs={"trust_env": False},
            ),
        )
        self.model_attempt_order = self._build_model_attempt_order(model_name)
        self.last_model_used = ""

    def generate_text(self, prompt: str) -> str:
        """Generate Markdown text, falling back when a model is temporarily overloaded."""

        capacity_errors: list[str] = []

        for model_name in self.model_attempt_order:
            try:
                text = self._generate_text_once(prompt, model_name)
                self.last_model_used = model_name
                return text
            except GeminiGenerationError as exc:
                message = str(exc)
                if self._is_capacity_error(message):
                    capacity_errors.append(f"{model_name}: {message}")
                    continue
                raise

        attempted = ", ".join(self.model_attempt_order)
        raise GeminiGenerationError(
            "Gemini models are currently busy or unavailable. "
            f"Tried: {attempted}. Please try again in a few minutes."
        )

    def _generate_text_once(self, prompt: str, model_name: str) -> str:
        """Generate text from one model with a short retry window."""

        try:
            if hasattr(self._client, "models"):
                response = self._client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                text = self._extract_text(response)
            else:
                response = self._client.interactions.create(
                    model=model_name,
                    input=prompt,
                )
                text = self._extract_text(response)
        except GeminiGenerationError:
            raise
        except Exception as exc:
            raise GeminiGenerationError(f"Gemini API request failed: {exc}") from exc

        if not text:
            raise GeminiGenerationError("Gemini returned an empty response.")
        return text.strip()

    def _build_model_attempt_order(self, preferred_model: str) -> tuple[str, ...]:
        """Build a de-duplicated preferred-model-plus-fallback order."""

        configured_fallbacks = os.getenv("GEMINI_FALLBACK_MODELS", "").strip()
        if configured_fallbacks:
            fallback_models = tuple(
                model.strip() for model in configured_fallbacks.split(",") if model.strip()
            )
        else:
            fallback_models = DEFAULT_FALLBACK_MODELS

        ordered_models: list[str] = []
        for model in (preferred_model, *fallback_models):
            if model and model not in ordered_models:
                ordered_models.append(model)
        return tuple(ordered_models)

    @staticmethod
    def _is_capacity_error(message: str) -> bool:
        """Return True when retrying another model is likely to help."""

        lowered = message.lower()
        return (
            "503" in lowered
            or "unavailable" in lowered
            or "high demand" in lowered
            or "overloaded" in lowered
            or "temporarily" in lowered
            or "429" in lowered
            or "resource_exhausted" in lowered
            or "quota" in lowered
        )

    @staticmethod
    def _extract_text(response: object) -> str:
        """Extract text from current and legacy Gemini SDK response shapes."""

        for attr in ("output_text", "text"):
            value = getattr(response, attr, None)
            if isinstance(value, str) and value.strip():
                return value.strip()

        candidates = getattr(response, "candidates", None)
        if candidates:
            parts: list[str] = []
            for candidate in candidates:
                content = getattr(candidate, "content", None)
                for part in getattr(content, "parts", []) or []:
                    text = getattr(part, "text", "")
                    if text:
                        parts.append(text)
            if parts:
                return "\n".join(parts).strip()

        raise GeminiGenerationError("Unable to read text from Gemini response.")

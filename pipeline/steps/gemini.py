"""Shared Gemini call for every copy/vision step.

One place owns:
- the model fallback chain (a 503 on the configured model used to end the
  step silently, so a busy model looked like "no copy"),
- optional image input, because hooks written blind are generic ad copy while
  the same model shown a frame writes what the clip is actually about.

Callers keep their own graceful degradation: hooks fall back to canned copy,
moments fall back to scene-cut heuristics.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import SETTINGS


def model_chain() -> list[str]:
    """Configured model first, then fallbacks, de-duplicated."""
    chain: list[str] = []
    for model in [SETTINGS.gemini_model, *SETTINGS.gemini_fallback_models]:
        if model and model not in chain:
            chain.append(model)
    return chain


def generate_json(
    prompt: str,
    *,
    image: Path | None = None,
    label: str = "gemini",
    timeout: float | None = None,
) -> dict[str, Any]:
    """Send `prompt` (+ optional PNG) and return parsed JSON.

    Raises RuntimeError when every model in the chain fails, so the caller can
    decide whether to degrade; nothing here swallows the reason.
    """
    if not SETTINGS.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is not set")

    from google import genai
    from google.genai import types

    contents: list[Any] = [prompt]
    if image is not None:
        contents.append(
            types.Part.from_bytes(
                data=Path(image).read_bytes(), mime_type="image/png"
            )
        )

    client = genai.Client(api_key=SETTINGS.gemini_api_key)
    errors: list[str] = []
    for model in model_chain():
        try:
            resp = client.models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                ),
            )
            print(f"[{label}] {model} ok")
            return json.loads(resp.text)
        except Exception as exc:  # noqa: BLE001 — report and try the next model
            errors.append(f"{model}: {str(exc)[:140]}")
            print(f"[{label}] {model} failed ({str(exc)[:80]}) — trying next")

    raise RuntimeError("every Gemini model failed — " + "; ".join(errors))

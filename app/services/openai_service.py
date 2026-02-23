import os
from typing import Optional

from app.config import require_openai_key, settings


class OpenAIService:
    """Thin wrapper around the OpenAI Python SDK.

    We keep this in one place so it's easy to swap model names via env vars.
    """

    def __init__(self):
        # Import here to keep module import light in environments where deps aren't installed yet.
        try:
            from openai import OpenAI  # type: ignore
        except Exception as e:  # pragma: no cover
            raise RuntimeError(
                "openai package is required. Install dependencies: pip install -r requirements.txt"
            ) from e

        api_key = require_openai_key()
        self.client = OpenAI(api_key=api_key)

    @property
    def chat_model(self) -> str:
        return os.getenv("OPENAI_CHAT_MODEL", settings.openai_chat_model)

    @property
    def transcribe_model(self) -> str:
        return os.getenv("OPENAI_TRANSCRIBE_MODEL", settings.openai_transcribe_model)

    def transcribe_audio(self, audio_path: str) -> str:
        """Transcribe an audio file using OpenAI audio transcription."""
        with open(audio_path, "rb") as f:
            result = self.client.audio.transcriptions.create(
                model=self.transcribe_model,
                file=f,
            )
        # result.text is the most common shape; keep fallback for safety
        return getattr(result, "text", str(result))

    def chat_json(self, system: str, user: str) -> dict:
        """Call Chat Completions and ask for a JSON object. Includes a fallback if response_format isn't supported."""
        try:
            resp = self.client.chat.completions.create(
                model=self.chat_model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0.2,
                response_format={"type": "json_object"},
            )
            content = resp.choices[0].message.content or "{}"
            import json
            return json.loads(content)
        except Exception:
            # Fallback: ask for strict JSON without response_format.
            resp = self.client.chat.completions.create(
                model=self.chat_model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user + "\n\nReturn ONLY valid JSON."},
                ],
                temperature=0.2,
            )
            raw = resp.choices[0].message.content or "{}"
            import json, re
            m = re.search(r"\{.*\}", raw, re.DOTALL)
            return json.loads(m.group(0) if m else "{}")

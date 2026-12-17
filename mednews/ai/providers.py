from typing import Protocol

import requests

from mednews.settings import settings


class AIProvider(Protocol):
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Return generated text for the supplied prompts."""


class OllamaProvider:
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        response = requests.post(
            f"{settings.ollama_base_url.rstrip('/')}/api/chat",
            json={
                "model": settings.ollama_model,
                "stream": False,
                "format": "json",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            timeout=(5, 180),
        )
        response.raise_for_status()
        payload = response.json()
        message = payload.get("message") if isinstance(payload, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise RuntimeError("Ollama returned an invalid response without message content.")
        return content


class VertexAIProvider:
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        if not settings.gcp_project_id:
            raise ValueError("GCP_PROJECT_ID is required when AI_PROVIDER=vertex.")

        from google import genai
        from google.genai import types

        client = genai.Client(
            vertexai=True,
            project=settings.gcp_project_id,
            location=settings.gcp_location,
        )
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=f"{system_prompt}\n\n{user_prompt}",
            config=types.GenerateContentConfig(
                temperature=0.1,
                response_mime_type="application/json",
            ),
        )
        return response.text or ""


def get_ai_provider() -> AIProvider:
    if settings.ai_provider == "ollama":
        return OllamaProvider()
    if settings.ai_provider == "vertex":
        return VertexAIProvider()
    raise ValueError(
        f"Unsupported AI_PROVIDER '{settings.ai_provider}'. "
        "Supported providers: ollama, vertex."
    )

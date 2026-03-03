"""
MAMS — LLM Client abstraction.

Supports three backends, selectable by the user:
  1. Anthropic Claude Sonnet 4.6  (claude-sonnet-4-6)
  2. Anthropic Claude Opus 4.6    (claude-opus-4-6)
  3. Ollama — any locally-running open-source model (no API key required)

Usage:
    client = LLMClient.from_config(llm_config)
    response = client.chat(system="You are...", user_message="Do this...")
"""
from __future__ import annotations

import json
from typing import List, Optional

import requests

from mams_types import LLMConfig, LLMProvider


class LLMError(Exception):
    """Raised when an LLM call fails."""


class LLMClient:
    def __init__(self, config: LLMConfig) -> None:
        self.config = config
        self._anthropic_client = None

        if config.provider in (LLMProvider.ANTHROPIC_SONNET, LLMProvider.ANTHROPIC_OPUS):
            if not config.api_key:
                raise LLMError(
                    "Anthropic API key is required for Claude models. "
                    "Enter it in the sidebar or set ANTHROPIC_API_KEY in your .env file."
                )
            try:
                import anthropic as _anthropic
                self._anthropic_client = _anthropic.Anthropic(api_key=config.api_key)
            except ImportError:
                raise LLMError("anthropic package not installed. Run: pip install anthropic")

    @classmethod
    def from_config(cls, config: LLMConfig) -> "LLMClient":
        return cls(config)

    # ─── Public interface ─────────────────────────────────────────────────────

    def chat(
        self,
        system: str,
        user_message: str,
        conversation_history: Optional[List[dict]] = None,
    ) -> str:
        """
        Send a message and return the assistant's text response.

        Args:
            system: System prompt (role/instructions for this agent).
            user_message: The user-turn message / task description.
            conversation_history: Optional prior turns for multi-turn conversations.
                Each entry: {"role": "user"|"assistant", "content": "<text>"}

        Returns:
            The assistant's response as a plain string.
        """
        if self.config.provider in (LLMProvider.ANTHROPIC_SONNET, LLMProvider.ANTHROPIC_OPUS):
            return self._anthropic_chat(system, user_message, conversation_history)
        elif self.config.provider == LLMProvider.OLLAMA:
            return self._ollama_chat(system, user_message, conversation_history)
        else:
            raise LLMError(f"Unknown provider: {self.config.provider}")

    def chat_json(
        self,
        system: str,
        user_message: str,
        conversation_history: Optional[List[dict]] = None,
    ) -> dict:
        """
        Like chat(), but expects a JSON response and parses it.
        Appends "Respond ONLY with valid JSON, no markdown fences." to the system prompt.
        """
        json_system = system + "\n\nIMPORTANT: Respond ONLY with valid JSON. No markdown, no code fences, no explanation."
        raw = self.chat(json_system, user_message, conversation_history)
        raw = raw.strip()
        # Strip markdown fences if the model added them anyway
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1]
            if raw.endswith("```"):
                raw = raw.rsplit("```", 1)[0]
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            raise LLMError(f"LLM returned non-JSON response: {e}\nRaw: {raw[:500]}")

    # ─── Anthropic backend ────────────────────────────────────────────────────

    def _anthropic_chat(
        self,
        system: str,
        user_message: str,
        history: Optional[List[dict]],
    ) -> str:
        messages = list(history or [])
        messages.append({"role": "user", "content": user_message})

        model_id = (
            "claude-sonnet-4-6"
            if self.config.provider == LLMProvider.ANTHROPIC_SONNET
            else "claude-opus-4-6"
        )

        try:
            response = self._anthropic_client.messages.create(
                model=model_id,
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature,
                system=system,
                messages=messages,
            )
            return response.content[0].text
        except Exception as e:
            raise LLMError(f"Anthropic API error: {e}") from e

    # ─── Ollama backend ───────────────────────────────────────────────────────

    def _ollama_chat(
        self,
        system: str,
        user_message: str,
        history: Optional[List[dict]],
    ) -> str:
        base_url = self.config.ollama_base_url.rstrip("/")
        model = self.config.ollama_model

        messages: List[dict] = [{"role": "system", "content": system}]
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": user_message})

        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.config.temperature,
                "num_predict": self.config.max_tokens,
            },
        }

        try:
            resp = requests.post(
                f"{base_url}/api/chat",
                json=payload,
                timeout=300,  # Local models can be slow
            )
            resp.raise_for_status()
            data = resp.json()
            return data["message"]["content"]
        except requests.exceptions.ConnectionError:
            raise LLMError(
                f"Cannot connect to Ollama at {base_url}. "
                "Make sure Ollama is running: `ollama serve`"
            )
        except requests.exceptions.HTTPError as e:
            raise LLMError(f"Ollama API error: {e}") from e
        except KeyError:
            raise LLMError(f"Unexpected Ollama response shape: {resp.text[:300]}")

    # ─── Health check ─────────────────────────────────────────────────────────

    def health_check(self) -> tuple[bool, str]:
        """Returns (ok: bool, message: str)."""
        try:
            test = self.chat(
                system="You are a health-check responder.",
                user_message="Reply with the single word: OK",
            )
            return True, test.strip()
        except LLMError as e:
            return False, str(e)

    def list_ollama_models(self) -> List[str]:
        """Returns available Ollama models. Empty list if Ollama is unreachable."""
        if self.config.provider != LLMProvider.OLLAMA:
            return []
        base_url = self.config.ollama_base_url.rstrip("/")
        try:
            resp = requests.get(f"{base_url}/api/tags", timeout=5)
            resp.raise_for_status()
            return [m["name"] for m in resp.json().get("models", [])]
        except Exception:
            return []

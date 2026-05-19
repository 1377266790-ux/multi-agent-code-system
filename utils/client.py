"""LLM client — supports DeepSeek, Anthropic Claude, and OpenAI-compatible APIs."""

from __future__ import annotations

import os
import json
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


class LLMClient:
    """Unified client that routes to configured provider."""

    def __init__(
        self,
        provider: str = "deepseek",
        model: Optional[str] = None,
        api_key: Optional[str] = None,
    ):
        self.provider = provider

        if provider == "deepseek":
            import openai
            key = api_key or os.getenv("DEEPSEEK_API_KEY")
            if not key:
                raise ValueError("DEEPSEEK_API_KEY not set. Get one at https://platform.deepseek.com")
            self._client = openai.OpenAI(
                api_key=key,
                base_url="https://api.deepseek.com/v1",
            )
            self.model = model or "deepseek-chat"
            self._backend = "openai"

        elif provider == "openai":
            import openai
            key = api_key or os.getenv("OPENAI_API_KEY")
            if not key:
                raise ValueError("OPENAI_API_KEY not set")
            self._client = openai.OpenAI(api_key=key)
            self.model = model or "gpt-4o"
            self._backend = "openai"

        elif provider == "anthropic":
            import anthropic
            key = api_key or os.getenv("ANTHROPIC_API_KEY")
            if not key:
                raise ValueError("ANTHROPIC_API_KEY not set")
            self._client = anthropic.Anthropic(api_key=key)
            self.model = model or "claude-sonnet-4-6"
            self._backend = "anthropic"

        else:
            raise ValueError(f"Unsupported provider: {provider}")

    def chat(
        self,
        system: str,
        messages: list[dict],
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> str:
        """Send a chat completion and return the text response."""

        if self._backend == "openai":
            # Build messages with system first
            openai_messages = [{"role": "system", "content": system}]
            for msg in messages:
                role = msg["role"]
                content = msg["content"]
                if isinstance(content, list):
                    # Flatten tool content blocks to text
                    text_parts = [b["text"] for b in content if b.get("type") == "text"]
                    content = "\n".join(text_parts)
                openai_messages.append({"role": role, "content": content})

            response = self._client.chat.completions.create(
                model=self.model,
                messages=openai_messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content or ""

        elif self._backend == "anthropic":
            import anthropic
            system_prompt = system
            anthropic_messages = []
            for msg in messages:
                role = msg["role"]
                content = msg["content"]
                if isinstance(content, str):
                    content = [{"type": "text", "text": content}]
                anthropic_messages.append({"role": role, "content": content})

            response = self._client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=anthropic_messages,
                temperature=temperature,
            )
            text_parts = []
            for block in response.content:
                if block.type == "text":
                    text_parts.append(block.text)
            return "\n".join(text_parts)

        raise ValueError(f"Unsupported backend: {self._backend}")

    def chat_json(
        self,
        system: str,
        prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ) -> dict:
        """Send a prompt and parse the response as JSON."""
        text = self.chat(
            system=system + "\nYou MUST respond with valid JSON only. No markdown fences, no extra text.",
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )

        text = text.strip()
        # Strip markdown code fences if present
        if text.startswith("```"):
            lines = text.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines)

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            import re
            match = re.search(r"\{[\s\S]*\}", text)
            if match:
                return json.loads(match.group())
            raise ValueError(f"Failed to parse JSON from response: {text[:200]}...")


def estimate_tokens(text: str) -> int:
    """Rough token count estimation (~4 chars per token for Chinese/English mix)."""
    return len(text) // 4

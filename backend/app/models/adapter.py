from __future__ import annotations

from dataclasses import dataclass, field
from typing import AsyncIterator, Protocol


@dataclass
class Message:
    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    def __add__(self, other: TokenUsage) -> TokenUsage:
        return TokenUsage(
            prompt_tokens=self.prompt_tokens + other.prompt_tokens,
            completion_tokens=self.completion_tokens + other.completion_tokens,
            total_tokens=self.total_tokens + other.total_tokens,
        )


@dataclass
class ModelResponse:
    content: str
    usage: TokenUsage
    model: str
    finish_reason: str = "stop"


class ModelAdapter(Protocol):
    """Unified interface for all model providers."""

    async def chat(self, messages: list[Message], **kwargs) -> ModelResponse:
        """Send messages and get a complete response."""
        ...

    async def stream(self, messages: list[Message], **kwargs) -> AsyncIterator[str]:
        """Stream response tokens."""
        ...
        # Make this an async generator
        if False:
            yield ""

    def get_token_usage(self) -> TokenUsage:
        """Get accumulated token usage for this adapter instance."""
        ...


@dataclass
class AdapterConfig:
    model_type: str  # "claude" | "openai" | "gemini"
    model_name: str  # e.g. "claude-sonnet-4-20250514"
    api_key: str = ""
    max_tokens: int = 4096
    temperature: float = 0.7

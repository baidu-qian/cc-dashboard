from __future__ import annotations

from typing import AsyncIterator

import anthropic

from app.models.adapter import AdapterConfig, Message, ModelResponse, TokenUsage


class ClaudeAdapter:
    """Anthropic Claude model adapter."""

    def __init__(self, config: AdapterConfig) -> None:
        self.config = config
        self.client = anthropic.AsyncAnthropic(api_key=config.api_key)
        self._accumulated_usage = TokenUsage()

    async def chat(self, messages: list[Message], **kwargs) -> ModelResponse:
        system_msg = ""
        chat_messages = []
        for msg in messages:
            if msg.role == "system":
                system_msg = msg.content
            else:
                chat_messages.append({"role": msg.role, "content": msg.content})

        response = await self.client.messages.create(
            model=self.config.model_name,
            max_tokens=kwargs.get("max_tokens", self.config.max_tokens),
            temperature=kwargs.get("temperature", self.config.temperature),
            system=system_msg if system_msg else anthropic.NOT_GIVEN,
            messages=chat_messages,
        )

        usage = TokenUsage(
            prompt_tokens=response.usage.input_tokens,
            completion_tokens=response.usage.output_tokens,
            total_tokens=response.usage.input_tokens + response.usage.output_tokens,
        )
        self._accumulated_usage = self._accumulated_usage + usage

        return ModelResponse(
            content=response.content[0].text if response.content else "",
            usage=usage,
            model=response.model,
            finish_reason=response.stop_reason or "stop",
        )

    async def stream(self, messages: list[Message], **kwargs) -> AsyncIterator[str]:
        system_msg = ""
        chat_messages = []
        for msg in messages:
            if msg.role == "system":
                system_msg = msg.content
            else:
                chat_messages.append({"role": msg.role, "content": msg.content})

        stream = await self.client.messages.create(
            model=self.config.model_name,
            max_tokens=kwargs.get("max_tokens", self.config.max_tokens),
            temperature=kwargs.get("temperature", self.config.temperature),
            system=system_msg if system_msg else anthropic.NOT_GIVEN,
            messages=chat_messages,
            stream=True,
        )

        async with stream as event_stream:
            async for event in event_stream:
                if event.type == "content_block_delta" and hasattr(event, "delta"):
                    if hasattr(event.delta, "text"):
                        yield event.delta.text
                elif event.type == "message_stop":
                    break

    def get_token_usage(self) -> TokenUsage:
        return self._accumulated_usage

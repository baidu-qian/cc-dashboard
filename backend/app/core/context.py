from __future__ import annotations

from app.models.adapter import Message


# Default summarizer: rule-based, no LLM call needed
def summarize_messages(messages: list[Message], max_length: int = 60) -> str:
    """Generate a short summary from the most recent messages.

    Uses a simple rule-based approach for v1:
    - Take the last assistant message
    - Truncate to max_length
    - Add ellipsis if truncated

    This avoids making an extra LLM call for summaries.
    """
    if not messages:
        return "No activity"

    # Find the last assistant message
    for msg in reversed(messages):
        if msg.role == "assistant":
            content = msg.content.strip()
            if len(content) <= max_length:
                return content
            return content[: max_length - 3] + "..."

    # If no assistant message, use the last user message
    for msg in reversed(messages):
        if msg.role == "user":
            content = msg.content.strip()
            if len(content) <= max_length:
                return f"Processing: {content}"
            return f"Processing: {content[: max_length - 15]}..."

    return "Working..."


def trim_context(
    messages: list[Message],
    max_messages: int = 100,
    preserve_system: bool = True,
) -> list[Message]:
    """Trim context to max_messages, preserving system prompt.

    Strategy:
    1. Separate system messages from non-system messages
    2. Keep all system messages
    3. Keep the most recent non-system messages
    4. Total <= max_messages
    """
    if len(messages) <= max_messages:
        return messages

    if preserve_system:
        system_msgs = [m for m in messages if m.role == "system"]
        other_msgs = [m for m in messages if m.role != "system"]
        available = max_messages - len(system_msgs)
        if available < 0:
            available = 0
        return system_msgs + other_msgs[-available:]
    else:
        return messages[-max_messages:]


def estimate_token_count(messages: list[Message], chars_per_token: float = 4.0) -> int:
    """Rough token count estimation based on character count.

    Average English text: ~4 chars per token.
    This is a rough estimate for budget display purposes.
    """
    total_chars = sum(len(m.content) for m in messages)
    return int(total_chars / chars_per_token)

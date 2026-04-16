import pytest

from app.core.context import summarize_messages, trim_context, estimate_token_count
from app.models.adapter import Message


def test_summarize_empty():
    assert summarize_messages([]) == "No activity"


def test_summarize_short_assistant():
    msgs = [Message(role="assistant", content="Hello world")]
    assert summarize_messages(msgs) == "Hello world"


def test_summarize_long_assistant():
    long_text = "A" * 100
    msgs = [Message(role="assistant", content=long_text)]
    result = summarize_messages(msgs, max_length=30)
    assert len(result) == 30
    assert result.endswith("...")


def test_summarize_user_only():
    msgs = [Message(role="user", content="Fix the bug")]
    result = summarize_messages(msgs)
    assert "Processing" in result


def test_summarize_user_long():
    long_text = "B" * 100
    msgs = [Message(role="user", content=long_text)]
    result = summarize_messages(msgs, max_length=40)
    assert "Processing" in result
    assert result.endswith("...")


def test_summarize_system_only():
    msgs = [Message(role="system", content="You are helpful")]
    result = summarize_messages(msgs)
    assert result == "Working..."


def test_trim_preserves_system():
    msgs = [Message(role="system", content="You are helpful")] + [
        Message(role="user", content=f"msg {i}") for i in range(10)
    ]
    trimmed = trim_context(msgs, max_messages=5, preserve_system=True)
    assert len(trimmed) == 5
    assert trimmed[0].role == "system"


def test_trim_no_system():
    msgs = [Message(role="user", content=f"msg {i}") for i in range(10)]
    trimmed = trim_context(msgs, max_messages=3)
    assert len(trimmed) == 3


def test_trim_keeps_latest():
    msgs = [Message(role="user", content=f"msg {i}") for i in range(10)]
    trimmed = trim_context(msgs, max_messages=3)
    assert trimmed[0].content == "msg 7"
    assert trimmed[1].content == "msg 8"
    assert trimmed[2].content == "msg 9"


def test_estimate_tokens():
    msgs = [Message(role="user", content="hello world")]
    count = estimate_token_count(msgs)
    assert count > 0


def test_estimate_tokens_multiple_messages():
    msgs = [
        Message(role="system", content="You are helpful"),
        Message(role="user", content="Hello"),
        Message(role="assistant", content="Hi there"),
    ]
    count = estimate_token_count(msgs)
    assert count > 0
    total_chars = sum(len(m.content) for m in msgs)
    assert count == int(total_chars / 4.0)


def test_trim_no_op():
    msgs = [Message(role="user", content="short")]
    trimmed = trim_context(msgs, max_messages=100)
    assert len(trimmed) == 1


def test_trim_preserves_multiple_system():
    msgs = [
        Message(role="system", content="System 1"),
        Message(role="system", content="System 2"),
    ] + [Message(role="user", content=f"msg {i}") for i in range(10)]
    trimmed = trim_context(msgs, max_messages=5, preserve_system=True)
    system_count = sum(1 for m in trimmed if m.role == "system")
    assert system_count == 2

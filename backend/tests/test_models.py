"""Tests for the Model Adapter layer: dataclasses and factory."""

from app.models.adapter import AdapterConfig, Message, ModelResponse, TokenUsage
from app.models import MODEL_REGISTRY, create_adapter


# --- TokenUsage ---


def test_token_usage_creation_defaults():
    usage = TokenUsage()
    assert usage.prompt_tokens == 0
    assert usage.completion_tokens == 0
    assert usage.total_tokens == 0


def test_token_usage_creation_with_values():
    usage = TokenUsage(prompt_tokens=10, completion_tokens=20, total_tokens=30)
    assert usage.prompt_tokens == 10
    assert usage.completion_tokens == 20
    assert usage.total_tokens == 30


def test_token_usage_add_accumulation():
    a = TokenUsage(prompt_tokens=10, completion_tokens=5, total_tokens=15)
    b = TokenUsage(prompt_tokens=20, completion_tokens=10, total_tokens=30)
    result = a + b
    assert isinstance(result, TokenUsage)
    assert result.prompt_tokens == 30
    assert result.completion_tokens == 15
    assert result.total_tokens == 45


def test_token_usage_add_does_not_mutate_originals():
    a = TokenUsage(prompt_tokens=5, completion_tokens=3, total_tokens=8)
    b = TokenUsage(prompt_tokens=2, completion_tokens=1, total_tokens=3)
    _ = a + b
    assert a.prompt_tokens == 5
    assert a.completion_tokens == 3
    assert a.total_tokens == 8
    assert b.prompt_tokens == 2
    assert b.completion_tokens == 1
    assert b.total_tokens == 3


def test_token_usage_add_zeros():
    a = TokenUsage(prompt_tokens=100, completion_tokens=50, total_tokens=150)
    b = TokenUsage()
    result = a + b
    assert result.prompt_tokens == 100
    assert result.completion_tokens == 50
    assert result.total_tokens == 150


# --- Message ---


def test_message_creation():
    msg = Message(role="user", content="Hello")
    assert msg.role == "user"
    assert msg.content == "Hello"


def test_message_assistant():
    msg = Message(role="assistant", content="Hi there")
    assert msg.role == "assistant"
    assert msg.content == "Hi there"


def test_message_system():
    msg = Message(role="system", content="You are helpful")
    assert msg.role == "system"
    assert msg.content == "You are helpful"


# --- ModelResponse ---


def test_model_response_creation():
    usage = TokenUsage(prompt_tokens=10, completion_tokens=20, total_tokens=30)
    resp = ModelResponse(content="Hello!", usage=usage, model="claude-sonnet-4-20250514")
    assert resp.content == "Hello!"
    assert resp.usage.total_tokens == 30
    assert resp.model == "claude-sonnet-4-20250514"
    assert resp.finish_reason == "stop"


def test_model_response_custom_finish_reason():
    usage = TokenUsage()
    resp = ModelResponse(content="Done", usage=usage, model="test", finish_reason="end_turn")
    assert resp.finish_reason == "end_turn"


# --- AdapterConfig ---


def test_adapter_config_creation():
    config = AdapterConfig(model_type="claude", model_name="claude-sonnet-4-20250514")
    assert config.model_type == "claude"
    assert config.model_name == "claude-sonnet-4-20250514"
    assert config.api_key == ""
    assert config.max_tokens == 4096
    assert config.temperature == 0.7


def test_adapter_config_with_overrides():
    config = AdapterConfig(
        model_type="claude",
        model_name="claude-sonnet-4-20250514",
        api_key="sk-test",
        max_tokens=2048,
        temperature=0.5,
    )
    assert config.api_key == "sk-test"
    assert config.max_tokens == 2048
    assert config.temperature == 0.5


# --- MODEL_REGISTRY ---


def test_model_registry_contains_claude():
    assert "claude" in MODEL_REGISTRY


# --- create_adapter factory ---


def test_create_adapter_returns_instance_for_claude():
    from app.models.claude import ClaudeAdapter

    config = AdapterConfig(model_type="claude", model_name="claude-sonnet-4-20250514")
    adapter = create_adapter(config)
    assert isinstance(adapter, ClaudeAdapter)


def test_create_adapter_raises_for_unknown_model():
    config = AdapterConfig(model_type="unknown_model", model_name="bogus")
    try:
        create_adapter(config)
        assert False, "Expected ValueError"
    except ValueError as e:
        assert "unknown_model" in str(e)

from app.models.adapter import AdapterConfig, Message, ModelResponse, TokenUsage
from app.models.claude import ClaudeAdapter

MODEL_REGISTRY: dict[str, type] = {
    "claude": ClaudeAdapter,
}


def create_adapter(config: AdapterConfig) -> ClaudeAdapter:
    """Factory function to create a model adapter."""
    adapter_cls = MODEL_REGISTRY.get(config.model_type)
    if not adapter_cls:
        raise ValueError(f"Unknown model type: {config.model_type}")
    return adapter_cls(config)


__all__ = [
    "AdapterConfig",
    "ClaudeAdapter",
    "Message",
    "ModelResponse",
    "TokenUsage",
    "create_adapter",
]

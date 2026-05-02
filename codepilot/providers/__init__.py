"""
Provider模块初始化

导出所有Provider实现和基类。
"""

from .base import BaseProvider
from .openai import OpenAIProvider
from .anthropic import AnthropicProvider
from .ollama import OllamaProvider

# Provider注册表 - 名称到类的映射
PROVIDER_REGISTRY = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "ollama": OllamaProvider,
}


def get_provider(name: str, **kwargs):
    """
    根据名称获取Provider实例

    Args:
        name: Provider名称（openai/anthropic/ollama）
        **kwargs: 传递给Provider构造函数的参数

    Returns:
        Provider实例

    Raises:
        ValueError: 当Provider名称不支持时
    """
    name = name.lower()
    if name not in PROVIDER_REGISTRY:
        available = ", ".join(PROVIDER_REGISTRY.keys())
        raise ValueError(f"不支持的Provider: '{name}'，可选: {available}")

    return PROVIDER_REGISTRY[name](**kwargs)


__all__ = [
    "BaseProvider",
    "OpenAIProvider",
    "AnthropicProvider",
    "OllamaProvider",
    "PROVIDER_REGISTRY",
    "get_provider",
]

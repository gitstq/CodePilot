"""
Provider抽象基类

定义所有LLM Provider的统一接口，确保不同后端的行为一致。
"""

import json
from abc import ABC, abstractmethod
from typing import Any, Dict, Generator, List, Optional


class BaseProvider(ABC):
    """
    LLM Provider抽象基类

    所有具体的Provider实现（OpenAI、Anthropic、Ollama）都必须继承此类，
    并实现 send_message() 和 stream_message() 方法。
    """

    def __init__(self, api_key: str = "", model: str = "", base_url: str = "",
                 max_tokens: int = 4096, temperature: float = 0.7):
        """
        初始化Provider

        Args:
            api_key: API密钥
            model: 模型名称
            base_url: API基础URL
            max_tokens: 最大生成token数
            temperature: 生成温度（0-2之间）
        """
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip('/')
        self.max_tokens = max_tokens
        self.temperature = temperature

    @abstractmethod
    def send_message(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """
        发送消息并获取完整响应

        Args:
            messages: 消息列表，每个消息包含 role 和 content
            **kwargs: 额外参数

        Returns:
            模型的文本响应
        """
        raise NotImplementedError

    @abstractmethod
    def stream_message(self, messages: List[Dict[str, str]], **kwargs) -> Generator[str, None, None]:
        """
        流式发送消息并逐步获取响应

        Args:
            messages: 消息列表
            **kwargs: 额外参数

        Yields:
            模型响应的文本片段（token）
        """
        raise NotImplementedError

    def validate_config(self) -> bool:
        """
        验证Provider配置是否完整

        Returns:
            配置是否有效
        """
        if not self.model:
            return False
        return True

    def format_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        格式化消息列表

        子类可以重写此方法以适配不同API的消息格式要求。

        Args:
            messages: 原始消息列表

        Returns:
            格式化后的消息列表
        """
        return messages

    def get_model_info(self) -> Dict[str, str]:
        """
        获取当前模型信息

        Returns:
            包含provider、model等信息的字典
        """
        return {
            "provider": self.__class__.__name__,
            "model": self.model,
            "base_url": self.base_url,
        }

    def _parse_sse_line(self, line: str) -> Optional[Dict[str, Any]]:
        """
        解析SSE（Server-Sent Events）数据行

        SSE格式: "data: {json}"

        Args:
            line: SSE数据行

        Returns:
            解析后的数据字典，如果行不是数据行则返回None
        """
        line = line.strip()
        if not line or not line.startswith("data:"):
            return None

        data_str = line[5:].strip()
        if data_str == "[DONE]":
            return {"done": True}

        try:
            return json.loads(data_str)
        except json.JSONDecodeError:
            return None

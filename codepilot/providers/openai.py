"""
OpenAI兼容API Provider

支持OpenAI官方API以及兼容OpenAI格式的第三方API（如DeepSeek、通义千问等）。
使用Python标准库 http.client 实现HTTP请求，支持流式输出。
"""

import http.client
import json
import ssl
import urllib.parse
from typing import Any, Dict, Generator, List, Optional

from .base import BaseProvider


class OpenAIProvider(BaseProvider):
    """
    OpenAI兼容API Provider

    支持所有兼容OpenAI Chat Completions API格式的服务。
    包括: OpenAI、DeepSeek、通义千问、Moonshot、零一万物等。
    """

    def __init__(self, api_key: str = "", model: str = "gpt-3.5-turbo",
                 base_url: str = "https://api.openai.com",
                 max_tokens: int = 4096, temperature: float = 0.7):
        """
        初始化OpenAI Provider

        Args:
            api_key: OpenAI API密钥
            model: 模型名称（如 gpt-3.5-turbo, gpt-4, deepseek-chat 等）
            base_url: API基础URL（可修改为第三方兼容API地址）
            max_tokens: 最大生成token数
            temperature: 生成温度
        """
        super().__init__(api_key=api_key, model=model, base_url=base_url,
                         max_tokens=max_tokens, temperature=temperature)

    def send_message(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """
        发送消息到OpenAI兼容API并获取完整响应

        Args:
            messages: 消息列表
            **kwargs: 额外参数（tools, tool_choice等）

        Returns:
            模型的文本响应

        Raises:
            ConnectionError: 网络连接失败
            ValueError: API返回错误
        """
        # 构建请求体
        body = self._build_request_body(messages, stream=False, **kwargs)

        # 发送HTTP请求
        response_data = self._http_request("/v1/chat/completions", body)

        # 解析响应
        return self._parse_response(response_data)

    def stream_message(self, messages: List[Dict[str, str]], **kwargs) -> Generator[str, None, None]:
        """
        流式发送消息到OpenAI兼容API

        使用SSE（Server-Sent Events）协议逐步接收响应。

        Args:
            messages: 消息列表
            **kwargs: 额外参数

        Yields:
            模型响应的文本片段
        """
        body = self._build_request_body(messages, stream=True, **kwargs)

        # 解析基础URL
        parsed = urllib.parse.urlparse(self.base_url)
        host = parsed.hostname
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        path = parsed.path.rstrip('/') + "/v1/chat/completions"

        # 创建HTTPS/HTTP连接
        use_ssl = parsed.scheme == "https"
        ctx = ssl.create_default_context() if use_ssl else None

        try:
            if use_ssl:
                conn = http.client.HTTPSConnection(host, port, context=ctx, timeout=120)
            else:
                conn = http.client.HTTPConnection(host, port, timeout=120)

            # 设置请求头
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "text/event-stream",
            }

            # 发送请求
            conn.request("POST", path, body=json.dumps(body), headers=headers)
            response = conn.getresponse()

            if response.status != 200:
                error_body = response.read().decode('utf-8', errors='replace')
                raise ValueError(
                    f"OpenAI API错误 (HTTP {response.status}): {error_body}"
                )

            # 逐行读取SSE流
            buffer = ""
            while True:
                chunk = response.read(1)
                if not chunk:
                    break

                buffer += chunk.decode('utf-8', errors='replace')

                # 按行处理SSE数据
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    line = line.strip()

                    if not line:
                        continue

                    # 解析SSE数据行
                    if line.startswith("data:"):
                        data_str = line[5:].strip()

                        # 流结束标记
                        if data_str == "[DONE]":
                            conn.close()
                            return

                        try:
                            data = json.loads(data_str)
                            # 提取增量文本
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue

            conn.close()

        except (ConnectionError, OSError) as e:
            raise ConnectionError(f"连接OpenAI API失败: {e}")

    def _build_request_body(self, messages: List[Dict[str, str]], stream: bool = False,
                            **kwargs) -> Dict[str, Any]:
        """
        构建API请求体

        Args:
            messages: 消息列表
            stream: 是否启用流式输出
            **kwargs: 额外参数

        Returns:
            请求体字典
        """
        body = {
            "model": self.model,
            "messages": self.format_messages(messages),
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
            "stream": stream,
        }

        # 如果有工具定义，添加到请求体
        if "tools" in kwargs:
            body["tools"] = kwargs["tools"]
        if "tool_choice" in kwargs:
            body["tool_choice"] = kwargs["tool_choice"]

        return body

    def _http_request(self, path: str, body: Dict[str, Any]) -> Dict[str, Any]:
        """
        发送HTTP POST请求到API

        Args:
            path: API路径
            body: 请求体

        Returns:
            响应JSON数据

        Raises:
            ConnectionError: 网络连接失败
            ValueError: API返回错误
        """
        parsed = urllib.parse.urlparse(self.base_url)
        host = parsed.hostname
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        full_path = parsed.path.rstrip('/') + path

        use_ssl = parsed.scheme == "https"
        ctx = ssl.create_default_context() if use_ssl else None

        try:
            if use_ssl:
                conn = http.client.HTTPSConnection(host, port, context=ctx, timeout=120)
            else:
                conn = http.client.HTTPConnection(host, port, timeout=120)

            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            }

            conn.request("POST", full_path, body=json.dumps(body), headers=headers)
            response = conn.getresponse()
            response_body = response.read().decode('utf-8', errors='replace')
            conn.close()

            if response.status != 200:
                raise ValueError(
                    f"OpenAI API错误 (HTTP {response.status}): {response_body}"
                )

            return json.loads(response_body)

        except (ConnectionError, OSError) as e:
            raise ConnectionError(f"连接OpenAI API失败: {e}")
        except json.JSONDecodeError as e:
            raise ValueError(f"解析API响应失败: {e}")

    def _parse_response(self, data: Dict[str, Any]) -> str:
        """
        解析API响应，提取文本内容

        Args:
            data: API响应JSON数据

        Returns:
            模型的文本响应
        """
        try:
            choices = data.get("choices", [])
            if not choices:
                raise ValueError("API响应中没有choices")

            message = choices[0].get("message", {})
            content = message.get("content", "")

            # 检查是否有工具调用
            tool_calls = message.get("tool_calls", [])
            if tool_calls:
                # 将工具调用信息格式化为文本
                tool_info = []
                for tc in tool_calls:
                    func = tc.get("function", {})
                    tool_info.append(
                        f"[TOOL_CALL] {func.get('name', '')}: {func.get('arguments', '')}"
                    )
                content = "\n".join(tool_info)

            return content

        except (KeyError, IndexError) as e:
            raise ValueError(f"解析API响应失败: {e}")

    def validate_config(self) -> bool:
        """
        验证OpenAI Provider配置

        Returns:
            配置是否有效
        """
        if not self.model:
            return False
        # OpenAI需要API密钥（本地兼容服务可能不需要）
        return True

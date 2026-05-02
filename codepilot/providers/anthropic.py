"""
Anthropic API Provider

支持Anthropic Claude系列模型的API调用。
使用Python标准库 http.client 实现HTTP请求，支持流式输出。
"""

import http.client
import json
import ssl
import urllib.parse
from typing import Any, Dict, Generator, List, Optional

from .base import BaseProvider


class AnthropicProvider(BaseProvider):
    """
    Anthropic Claude API Provider

    使用Anthropic Messages API与Claude系列模型交互。
    """

    # Anthropic API版本
    API_VERSION = "2023-06-01"

    def __init__(self, api_key: str = "", model: str = "claude-3-haiku-20240307",
                 base_url: str = "https://api.anthropic.com",
                 max_tokens: int = 4096, temperature: float = 0.7):
        """
        初始化Anthropic Provider

        Args:
            api_key: Anthropic API密钥
            model: 模型名称（如 claude-3-haiku-20240307, claude-3-sonnet-20240229 等）
            base_url: API基础URL
            max_tokens: 最大生成token数
            temperature: 生成温度
        """
        super().__init__(api_key=api_key, model=model, base_url=base_url,
                         max_tokens=max_tokens, temperature=temperature)

    def send_message(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """
        发送消息到Anthropic API并获取完整响应

        Args:
            messages: 消息列表
            **kwargs: 额外参数（system, tools等）

        Returns:
            模型的文本响应

        Raises:
            ConnectionError: 网络连接失败
            ValueError: API返回错误
        """
        # 分离系统提示和对话消息
        system_prompt = kwargs.get("system", "")
        formatted_messages = self.format_messages(messages)

        # 构建请求体
        body = {
            "model": self.model,
            "messages": formatted_messages,
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
        }

        # 添加系统提示
        if system_prompt:
            body["system"] = system_prompt

        # 如果有工具定义，转换为Anthropic格式
        if "tools" in kwargs:
            body["tools"] = self._convert_tools(kwargs["tools"])

        # 发送HTTP请求
        response_data = self._http_request("/v1/messages", body)

        # 解析响应
        return self._parse_response(response_data)

    def stream_message(self, messages: List[Dict[str, str]], **kwargs) -> Generator[str, None, None]:
        """
        流式发送消息到Anthropic API

        Args:
            messages: 消息列表
            **kwargs: 额外参数

        Yields:
            模型响应的文本片段
        """
        system_prompt = kwargs.get("system", "")
        formatted_messages = self.format_messages(messages)

        body = {
            "model": self.model,
            "messages": formatted_messages,
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
            "stream": True,
        }

        if system_prompt:
            body["system"] = system_prompt

        if "tools" in kwargs:
            body["tools"] = self._convert_tools(kwargs["tools"])

        # 解析基础URL
        parsed = urllib.parse.urlparse(self.base_url)
        host = parsed.hostname
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        path = parsed.path.rstrip('/') + "/v1/messages"

        use_ssl = parsed.scheme == "https"
        ctx = ssl.create_default_context() if use_ssl else None

        try:
            if use_ssl:
                conn = http.client.HTTPSConnection(host, port, context=ctx, timeout=120)
            else:
                conn = http.client.HTTPConnection(host, port, timeout=120)

            headers = self._build_headers(stream=True)

            conn.request("POST", path, body=json.dumps(body), headers=headers)
            response = conn.getresponse()

            if response.status != 200:
                error_body = response.read().decode('utf-8', errors='replace')
                raise ValueError(
                    f"Anthropic API错误 (HTTP {response.status}): {error_body}"
                )

            # 逐行读取SSE流
            buffer = ""
            while True:
                chunk = response.read(1)
                if not chunk:
                    break

                buffer += chunk.decode('utf-8', errors='replace')

                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    line = line.strip()

                    if not line:
                        continue

                    if line.startswith("data:"):
                        data_str = line[5:].strip()

                        if data_str == "[DONE]":
                            conn.close()
                            return

                        try:
                            data = json.loads(data_str)
                            event_type = data.get("type", "")

                            # 处理内容块增量事件
                            if event_type == "content_block_delta":
                                delta = data.get("delta", {})
                                if delta.get("type") == "text_delta":
                                    text = delta.get("text", "")
                                    if text:
                                        yield text

                            # 处理工具使用事件
                            elif event_type == "content_block_start":
                                content = data.get("content_block", {})
                                if content.get("type") == "tool_use":
                                    tool_name = content.get("name", "")
                                    yield f"\n[TOOL_CALL_START] {tool_name}\n"

                            elif event_type == "content_block_delta":
                                delta = data.get("delta", {})
                                if delta.get("type") == "input_json_delta":
                                    partial = delta.get("partial_json", "")
                                    if partial:
                                        yield partial

                            elif event_type == "content_block_stop":
                                yield "\n[TOOL_CALL_END]\n"

                            # 流结束
                            elif event_type == "message_stop":
                                conn.close()
                                return

                        except json.JSONDecodeError:
                            continue

            conn.close()

        except (ConnectionError, OSError) as e:
            raise ConnectionError(f"连接Anthropic API失败: {e}")

    def format_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        格式化消息列表为Anthropic API格式

        Anthropic API要求:
        - 第一条消息必须是 user 角色
        - 不支持 system 角色消息（需要通过 system 参数传递）
        - user 和 assistant 消息必须交替出现

        Args:
            messages: 原始消息列表

        Returns:
            格式化后的消息列表
        """
        formatted = []

        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")

            # 跳过system消息（通过system参数传递）
            if role == "system":
                continue

            # Anthropic只支持user和assistant角色
            if role in ("user", "assistant"):
                formatted.append({"role": role, "content": content})
            elif role == "tool":
                # 工具结果转换为user消息
                formatted.append({"role": "user", "content": content})

        # 确保第一条消息是user角色
        if formatted and formatted[0]["role"] != "user":
            formatted.insert(0, {"role": "user", "content": "请继续。"})

        return formatted

    def _build_headers(self, stream: bool = False) -> Dict[str, str]:
        """
        构建Anthropic API请求头

        Args:
            stream: 是否为流式请求

        Returns:
            请求头字典
        """
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": self.API_VERSION,
        }

        if stream:
            headers["Accept"] = "text/event-stream"

        return headers

    def _convert_tools(self, openai_tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        将OpenAI格式的工具定义转换为Anthropic格式

        Args:
            openai_tools: OpenAI格式的工具列表

        Returns:
            Anthropic格式的工具列表
        """
        anthropic_tools = []

        for tool in openai_tools:
            func = tool.get("function", {})
            anth_tool = {
                "name": func.get("name", ""),
                "description": func.get("description", ""),
                "input_schema": func.get("parameters", {"type": "object", "properties": {}}),
            }
            anthropic_tools.append(anth_tool)

        return anthropic_tools

    def _http_request(self, path: str, body: Dict[str, Any]) -> Dict[str, Any]:
        """
        发送HTTP POST请求到Anthropic API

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

            headers = self._build_headers()

            conn.request("POST", full_path, body=json.dumps(body), headers=headers)
            response = conn.getresponse()
            response_body = response.read().decode('utf-8', errors='replace')
            conn.close()

            if response.status != 200:
                raise ValueError(
                    f"Anthropic API错误 (HTTP {response.status}): {response_body}"
                )

            return json.loads(response_body)

        except (ConnectionError, OSError) as e:
            raise ConnectionError(f"连接Anthropic API失败: {e}")
        except json.JSONDecodeError as e:
            raise ValueError(f"解析API响应失败: {e}")

    def _parse_response(self, data: Dict[str, Any]) -> str:
        """
        解析Anthropic API响应

        Args:
            data: API响应JSON数据

        Returns:
            模型的文本响应
        """
        try:
            content_blocks = data.get("content", [])
            text_parts = []
            tool_calls = []

            for block in content_blocks:
                block_type = block.get("type", "")

                if block_type == "text":
                    text_parts.append(block.get("text", ""))
                elif block_type == "tool_use":
                    tool_calls.append(
                        f"[TOOL_CALL] {block.get('name', '')}: "
                        f"{json.dumps(block.get('input', {}))}"
                    )

            result = "\n".join(text_parts)
            if tool_calls:
                result += "\n" + "\n".join(tool_calls)

            return result

        except (KeyError, IndexError) as e:
            raise ValueError(f"解析Anthropic API响应失败: {e}")

    def validate_config(self) -> bool:
        """
        验证Anthropic Provider配置

        Returns:
            配置是否有效
        """
        if not self.model:
            return False
        if not self.api_key:
            return False
        return True

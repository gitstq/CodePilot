"""
Ollama本地模型 Provider

支持通过Ollama本地服务运行的开源大语言模型。
Ollama默认运行在 http://localhost:11434，无需API密钥。
使用Python标准库 http.client 实现HTTP请求，支持流式输出。
"""

import http.client
import json
import urllib.parse
from typing import Any, Dict, Generator, List, Optional

from .base import BaseProvider


class OllamaProvider(BaseProvider):
    """
    Ollama本地模型 Provider

    通过Ollama REST API与本地运行的模型交互。
    无需API密钥，适合离线使用或对隐私有要求的场景。
    """

    def __init__(self, api_key: str = "", model: str = "llama3",
                 base_url: str = "http://localhost:11434",
                 max_tokens: int = 4096, temperature: float = 0.7):
        """
        初始化Ollama Provider

        Args:
            api_key: 未使用（Ollama不需要API密钥）
            model: 模型名称（如 llama3, codellama, mistral 等）
            base_url: Ollama服务地址
            max_tokens: 最大生成token数（对应Ollama的num_predict）
            temperature: 生成温度
        """
        super().__init__(api_key=api_key, model=model, base_url=base_url,
                         max_tokens=max_tokens, temperature=temperature)

    def send_message(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """
        发送消息到Ollama API并获取完整响应

        Args:
            messages: 消息列表
            **kwargs: 额外参数

        Returns:
            模型的文本响应

        Raises:
            ConnectionError: 无法连接到Ollama服务
            ValueError: API返回错误
        """
        body = self._build_request_body(messages, stream=False, **kwargs)
        response_data = self._http_request("/api/chat", body)
        return self._parse_response(response_data)

    def stream_message(self, messages: List[Dict[str, str]], **kwargs) -> Generator[str, None, None]:
        """
        流式发送消息到Ollama API

        Args:
            messages: 消息列表
            **kwargs: 额外参数

        Yields:
            模型响应的文本片段
        """
        body = self._build_request_body(messages, stream=True, **kwargs)

        parsed = urllib.parse.urlparse(self.base_url)
        host = parsed.hostname or "localhost"
        port = parsed.port or 11434
        path = "/api/chat"

        try:
            conn = http.client.HTTPConnection(host, port, timeout=300)

            headers = {
                "Content-Type": "application/json",
            }

            conn.request("POST", path, body=json.dumps(body), headers=headers)
            response = conn.getresponse()

            if response.status != 200:
                error_body = response.read().decode('utf-8', errors='replace')
                raise ValueError(
                    f"Ollama API错误 (HTTP {response.status}): {error_body}"
                )

            # 逐行读取NDJSON流（Ollama使用换行分隔的JSON）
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

                    try:
                        data = json.loads(line)

                        # 提取响应文本
                        message = data.get("message", {})
                        content = message.get("content", "")
                        if content:
                            yield content

                        # 检查是否完成
                        if data.get("done", False):
                            conn.close()
                            return

                    except json.JSONDecodeError:
                        continue

            conn.close()

        except (ConnectionError, OSError) as e:
            raise ConnectionError(
                f"无法连接到Ollama服务 ({self.base_url}): {e}\n"
                f"请确保Ollama已安装并正在运行。安装方法: https://ollama.ai"
            )

    def format_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        格式化消息列表为Ollama API格式

        Ollama API消息格式与OpenAI类似，支持 system, user, assistant 角色。

        Args:
            messages: 原始消息列表

        Returns:
            格式化后的消息列表
        """
        formatted = []

        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")

            # Ollama支持所有标准角色
            if role in ("system", "user", "assistant", "tool"):
                formatted.append({"role": role, "content": content})
            else:
                # 未知角色默认为user
                formatted.append({"role": "user", "content": content})

        return formatted

    def _build_request_body(self, messages: List[Dict[str, str]], stream: bool = False,
                            **kwargs) -> Dict[str, Any]:
        """
        构建Ollama API请求体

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
            "stream": stream,
            "options": {
                "num_predict": kwargs.get("max_tokens", self.max_tokens),
                "temperature": kwargs.get("temperature", self.temperature),
            },
        }

        # 如果有工具定义，添加到请求体
        if "tools" in kwargs:
            body["tools"] = self._convert_tools(kwargs["tools"])

        return body

    def _convert_tools(self, openai_tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        将OpenAI格式的工具定义转换为Ollama格式

        Args:
            openai_tools: OpenAI格式的工具列表

        Returns:
            Ollama格式的工具列表
        """
        ollama_tools = []

        for tool in openai_tools:
            func = tool.get("function", {})
            ollama_tool = {
                "type": "function",
                "function": {
                    "name": func.get("name", ""),
                    "description": func.get("description", ""),
                    "parameters": func.get("parameters", {"type": "object", "properties": {}}),
                },
            }
            ollama_tools.append(ollama_tool)

        return ollama_tools

    def _http_request(self, path: str, body: Dict[str, Any]) -> Dict[str, Any]:
        """
        发送HTTP POST请求到Ollama API

        Args:
            path: API路径
            body: 请求体

        Returns:
            响应JSON数据

        Raises:
            ConnectionError: 无法连接到Ollama服务
            ValueError: API返回错误
        """
        parsed = urllib.parse.urlparse(self.base_url)
        host = parsed.hostname or "localhost"
        port = parsed.port or 11434

        try:
            conn = http.client.HTTPConnection(host, port, timeout=300)

            headers = {
                "Content-Type": "application/json",
            }

            conn.request("POST", path, body=json.dumps(body), headers=headers)
            response = conn.getresponse()
            response_body = response.read().decode('utf-8', errors='replace')
            conn.close()

            if response.status != 200:
                raise ValueError(
                    f"Ollama API错误 (HTTP {response.status}): {response_body}"
                )

            return json.loads(response_body)

        except (ConnectionError, OSError) as e:
            raise ConnectionError(
                f"无法连接到Ollama服务 ({self.base_url}): {e}\n"
                f"请确保Ollama已安装并正在运行。"
            )
        except json.JSONDecodeError as e:
            raise ValueError(f"解析Ollama API响应失败: {e}")

    def _parse_response(self, data: Dict[str, Any]) -> str:
        """
        解析Ollama API响应

        Args:
            data: API响应JSON数据

        Returns:
            模型的文本响应
        """
        try:
            message = data.get("message", {})
            content = message.get("content", "")

            # 检查是否有工具调用
            tool_calls = message.get("tool_calls", [])
            if tool_calls:
                tool_info = []
                for tc in tool_calls:
                    func = tc.get("function", {})
                    tool_info.append(
                        f"[TOOL_CALL] {func.get('name', '')}: "
                        f"{json.dumps(func.get('arguments', {}))}"
                    )
                content += "\n" + "\n".join(tool_info)

            return content

        except (KeyError, IndexError) as e:
            raise ValueError(f"解析Ollama API响应失败: {e}")

    def list_models(self) -> List[str]:
        """
        列出Ollama中可用的模型

        Returns:
            模型名称列表

        Raises:
            ConnectionError: 无法连接到Ollama服务
        """
        parsed = urllib.parse.urlparse(self.base_url)
        host = parsed.hostname or "localhost"
        port = parsed.port or 11434

        try:
            conn = http.client.HTTPConnection(host, port, timeout=10)
            conn.request("GET", "/api/tags")
            response = conn.getresponse()
            response_body = response.read().decode('utf-8', errors='replace')
            conn.close()

            if response.status != 200:
                return []

            data = json.loads(response_body)
            models = data.get("models", [])
            return [m.get("name", "") for m in models]

        except (ConnectionError, OSError, json.JSONDecodeError):
            return []

    def validate_config(self) -> bool:
        """
        验证Ollama Provider配置

        Ollama只需要模型名称，不需要API密钥。

        Returns:
            配置是否有效
        """
        return bool(self.model)

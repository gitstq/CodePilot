"""
Provider模块测试

测试各Provider的初始化、消息格式化和配置验证。
注意：不进行实际API调用（需要网络和API密钥）。
"""

import json
import os
import sys
import tempfile
import unittest

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from codepilot.providers.base import BaseProvider
from codepilot.providers.openai import OpenAIProvider
from codepilot.providers.anthropic import AnthropicProvider
from codepilot.providers.ollama import OllamaProvider
from codepilot.providers import get_provider, PROVIDER_REGISTRY


class TestBaseProvider(unittest.TestCase):
    """测试Provider基类"""

    def test_cannot_instantiate_base(self):
        """测试不能直接实例化基类"""
        with self.assertRaises(TypeError):
            BaseProvider()

    def test_sse_parsing(self):
        """测试SSE行解析"""
        provider = OpenAIProvider()  # 使用子类实例测试

        # 正常数据行
        result = provider._parse_sse_line('data: {"key": "value"}')
        self.assertIsNotNone(result)
        self.assertEqual(result["key"], "value")

        # 空行
        result = provider._parse_sse_line('')
        self.assertIsNone(result)

        # 非数据行
        result = provider._parse_sse_line(': comment')
        self.assertIsNone(result)

        # [DONE] 标记
        result = provider._parse_sse_line('data: [DONE]')
        self.assertIsNotNone(result)
        self.assertTrue(result.get("done", False))

        # 无效JSON
        result = provider._parse_sse_line('data: not json')
        self.assertIsNone(result)


class TestOpenAIProvider(unittest.TestCase):
    """测试OpenAI Provider"""

    def test_init_default(self):
        """测试默认初始化"""
        provider = OpenAIProvider()
        self.assertEqual(provider.model, "gpt-3.5-turbo")
        self.assertEqual(provider.base_url, "https://api.openai.com")
        self.assertEqual(provider.max_tokens, 4096)

    def test_init_custom(self):
        """测试自定义初始化"""
        provider = OpenAIProvider(
            api_key="test-key",
            model="gpt-4",
            base_url="https://custom.api.com",
            max_tokens=8192,
            temperature=0.5
        )
        self.assertEqual(provider.api_key, "test-key")
        self.assertEqual(provider.model, "gpt-4")
        self.assertEqual(provider.base_url, "https://custom.api.com")
        self.assertEqual(provider.max_tokens, 8192)
        self.assertEqual(provider.temperature, 0.5)

    def test_build_request_body(self):
        """测试请求体构建"""
        provider = OpenAIProvider(api_key="test", model="gpt-3.5-turbo")
        messages = [
            {"role": "user", "content": "你好"}
        ]
        body = provider._build_request_body(messages, stream=False)

        self.assertEqual(body["model"], "gpt-3.5-turbo")
        self.assertEqual(body["stream"], False)
        self.assertEqual(len(body["messages"]), 1)
        self.assertEqual(body["messages"][0]["role"], "user")

    def test_build_request_body_with_tools(self):
        """测试带工具的请求体构建"""
        provider = OpenAIProvider()
        messages = [{"role": "user", "content": "test"}]
        tools = [{
            "type": "function",
            "function": {
                "name": "test_tool",
                "description": "A test tool",
                "parameters": {"type": "object", "properties": {}}
            }
        }]

        body = provider._build_request_body(messages, tools=tools)
        self.assertIn("tools", body)
        self.assertEqual(len(body["tools"]), 1)

    def test_parse_response(self):
        """测试响应解析"""
        provider = OpenAIProvider()

        # 正常响应
        response_data = {
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": "你好！"
                }
            }]
        }
        result = provider._parse_response(response_data)
        self.assertEqual(result, "你好！")

    def test_parse_response_with_tool_calls(self):
        """测试带工具调用的响应解析"""
        provider = OpenAIProvider()

        response_data = {
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [{
                        "id": "call_1",
                        "type": "function",
                        "function": {
                            "name": "read_file",
                            "arguments": '{"path": "test.py"}'
                        }
                    }]
                }
            }]
        }
        result = provider._parse_response(response_data)
        self.assertIn("[TOOL_CALL]", result)
        self.assertIn("read_file", result)

    def test_validate_config(self):
        """测试配置验证"""
        provider = OpenAIProvider(model="gpt-3.5-turbo")
        self.assertTrue(provider.validate_config())

        provider_no_model = OpenAIProvider(model="")
        self.assertFalse(provider_no_model.validate_config())

    def test_get_model_info(self):
        """测试获取模型信息"""
        provider = OpenAIProvider(model="gpt-4", base_url="https://api.openai.com")
        info = provider.get_model_info()
        self.assertEqual(info["model"], "gpt-4")
        self.assertEqual(info["base_url"], "https://api.openai.com")


class TestAnthropicProvider(unittest.TestCase):
    """测试Anthropic Provider"""

    def test_init_default(self):
        """测试默认初始化"""
        provider = AnthropicProvider()
        self.assertEqual(provider.model, "claude-3-haiku-20240307")
        self.assertEqual(provider.base_url, "https://api.anthropic.com")

    def test_format_messages(self):
        """测试消息格式化"""
        provider = AnthropicProvider()

        messages = [
            {"role": "system", "content": "你是助手"},
            {"role": "user", "content": "你好"},
            {"role": "assistant", "content": "你好！"},
            {"role": "user", "content": "再见"},
        ]

        formatted = provider.format_messages(messages)

        # system消息应被移除
        self.assertEqual(len(formatted), 3)
        # 第一条应该是user
        self.assertEqual(formatted[0]["role"], "user")

    def test_format_messages_system_only(self):
        """测试只有system消息时的格式化"""
        provider = AnthropicProvider()

        messages = [
            {"role": "system", "content": "你是助手"},
        ]

        formatted = provider.format_messages(messages)
        self.assertEqual(len(formatted), 0)

    def test_convert_tools(self):
        """测试工具格式转换"""
        provider = AnthropicProvider()

        openai_tools = [{
            "type": "function",
            "function": {
                "name": "read_file",
                "description": "读取文件",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"}
                    }
                }
            }
        }]

        anthropic_tools = provider._convert_tools(openai_tools)
        self.assertEqual(len(anthropic_tools), 1)
        self.assertEqual(anthropic_tools[0]["name"], "read_file")
        self.assertIn("input_schema", anthropic_tools[0])

    def test_validate_config(self):
        """测试配置验证"""
        provider = AnthropicProvider(api_key="test-key", model="claude-3-haiku-20240307")
        self.assertTrue(provider.validate_config())

        provider_no_key = AnthropicProvider(api_key="", model="claude-3-haiku-20240307")
        self.assertFalse(provider_no_key.validate_config())

    def test_parse_response(self):
        """测试响应解析"""
        provider = AnthropicProvider()

        response_data = {
            "content": [
                {"type": "text", "text": "你好！"},
            ]
        }
        result = provider._parse_response(response_data)
        self.assertEqual(result, "你好！")

    def test_parse_response_with_tool_use(self):
        """测试带工具使用的响应解析"""
        provider = AnthropicProvider()

        response_data = {
            "content": [
                {"type": "text", "text": "让我来读取文件。"},
                {
                    "type": "tool_use",
                    "id": "toolu_1",
                    "name": "read_file",
                    "input": {"path": "test.py"}
                }
            ]
        }
        result = provider._parse_response(response_data)
        self.assertIn("让我来读取文件", result)
        self.assertIn("[TOOL_CALL]", result)
        self.assertIn("read_file", result)


class TestOllamaProvider(unittest.TestCase):
    """测试Ollama Provider"""

    def test_init_default(self):
        """测试默认初始化"""
        provider = OllamaProvider()
        self.assertEqual(provider.model, "llama3")
        self.assertEqual(provider.base_url, "http://localhost:11434")

    def test_init_custom_host(self):
        """测试自定义Ollama服务地址"""
        provider = OllamaProvider(base_url="http://192.168.1.100:11434")
        self.assertEqual(provider.base_url, "http://192.168.1.100:11434")

    def test_format_messages(self):
        """测试消息格式化"""
        provider = OllamaProvider()

        messages = [
            {"role": "system", "content": "你是助手"},
            {"role": "user", "content": "你好"},
        ]

        formatted = provider.format_messages(messages)
        self.assertEqual(len(formatted), 2)
        self.assertEqual(formatted[0]["role"], "system")
        self.assertEqual(formatted[1]["role"], "user")

    def test_build_request_body(self):
        """测试请求体构建"""
        provider = OllamaProvider(model="llama3")
        messages = [{"role": "user", "content": "你好"}]

        body = provider._build_request_body(messages, stream=False)
        self.assertEqual(body["model"], "llama3")
        self.assertEqual(body["stream"], False)
        self.assertIn("options", body)
        self.assertIn("num_predict", body["options"])

    def test_validate_config(self):
        """测试配置验证"""
        provider = OllamaProvider(model="llama3")
        self.assertTrue(provider.validate_config())

        provider_no_model = OllamaProvider(model="")
        self.assertFalse(provider_no_model.validate_config())

    def test_parse_response(self):
        """测试响应解析"""
        provider = OllamaProvider()

        response_data = {
            "message": {
                "role": "assistant",
                "content": "你好！"
            },
            "done": True
        }
        result = provider._parse_response(response_data)
        self.assertEqual(result, "你好！")


class TestProviderRegistry(unittest.TestCase):
    """测试Provider注册表"""

    def test_get_known_provider(self):
        """测试获取已知Provider"""
        provider = get_provider("openai", api_key="test", model="gpt-3.5-turbo")
        self.assertIsInstance(provider, OpenAIProvider)

        provider = get_provider("anthropic", api_key="test", model="claude-3-haiku-20240307")
        self.assertIsInstance(provider, AnthropicProvider)

        provider = get_provider("ollama", model="llama3")
        self.assertIsInstance(provider, OllamaProvider)

    def test_get_unknown_provider(self):
        """测试获取未知Provider"""
        with self.assertRaises(ValueError):
            get_provider("unknown_provider")

    def test_registry_completeness(self):
        """测试注册表完整性"""
        self.assertIn("openai", PROVIDER_REGISTRY)
        self.assertIn("anthropic", PROVIDER_REGISTRY)
        self.assertIn("ollama", PROVIDER_REGISTRY)


if __name__ == '__main__':
    unittest.main()

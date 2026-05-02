"""
Agent核心模块测试

测试Agent的初始化、工具调用解析、上下文管理等核心逻辑。
使用unittest框架，无需外部依赖。
"""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from codepilot.agent import Agent
from codepilot.config import Config
from codepilot.utils import estimate_tokens


class TestAgentInit(unittest.TestCase):
    """测试Agent初始化"""

    def test_agent_creation(self):
        """测试Agent基本创建"""
        # 使用临时目录作为配置
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "config.json")
            config = Config(config_path)
            config.set("provider", "openai")
            config.set("model", "gpt-3.5-turbo")
            config.set("openai_api_key", "test-key")

            with tempfile.TemporaryDirectory() as workdir:
                agent = Agent(config, workdir)

                # 验证Agent基本属性
                self.assertIsNotNone(agent)
                self.assertEqual(agent.workdir, workdir)
                self.assertEqual(len(agent.history), 0)
                self.assertEqual(agent.total_tokens_used, 0)

    def test_agent_tools_registered(self):
        """测试工具是否正确注册"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "config.json")
            config = Config(config_path)

            with tempfile.TemporaryDirectory() as workdir:
                agent = Agent(config, workdir)

                # 验证工具已注册
                tools = agent.tool_registry.list_tools()
                self.assertIn("read_file", tools)
                self.assertIn("write_file", tools)
                self.assertIn("edit_file", tools)
                self.assertIn("list_dir", tools)
                self.assertIn("run_command", tools)
                self.assertIn("grep_search", tools)
                self.assertIn("glob_search", tools)
                self.assertIn("fetch_url", tools)
                self.assertIn("web_search", tools)

    def test_agent_stats(self):
        """测试Agent统计信息"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "config.json")
            config = Config(config_path)

            with tempfile.TemporaryDirectory() as workdir:
                agent = Agent(config, workdir)
                stats = agent.get_stats()

                self.assertEqual(stats["history_length"], 0)
                self.assertEqual(stats["total_tokens_used"], 0)
                self.assertIsInstance(stats["available_tools"], list)


class TestToolCallParsing(unittest.TestCase):
    """测试工具调用解析"""

    def setUp(self):
        """测试前准备"""
        self.tmpdir = tempfile.mkdtemp()
        config_path = os.path.join(self.tmpdir, "config.json")
        self.config = Config(config_path)
        self.agent = Agent(self.config, self.tmpdir)

    def tearDown(self):
        """测试后清理"""
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_parse_single_tool_call(self):
        """测试解析单个工具调用"""
        response = '''让我来读取这个文件。

[TOOL_CALL]
{"name": "read_file", "arguments": {"path": "test.py"}}
[/TOOL_CALL]

然后分析内容。'''

        calls = self.agent._parse_tool_calls(response)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["name"], "read_file")
        self.assertEqual(calls[0]["arguments"]["path"], "test.py")

    def test_parse_multiple_tool_calls(self):
        """测试解析多个工具调用"""
        response = '''[TOOL_CALL]
{"name": "read_file", "arguments": {"path": "a.py"}}
[/TOOL_CALL]

[TOOL_CALL]
{"name": "read_file", "arguments": {"path": "b.py"}}
[/TOOL_CALL]'''

        calls = self.agent._parse_tool_calls(response)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["name"], "read_file")
        self.assertEqual(calls[1]["name"], "read_file")

    def test_parse_no_tool_calls(self):
        """测试没有工具调用的情况"""
        response = "这是一个普通的回复，没有工具调用。"
        calls = self.agent._parse_tool_calls(response)
        self.assertEqual(len(calls), 0)

    def test_parse_tool_call_with_complex_args(self):
        """测试解析带复杂参数的工具调用"""
        response = '''[TOOL_CALL]
{"name": "run_command", "arguments": {"command": "python test.py", "timeout": 30}}
[/TOOL_CALL]'''

        calls = self.agent._parse_tool_calls(response)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["name"], "run_command")
        self.assertEqual(calls[0]["arguments"]["command"], "python test.py")
        self.assertEqual(calls[0]["arguments"]["timeout"], 30)

    def test_remove_tool_calls_from_response(self):
        """测试从响应中移除工具调用标记"""
        response = '''让我来读取文件。

[TOOL_CALL]
{"name": "read_file", "arguments": {"path": "test.py"}}
[/TOOL_CALL]

然后分析内容。'''

        cleaned = self.agent._remove_tool_calls_from_response(response)
        self.assertNotIn("[TOOL_CALL]", cleaned)
        self.assertNotIn("[/TOOL_CALL]", cleaned)
        self.assertIn("让我来读取文件", cleaned)
        self.assertIn("然后分析内容", cleaned)


class TestContextManagement(unittest.TestCase):
    """测试上下文窗口管理"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        config_path = os.path.join(self.tmpdir, "config.json")
        self.config = Config(config_path)
        self.config.set("max_history", 10)
        self.agent = Agent(self.config, self.tmpdir)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_empty_history(self):
        """测试空历史"""
        managed = self.agent._manage_context([])
        self.assertEqual(len(managed), 0)

    def test_short_history_preserved(self):
        """测试短历史完整保留"""
        history = [
            {"role": "user", "content": "你好"},
            {"role": "assistant", "content": "你好！有什么可以帮你的？"},
        ]
        managed = self.agent._manage_context(history)
        self.assertEqual(len(managed), 2)

    def test_long_history_truncated(self):
        """测试长历史被截断"""
        history = []
        for i in range(100):
            history.append({"role": "user", "content": f"消息 {i}"})
            history.append({"role": "assistant", "content": f"回复 {i}"})

        managed = self.agent._manage_context(history)
        # 应该被截断到max_history设置
        self.assertLessEqual(len(managed), self.config.get("max_history", 50) * 2)

    def test_clear_history(self):
        """测试清空历史"""
        self.agent.history = [
            {"role": "user", "content": "测试"},
            {"role": "assistant", "content": "回复"},
        ]
        self.agent.total_tokens_used = 100

        self.agent.clear_history()
        self.assertEqual(len(self.agent.history), 0)
        self.assertEqual(self.agent.total_tokens_used, 0)


class TestSystemPrompt(unittest.TestCase):
    """测试系统提示词构建"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        config_path = os.path.join(self.tmpdir, "config.json")
        self.config = Config(config_path)
        self.agent = Agent(self.config, self.tmpdir)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_system_prompt_contains_tool_descriptions(self):
        """测试系统提示词包含工具描述"""
        prompt = self.agent._build_system_prompt()
        self.assertIn("CodePilot", prompt)
        self.assertIn("read_file", prompt)
        self.assertIn("write_file", prompt)
        self.assertIn("run_command", prompt)

    def test_system_prompt_contains_tool_call_format(self):
        """测试系统提示词包含工具调用格式说明"""
        prompt = self.agent._build_system_prompt()
        self.assertIn("[TOOL_CALL]", prompt)
        self.assertIn("[/TOOL_CALL]", prompt)


class TestTokenEstimation(unittest.TestCase):
    """测试Token估算"""

    def test_empty_text(self):
        """测试空文本"""
        self.assertEqual(estimate_tokens(""), 0)

    def test_english_text(self):
        """测试英文文本"""
        tokens = estimate_tokens("Hello, world!")
        self.assertGreater(tokens, 0)

    def test_chinese_text(self):
        """测试中文文本"""
        tokens = estimate_tokens("你好，世界！")
        self.assertGreater(tokens, 0)

    def test_mixed_text(self):
        """测试中英混合文本"""
        tokens = estimate_tokens("Hello你好World世界")
        self.assertGreater(tokens, 0)


if __name__ == '__main__':
    unittest.main()

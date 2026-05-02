"""
Tools模块测试

测试各工具的执行功能，使用临时文件和目录进行测试。
"""

import json
import os
import sys
import tempfile
import unittest
import shutil

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from codepilot.tools.file_ops import ReadFileTool, WriteFileTool, EditFileTool, ListDirTool
from codepilot.tools.shell import RunCommandTool
from codepilot.tools.search import GrepSearchTool, GlobSearchTool
from codepilot.tools.web import FetchURLTool, WebSearchTool
from codepilot.tools.base import BaseTool, ToolRegistry


class TestReadFileTool(unittest.TestCase):
    """测试文件读取工具"""

    def setUp(self):
        """创建临时目录和测试文件"""
        self.tmpdir = tempfile.mkdtemp()
        self.tool = ReadFileTool(workdir=self.tmpdir)

        # 创建测试文件
        self.test_file = os.path.join(self.tmpdir, "test.txt")
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write("第一行\n第二行\n第三行\n第四行\n第五行\n")

    def tearDown(self):
        """清理临时目录"""
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_read_entire_file(self):
        """测试读取整个文件"""
        result = self.tool.execute(path="test.txt")
        self.assertIn("第一行", result)
        self.assertIn("第五行", result)
        self.assertIn("共 5 行", result)

    def test_read_file_range(self):
        """测试读取文件指定范围"""
        result = self.tool.execute(path="test.txt", start_line=2, end_line=4)
        self.assertNotIn("第一行", result)
        self.assertIn("第二行", result)
        self.assertIn("第四行", result)
        self.assertNotIn("第五行", result)

    def test_read_nonexistent_file(self):
        """测试读取不存在的文件"""
        result = self.tool.execute(path="nonexistent.txt")
        self.assertIn("错误", result)
        self.assertIn("不存在", result)

    def test_read_file_with_line_numbers(self):
        """测试行号显示"""
        result = self.tool.execute(path="test.txt")
        self.assertIn("1", result)  # 第一行行号
        self.assertIn("5", result)  # 第五行行号


class TestWriteFileTool(unittest.TestCase):
    """测试文件写入工具"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.tool = WriteFileTool(workdir=self.tmpdir)

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_write_new_file(self):
        """测试写入新文件"""
        result = self.tool.execute(path="new.txt", content="Hello, World!")
        self.assertIn("成功", result)

        # 验证文件内容
        with open(os.path.join(self.tmpdir, "new.txt"), 'r') as f:
            self.assertEqual(f.read(), "Hello, World!")

    def test_write_with_subdirectory(self):
        """测试写入到子目录（自动创建）"""
        result = self.tool.execute(
            path="sub/dir/file.txt",
            content="内容"
        )
        self.assertIn("成功", result)

        # 验证文件存在
        self.assertTrue(os.path.exists(
            os.path.join(self.tmpdir, "sub", "dir", "file.txt")
        ))

    def test_write_overwrite(self):
        """测试覆盖已有文件"""
        # 先写入
        self.tool.execute(path="overwrite.txt", content="原始内容")
        # 再覆盖
        self.tool.execute(path="overwrite.txt", content="新内容")

        with open(os.path.join(self.tmpdir, "overwrite.txt"), 'r') as f:
            self.assertEqual(f.read(), "新内容")


class TestEditFileTool(unittest.TestCase):
    """测试文件编辑工具"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.tool = EditFileTool(workdir=self.tmpdir)

        # 创建测试文件
        self.test_file = os.path.join(self.tmpdir, "edit.txt")
        with open(self.test_file, 'w', encoding='utf-8') as f:
            f.write("def hello():\n    print('hello')\n\ndef world():\n    print('world')\n")

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_edit_replace(self):
        """测试搜索替换"""
        result = self.tool.execute(
            path="edit.txt",
            old_text="print('hello')",
            new_text="print('你好')"
        )
        self.assertIn("成功", result)

        # 验证修改
        with open(self.test_file, 'r') as f:
            content = f.read()
        self.assertIn("print('你好')", content)
        self.assertNotIn("print('hello')", content)

    def test_edit_not_found(self):
        """测试替换未找到的文本"""
        result = self.tool.execute(
            path="edit.txt",
            old_text="不存在的内容",
            new_text="新内容"
        )
        self.assertIn("错误", result)
        self.assertIn("未找到", result)

    def test_edit_nonexistent_file(self):
        """测试编辑不存在的文件"""
        result = self.tool.execute(
            path="nonexistent.txt",
            old_text="a",
            new_text="b"
        )
        self.assertIn("错误", result)


class TestListDirTool(unittest.TestCase):
    """测试目录列表工具"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.tool = ListDirTool(workdir=self.tmpdir)

        # 创建测试文件和目录
        with open(os.path.join(self.tmpdir, "file1.txt"), 'w') as f:
            f.write("test")
        with open(os.path.join(self.tmpdir, "file2.py"), 'w') as f:
            f.write("test")
        os.makedirs(os.path.join(self.tmpdir, "subdir"))

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_list_current_dir(self):
        """测试列出当前目录"""
        result = self.tool.execute(path=".")
        self.assertIn("file1.txt", result)
        self.assertIn("file2.py", result)
        self.assertIn("subdir", result)

    def test_list_with_pattern(self):
        """测试带过滤模式列出"""
        result = self.tool.execute(path=".", pattern="*.py")
        self.assertIn("file2.py", result)
        self.assertNotIn("file1.txt", result)

    def test_list_nonexistent_dir(self):
        """测试列出不存在的目录"""
        result = self.tool.execute(path="nonexistent")
        self.assertIn("错误", result)


class TestRunCommandTool(unittest.TestCase):
    """测试Shell命令执行工具"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.tool = RunCommandTool(workdir=self.tmpdir)

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_run_simple_command(self):
        """测试执行简单命令"""
        result = self.tool.execute(command="echo hello")
        self.assertIn("hello", result)
        self.assertIn("成功", result)

    def test_run_python_command(self):
        """测试执行Python命令"""
        result = self.tool.execute(command='python3 -c "print(1+1)"')
        self.assertIn("2", result)

    def test_run_list_command(self):
        """测试执行ls命令"""
        # 创建一个文件
        with open(os.path.join(self.tmpdir, "test.txt"), 'w') as f:
            f.write("test")

        result = self.tool.execute(command="ls")
        self.assertIn("test.txt", result)

    def test_dangerous_command_blocked(self):
        """测试危险命令被阻止"""
        result = self.tool.execute(command="rm -rf /")
        self.assertIn("危险命令", result)

    def test_command_timeout(self):
        """测试命令超时"""
        result = self.tool.execute(command="sleep 10", timeout=1)
        self.assertTrue("超时" in result or "timed out" in result)


class TestGrepSearchTool(unittest.TestCase):
    """测试文件内容搜索工具"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.tool = GrepSearchTool(workdir=self.tmpdir)

        # 创建测试文件
        with open(os.path.join(self.tmpdir, "test1.py"), 'w') as f:
            f.write("def hello():\n    print('hello')\n\nclass MyClass:\n    pass\n")
        with open(os.path.join(self.tmpdir, "test2.py"), 'w') as f:
            f.write("def world():\n    print('world')\n")

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_search_pattern(self):
        """测试搜索模式"""
        result = self.tool.execute(pattern="def")
        self.assertIn("test1.py", result)
        self.assertIn("test2.py", result)

    def test_search_specific_file(self):
        """测试在特定文件中搜索"""
        result = self.tool.execute(pattern="MyClass", path="test1.py")
        self.assertIn("MyClass", result)

    def test_search_with_file_pattern(self):
        """测试带文件过滤的搜索"""
        result = self.tool.execute(pattern="hello", file_pattern="*.py")
        self.assertIn("hello", result)

    def test_search_no_results(self):
        """测试无结果搜索"""
        result = self.tool.execute(pattern="nonexistent_pattern_xyz")
        self.assertIn("未找到", result)

    def test_search_invalid_regex(self):
        """测试无效正则表达式"""
        result = self.tool.execute(pattern="[invalid")
        self.assertIn("错误", result)


class TestGlobSearchTool(unittest.TestCase):
    """测试文件名匹配工具"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.tool = GlobSearchTool(workdir=self.tmpdir)

        # 创建测试文件结构
        os.makedirs(os.path.join(self.tmpdir, "src", "utils"))
        with open(os.path.join(self.tmpdir, "main.py"), 'w') as f:
            f.write("")
        with open(os.path.join(self.tmpdir, "test_main.py"), 'w') as f:
            f.write("")
        with open(os.path.join(self.tmpdir, "src", "app.py"), 'w') as f:
            f.write("")
        with open(os.path.join(self.tmpdir, "src", "utils", "helper.py"), 'w') as f:
            f.write("")

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_glob_simple_pattern(self):
        """测试简单通配符"""
        result = self.tool.execute(pattern="*.py")
        self.assertIn("main.py", result)
        self.assertIn("test_main.py", result)

    def test_glob_recursive_pattern(self):
        """测试递归通配符"""
        result = self.tool.execute(pattern="**/*.py")
        self.assertIn("main.py", result)
        self.assertIn("app.py", result)
        self.assertIn("helper.py", result)

    def test_glob_prefix_pattern(self):
        """测试前缀匹配"""
        result = self.tool.execute(pattern="test_*")
        self.assertIn("test_main.py", result)
        # 验证只返回test_开头的文件（不包含main.py单独出现的结果行）
        for line in result.split('\n'):
            if 'main.py' in line and 'test_main.py' not in line:
                self.fail(f"不应包含非test_前缀的main.py: {line}")


class TestToolRegistry(unittest.TestCase):
    """测试工具注册表"""

    def test_register_and_get(self):
        """测试注册和获取工具"""
        registry = ToolRegistry()
        tool = ReadFileTool(workdir="/tmp")
        registry.register(tool)

        retrieved = registry.get("read_file")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "read_file")

    def test_get_nonexistent_tool(self):
        """测试获取不存在的工具"""
        registry = ToolRegistry()
        self.assertIsNone(registry.get("nonexistent"))

    def test_list_tools(self):
        """测试列出所有工具"""
        registry = ToolRegistry()
        registry.register(ReadFileTool(workdir="/tmp"))
        registry.register(WriteFileTool(workdir="/tmp"))

        tools = registry.list_tools()
        self.assertIn("read_file", tools)
        self.assertIn("write_file", tools)

    def test_duplicate_registration(self):
        """测试重复注册"""
        registry = ToolRegistry()
        registry.register(ReadFileTool(workdir="/tmp"))

        with self.assertRaises(ValueError):
            registry.register(ReadFileTool(workdir="/tmp"))

    def test_execute_tool(self):
        """测试通过注册表执行工具"""
        with tempfile.TemporaryDirectory() as tmpdir:
            registry = ToolRegistry()
            registry.register(ReadFileTool(workdir=tmpdir))

            # 创建测试文件
            test_file = os.path.join(tmpdir, "test.txt")
            with open(test_file, 'w') as f:
                f.write("hello")

            result = registry.execute("read_file", path="test.txt")
            self.assertIn("hello", result)

    def test_execute_nonexistent_tool(self):
        """测试执行不存在的工具"""
        registry = ToolRegistry()
        with self.assertRaises(ValueError):
            registry.execute("nonexistent_tool")


if __name__ == '__main__':
    unittest.main()

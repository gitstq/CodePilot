"""
文件操作工具

提供文件读取、写入、编辑和目录列表等功能。
所有文件操作都包含路径安全检查，防止路径遍历攻击。
"""

import os
from typing import Any, Dict

from .base import BaseTool
from ..utils import safe_path, truncate_output, count_lines


class ReadFileTool(BaseTool):
    """
    文件读取工具

    读取指定文件的内容，支持行号范围选择。
    """

    name = "read_file"
    description = "读取文件内容。可以指定起始行和结束行来读取文件的部分内容。"

    parameters_schema = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "要读取的文件路径（相对于工作目录或绝对路径）"
            },
            "start_line": {
                "type": "integer",
                "description": "起始行号（从1开始），默认为1"
            },
            "end_line": {
                "type": "integer",
                "description": "结束行号（包含），默认为文件末尾"
            },
        },
        "required": ["path"],
    }

    def __init__(self, workdir: str = "."):
        """
        初始化文件读取工具

        Args:
            workdir: 工作目录（用于相对路径解析和安全检查）
        """
        super().__init__()
        self.workdir = os.path.abspath(workdir)

    def execute(self, path: str, start_line: int = 1, end_line: int = -1, **kwargs) -> str:
        """
        读取文件内容

        Args:
            path: 文件路径
            start_line: 起始行号
            end_line: 结束行号（-1表示到文件末尾）
            **kwargs: 额外参数（忽略）

        Returns:
            文件内容（带行号）或错误信息
        """
        try:
            # 解析为绝对路径
            if not os.path.isabs(path):
                abs_path = os.path.join(self.workdir, path)
            else:
                abs_path = path

            # 安全检查
            abs_path = safe_path(self.workdir, abs_path)

            # 检查文件是否存在
            if not os.path.isfile(abs_path):
                return f"错误: 文件不存在 - '{path}'"

            # 检查文件大小（防止读取过大的文件）
            file_size = os.path.getsize(abs_path)
            if file_size > 10 * 1024 * 1024:  # 10MB限制
                return f"错误: 文件过大 ({file_size / 1024 / 1024:.1f} MB)，超过10MB限制"

            # 读取文件内容
            try:
                with open(abs_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
            except UnicodeDecodeError:
                try:
                    with open(abs_path, 'r', encoding='gbk') as f:
                        lines = f.readlines()
                except UnicodeDecodeError:
                    return f"错误: 无法解码文件 '{path}'，请确认文件编码"

            total_lines = len(lines)

            # 调整行号范围
            if start_line < 1:
                start_line = 1
            if end_line < 0 or end_line > total_lines:
                end_line = total_lines

            # 截取指定范围
            selected_lines = lines[start_line - 1:end_line]

            # 格式化输出（带行号）
            result_lines = []
            for i, line in enumerate(selected_lines):
                line_num = start_line + i
                # 去除行尾换行符
                content = line.rstrip('\n\r')
                result_lines.append(f"  {line_num:>5} | {content}")

            header = f"文件: {path} (共 {total_lines} 行)"
            if start_line > 1 or end_line < total_lines:
                header += f" [显示第 {start_line}-{end_line} 行]"

            result = header + "\n" + "-" * 60 + "\n" + "\n".join(result_lines)

            # 截断过长输出
            return truncate_output(result, max_length=16000)

        except PermissionError:
            return f"错误: 没有权限读取文件 '{path}'"
        except Exception as e:
            return f"错误: 读取文件失败 - {e}"


class WriteFileTool(BaseTool):
    """
    文件写入工具

    将内容写入指定文件。如果文件已存在则覆盖。
    """

    name = "write_file"
    description = "将内容写入文件。如果文件已存在则覆盖。会自动创建父目录。"

    parameters_schema = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "要写入的文件路径"
            },
            "content": {
                "type": "string",
                "description": "要写入的文件内容"
            },
        },
        "required": ["path", "content"],
    }

    def __init__(self, workdir: str = "."):
        """
        初始化文件写入工具

        Args:
            workdir: 工作目录
        """
        super().__init__()
        self.workdir = os.path.abspath(workdir)

    def execute(self, path: str, content: str = "", **kwargs) -> str:
        """
        写入文件内容

        Args:
            path: 文件路径
            content: 文件内容
            **kwargs: 额外参数（忽略）

        Returns:
            操作结果信息
        """
        try:
            # 解析为绝对路径
            if not os.path.isabs(path):
                abs_path = os.path.join(self.workdir, path)
            else:
                abs_path = path

            # 安全检查
            abs_path = safe_path(self.workdir, abs_path)

            # 创建父目录
            parent_dir = os.path.dirname(abs_path)
            if parent_dir and not os.path.exists(parent_dir):
                os.makedirs(parent_dir, exist_ok=True)

            # 写入文件
            with open(abs_path, 'w', encoding='utf-8') as f:
                f.write(content)

            line_count = count_lines(content)
            file_size = len(content.encode('utf-8'))

            return f"成功: 已写入文件 '{path}' ({line_count} 行, {file_size} 字节)"

        except PermissionError:
            return f"错误: 没有权限写入文件 '{path}'"
        except Exception as e:
            return f"错误: 写入文件失败 - {e}"


class EditFileTool(BaseTool):
    """
    文件编辑工具

    通过搜索和替换的方式编辑文件内容。
    """

    name = "edit_file"
    description = "编辑文件内容。通过搜索指定文本并替换为新文本。适合做局部修改。"

    parameters_schema = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "要编辑的文件路径"
            },
            "old_text": {
                "type": "string",
                "description": "要被替换的原始文本"
            },
            "new_text": {
                "type": "string",
                "description": "替换后的新文本"
            },
        },
        "required": ["path", "old_text", "new_text"],
    }

    def __init__(self, workdir: str = "."):
        """
        初始化文件编辑工具

        Args:
            workdir: 工作目录
        """
        super().__init__()
        self.workdir = os.path.abspath(workdir)

    def execute(self, path: str, old_text: str = "", new_text: str = "", **kwargs) -> str:
        """
        编辑文件内容（搜索替换）

        Args:
            path: 文件路径
            old_text: 要替换的原始文本
            new_text: 替换后的新文本
            **kwargs: 额外参数（忽略）

        Returns:
            操作结果信息
        """
        try:
            # 解析为绝对路径
            if not os.path.isabs(path):
                abs_path = os.path.join(self.workdir, path)
            else:
                abs_path = path

            # 安全检查
            abs_path = safe_path(self.workdir, abs_path)

            # 检查文件是否存在
            if not os.path.isfile(abs_path):
                return f"错误: 文件不存在 - '{path}'"

            # 读取原始内容
            with open(abs_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 检查是否找到要替换的文本
            if old_text not in content:
                # 尝试去除首尾空白后匹配
                if old_text.strip() in content:
                    return "错误: 找到近似匹配，请检查文本的首尾空白字符（空格、换行等）"
                return f"错误: 在文件中未找到指定的文本。请确保old_text与文件内容完全一致（包括缩进和换行）。"

            # 执行替换（只替换第一个匹配）
            new_content = content.replace(old_text, new_text, 1)

            # 写入文件
            with open(abs_path, 'w', encoding='utf-8') as f:
                f.write(new_content)

            # 统计变更
            old_lines = count_lines(old_text)
            new_lines = count_lines(new_text)

            return (f"成功: 已编辑文件 '{path}' "
                    f"(替换了 {old_lines} 行为 {new_lines} 行)")

        except PermissionError:
            return f"错误: 没有权限编辑文件 '{path}'"
        except Exception as e:
            return f"错误: 编辑文件失败 - {e}"


class ListDirTool(BaseTool):
    """
    目录列表工具

    列出指定目录下的文件和子目录。
    """

    name = "list_dir"
    description = "列出目录下的文件和子目录。可以指定路径和是否递归显示。"

    parameters_schema = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "要列出的目录路径，默认为当前工作目录"
            },
            "pattern": {
                "type": "string",
                "description": "文件名过滤模式（如 *.py），默认显示所有文件"
            },
        },
        "required": [],
    }

    def __init__(self, workdir: str = "."):
        """
        初始化目录列表工具

        Args:
            workdir: 工作目录
        """
        super().__init__()
        self.workdir = os.path.abspath(workdir)

    def execute(self, path: str = ".", pattern: str = "", **kwargs) -> str:
        """
        列出目录内容

        Args:
            path: 目录路径
            pattern: 文件过滤模式
            **kwargs: 额外参数（忽略）

        Returns:
            目录内容列表
        """
        try:
            # 解析为绝对路径
            if not path or path == ".":
                abs_path = self.workdir
            elif not os.path.isabs(path):
                abs_path = os.path.join(self.workdir, path)
            else:
                abs_path = path

            # 安全检查
            abs_path = safe_path(self.workdir, abs_path)

            # 检查目录是否存在
            if not os.path.isdir(abs_path):
                return f"错误: 目录不存在 - '{path}'"

            # 列出目录内容
            entries = []
            for entry in sorted(os.listdir(abs_path)):
                # 应用过滤模式
                if pattern:
                    import fnmatch
                    if not fnmatch.fnmatch(entry, pattern):
                        continue

                full_path = os.path.join(abs_path, entry)

                # 获取文件信息
                if os.path.isdir(full_path):
                    # 统计子目录中的文件数
                    try:
                        item_count = len(os.listdir(full_path))
                        entries.append(f"  📁 {entry}/ ({item_count} 项)")
                    except PermissionError:
                        entries.append(f"  📁 {entry}/ (无权限)")
                elif os.path.isfile(full_path):
                    size = os.path.getsize(full_path)
                    if size < 1024:
                        size_str = f"{size} B"
                    elif size < 1024 * 1024:
                        size_str = f"{size / 1024:.1f} KB"
                    else:
                        size_str = f"{size / 1024 / 1024:.1f} MB"
                    entries.append(f"  📄 {entry} ({size_str})")
                else:
                    entries.append(f"  🔗 {entry}")

            if not entries:
                return f"目录 '{path}' 为空"

            header = f"目录: {path} ({len(entries)} 项)"
            return header + "\n" + "-" * 50 + "\n" + "\n".join(entries)

        except PermissionError:
            return f"错误: 没有权限访问目录 '{path}'"
        except Exception as e:
            return f"错误: 列出目录失败 - {e}"

"""
代码搜索工具

提供文件内容搜索（grep）和文件名匹配（glob）功能。
支持正则表达式和通配符模式。
"""

import fnmatch
import os
import re
from typing import Any, Dict, List

from .base import BaseTool
from ..utils import safe_path, truncate_output


class GrepSearchTool(BaseTool):
    """
    文件内容搜索工具

    使用正则表达式在文件中搜索匹配的内容。
    """

    name = "grep_search"
    description = "在文件中搜索匹配正则表达式的内容。可以指定文件类型过滤和最大结果数。"

    parameters_schema = {
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "要搜索的正则表达式模式"
            },
            "path": {
                "type": "string",
                "description": "搜索的目录或文件路径，默认为当前工作目录"
            },
            "file_pattern": {
                "type": "string",
                "description": "文件名过滤模式（如 *.py），默认搜索所有文件"
            },
            "include_hidden": {
                "type": "boolean",
                "description": "是否包含隐藏文件，默认为false"
            },
            "max_results": {
                "type": "integer",
                "description": "最大匹配结果数，默认为50"
            },
            "context": {
                "type": "integer",
                "description": "显示匹配行前后的上下文行数，默认为0"
            },
        },
        "required": ["pattern"],
    }

    def __init__(self, workdir: str = "."):
        """
        初始化搜索工具

        Args:
            workdir: 工作目录
        """
        super().__init__()
        self.workdir = os.path.abspath(workdir)

    def execute(self, pattern: str, path: str = ".", file_pattern: str = "",
                include_hidden: bool = False, max_results: int = 50,
                context: int = 0, **kwargs) -> str:
        """
        在文件中搜索正则表达式匹配

        Args:
            pattern: 正则表达式模式
            path: 搜索路径
            file_pattern: 文件名过滤模式
            include_hidden: 是否包含隐藏文件
            max_results: 最大结果数
            context: 上下文行数
            **kwargs: 额外参数（忽略）

        Returns:
            搜索结果
        """
        try:
            # 编译正则表达式
            try:
                regex = re.compile(pattern, re.IGNORECASE)
            except re.error as e:
                return f"错误: 无效的正则表达式 - {e}"

            # 确定搜索路径
            if not path or path == ".":
                search_path = self.workdir
            elif not os.path.isabs(path):
                search_path = os.path.join(self.workdir, path)
            else:
                search_path = path

            # 安全检查
            search_path = safe_path(self.workdir, search_path)

            # 收集要搜索的文件
            if os.path.isfile(search_path):
                files = [search_path]
            elif os.path.isdir(search_path):
                files = self._collect_files(
                    search_path, file_pattern, include_hidden
                )
            else:
                return f"错误: 路径不存在 - '{path}'"

            if not files:
                return "未找到匹配的文件"

            # 执行搜索
            results = []
            total_matches = 0

            for file_path in files:
                if total_matches >= max_results:
                    break

                try:
                    with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                        lines = f.readlines()

                    file_matches = []
                    for line_num, line in enumerate(lines, 1):
                        if regex.search(line):
                            file_matches.append((line_num, line.rstrip()))

                    if file_matches:
                        # 显示相对路径
                        rel_path = os.path.relpath(file_path, self.workdir)
                        results.append(f"\n{rel_path}:")

                        for line_num, line_content in file_matches:
                            if total_matches >= max_results:
                                break

                            # 添加上下文行
                            if context > 0:
                                start = max(0, line_num - 1 - context)
                                end = min(len(lines), line_num + context)
                                for ctx_num in range(start, end):
                                    ctx_line = lines[ctx_num].rstrip()
                                    if ctx_num + 1 == line_num:
                                        results.append(
                                            f"  {ctx_num + 1:>5}: >> {ctx_line}"
                                        )
                                    else:
                                        results.append(
                                            f"  {ctx_num + 1:>5}:    {ctx_line}"
                                        )
                            else:
                                # 高亮匹配部分
                                highlighted = regex.sub(
                                    lambda m: f">>> {m.group()} <<<",
                                    line_content
                                )
                                results.append(
                                    f"  {line_num:>5}: {highlighted}"
                                )

                            total_matches += 1

                except (PermissionError, IOError):
                    continue

            if not results:
                return f"未找到匹配 '{pattern}' 的内容"

            header = f"搜索 '{pattern}' - 找到 {total_matches} 个匹配"
            if total_matches >= max_results:
                header += f" (已截断，最多显示 {max_results} 个)"

            return header + "\n" + "-" * 50 + "\n".join(results)

        except Exception as e:
            return f"错误: 搜索失败 - {e}"

    def _collect_files(self, directory: str, file_pattern: str = "",
                       include_hidden: bool = False) -> List[str]:
        """
        递归收集目录中的文件

        Args:
            directory: 目录路径
            file_pattern: 文件名过滤模式
            include_hidden: 是否包含隐藏文件

        Returns:
            文件路径列表
        """
        files = []
        # 忽略的目录
        ignore_dirs = {
            '__pycache__', '.git', '.svn', '.hg', 'node_modules',
            '.tox', '.venv', 'venv', 'env', '.env', 'dist', 'build',
            '.egg-info', '.mypy_cache', '.pytest_cache',
        }

        try:
            for entry in os.listdir(directory):
                # 跳过隐藏文件/目录
                if not include_hidden and entry.startswith('.'):
                    continue

                full_path = os.path.join(directory, entry)

                if os.path.isdir(full_path):
                    # 跳过忽略的目录
                    if entry in ignore_dirs:
                        continue
                    # 递归搜索子目录
                    files.extend(
                        self._collect_files(full_path, file_pattern, include_hidden)
                    )
                elif os.path.isfile(full_path):
                    # 应用文件名过滤
                    if file_pattern:
                        if fnmatch.fnmatch(entry, file_pattern):
                            files.append(full_path)
                    else:
                        # 跳过二进制文件
                        if not self._is_binary(full_path):
                            files.append(full_path)

        except PermissionError:
            pass

        return files

    def _is_binary(self, file_path: str) -> bool:
        """
        检查文件是否为二进制文件

        Args:
            file_path: 文件路径

        Returns:
            是否为二进制文件
        """
        try:
            with open(file_path, 'rb') as f:
                chunk = f.read(8192)
                # 检查是否包含null字节
                return b'\x00' in chunk
        except (IOError, OSError):
            return True


class GlobSearchTool(BaseTool):
    """
    文件名匹配工具

    使用通配符模式匹配文件名。
    """

    name = "glob_search"
    description = "使用通配符模式搜索文件名。例如: *.py, test_*.py, src/**/*.py"

    parameters_schema = {
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "文件名匹配模式（支持 * 和 ** 通配符）"
            },
            "path": {
                "type": "string",
                "description": "搜索的根目录，默认为当前工作目录"
            },
        },
        "required": ["pattern"],
    }

    def __init__(self, workdir: str = "."):
        """
        初始化文件名匹配工具

        Args:
            workdir: 工作目录
        """
        super().__init__()
        self.workdir = os.path.abspath(workdir)

    def execute(self, pattern: str, path: str = ".", **kwargs) -> str:
        """
        使用通配符搜索文件

        Args:
            pattern: 通配符模式
            path: 搜索根目录
            **kwargs: 额外参数（忽略）

        Returns:
            匹配的文件列表
        """
        try:
            # 确定搜索路径
            if not path or path == ".":
                search_path = self.workdir
            elif not os.path.isabs(path):
                search_path = os.path.join(self.workdir, path)
            else:
                search_path = path

            # 安全检查
            search_path = safe_path(self.workdir, search_path)

            # 执行通配符匹配
            matched_files = self._glob_match(search_path, pattern)

            if not matched_files:
                return f"未找到匹配 '{pattern}' 的文件"

            # 格式化结果
            results = []
            for file_path in sorted(matched_files):
                rel_path = os.path.relpath(file_path, self.workdir)

                if os.path.isdir(file_path):
                    results.append(f"  📁 {rel_path}/")
                else:
                    size = os.path.getsize(file_path)
                    if size < 1024:
                        size_str = f"{size} B"
                    elif size < 1024 * 1024:
                        size_str = f"{size / 1024:.1f} KB"
                    else:
                        size_str = f"{size / 1024 / 1024:.1f} MB"
                    results.append(f"  📄 {rel_path} ({size_str})")

            header = f"匹配 '{pattern}' - 找到 {len(matched_files)} 个结果"
            return header + "\n" + "-" * 50 + "\n".join(results)

        except Exception as e:
            return f"错误: 搜索失败 - {e}"

    def _glob_match(self, base_path: str, pattern: str) -> List[str]:
        """
        递归通配符匹配

        支持 * (单级匹配) 和 ** (多级匹配)。

        Args:
            base_path: 基础路径
            pattern: 通配符模式

        Returns:
            匹配的文件路径列表
        """
        # 忽略的目录
        ignore_dirs = {
            '__pycache__', '.git', '.svn', '.hg', 'node_modules',
            '.tox', '.venv', 'venv', 'env', '.env', 'dist', 'build',
        }

        matched = []

        # 将模式分割为部分
        parts = pattern.replace('\\', '/').split('/')

        self._match_recursive(base_path, parts, 0, matched, ignore_dirs)

        return matched

    def _match_recursive(self, current_path: str, pattern_parts: List[str],
                         part_index: int, results: List[str],
                         ignore_dirs: set) -> None:
        """
        递归匹配通配符模式

        Args:
            current_path: 当前路径
            pattern_parts: 模式部分列表
            part_index: 当前匹配的部分索引
            results: 结果收集列表
            ignore_dirs: 忽略的目录集合
        """
        if part_index >= len(pattern_parts):
            # 所有模式部分都已匹配
            if os.path.exists(current_path):
                results.append(current_path)
            return

        current_part = pattern_parts[part_index]

        if current_part == "**":
            # ** 匹配零个或多个目录层级
            # 尝试匹配剩余部分（零层级）
            self._match_recursive(
                current_path, pattern_parts, part_index + 1, results, ignore_dirs
            )

            # 尝试匹配子目录（多层级）
            if os.path.isdir(current_path):
                try:
                    for entry in os.listdir(current_path):
                        if entry in ignore_dirs:
                            continue
                        entry_path = os.path.join(current_path, entry)
                        if os.path.isdir(entry_path):
                            self._match_recursive(
                                entry_path, pattern_parts, part_index,
                                results, ignore_dirs
                            )
                except PermissionError:
                    pass
        else:
            # 普通通配符匹配
            if not os.path.isdir(current_path):
                return

            try:
                for entry in os.listdir(current_path):
                    if fnmatch.fnmatch(entry, current_part):
                        entry_path = os.path.join(current_path, entry)
                        self._match_recursive(
                            entry_path, pattern_parts, part_index + 1,
                            results, ignore_dirs
                        )
            except PermissionError:
                pass

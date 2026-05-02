"""
Shell命令执行工具

提供在终端中执行Shell命令的功能，支持超时控制和输出截断。
"""

import os
import subprocess
import sys
from typing import Any, Dict

from .base import BaseTool
from ..utils import truncate_output


class RunCommandTool(BaseTool):
    """
    Shell命令执行工具

    在工作目录中执行Shell命令，支持超时控制和输出截断。
    """

    name = "run_command"
    description = "在终端中执行Shell命令。支持超时控制，会返回命令的标准输出和标准错误。"

    parameters_schema = {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "要执行的Shell命令"
            },
            "timeout": {
                "type": "integer",
                "description": "命令超时时间（秒），默认为60秒"
            },
            "workdir": {
                "type": "string",
                "description": "命令执行的工作目录，默认为项目工作目录"
            },
        },
        "required": ["command"],
    }

    def __init__(self, workdir: str = "."):
        """
        初始化Shell命令执行工具

        Args:
            workdir: 默认工作目录
        """
        super().__init__()
        self.workdir = os.path.abspath(workdir)

    def execute(self, command: str, timeout: int = 60, workdir: str = "", **kwargs) -> str:
        """
        执行Shell命令

        Args:
            command: Shell命令字符串
            timeout: 超时时间（秒）
            workdir: 工作目录（为空则使用默认）
            **kwargs: 额外参数（忽略）

        Returns:
            命令执行结果（包含退出码、标准输出、标准错误）
        """
        # 危险命令检查
        dangerous_patterns = [
            "rm -rf /", "rm -rf /*", "mkfs", "dd if=", ":(){ :|:& };:",
            "> /dev/sda", "chmod -R 777 /", "shutdown", "reboot", "halt",
            "init 0", "init 6",
        ]
        cmd_lower = command.lower().strip()
        for pattern in dangerous_patterns:
            if pattern in cmd_lower:
                return f"错误: 检测到危险命令 '{pattern}'，已拒绝执行"

        # 确定工作目录
        exec_dir = self.workdir
        if workdir:
            if os.path.isabs(workdir):
                exec_dir = workdir
            else:
                exec_dir = os.path.join(self.workdir, workdir)

        # 检查工作目录是否存在
        if not os.path.isdir(exec_dir):
            return f"错误: 工作目录不存在 - '{exec_dir}'"

        try:
            # 执行命令
            # 使用shell=True以支持管道、重定向等Shell特性
            process = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.PIPE,
                cwd=exec_dir,
                env=self._build_env(),
                text=True,
                encoding='utf-8',
                errors='replace',
            )

            # 等待命令完成（带超时）
            try:
                stdout, stderr = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                # 尝试获取已产生的输出
                stdout, stderr = process.communicate(timeout=5)
                return (
                    f"错误: 命令执行超时 ({timeout}秒)，已终止\n"
                    f"已产生的输出:\n{truncate_output(stdout, 4000)}"
                )

            exit_code = process.returncode

            # 格式化输出
            result_parts = []

            # 退出码
            if exit_code == 0:
                result_parts.append(f"退出码: {exit_code} (成功)")
            else:
                result_parts.append(f"退出码: {exit_code} (失败)")

            # 标准输出
            if stdout.strip():
                result_parts.append(f"\n标准输出:\n{truncate_output(stdout.strip(), 8000)}")

            # 标准错误
            if stderr.strip():
                result_parts.append(f"\n标准错误:\n{truncate_output(stderr.strip(), 4000)}")

            return "\n".join(result_parts) if result_parts else "命令执行完成（无输出）"

        except PermissionError:
            return f"错误: 没有权限执行命令"
        except Exception as e:
            return f"错误: 命令执行失败 - {e}"

    def _build_env(self) -> Dict[str, str]:
        """
        构建命令执行的环境变量

        继承当前进程的环境变量，确保PATH等关键变量可用。

        Returns:
            环境变量字典
        """
        env = os.environ.copy()

        # 确保PATH包含常用路径
        path_dirs = [
            "/usr/local/bin",
            "/usr/bin",
            "/bin",
            "/usr/sbin",
            "/sbin",
            os.path.expanduser("~/.local/bin"),
            os.path.expanduser("~/bin"),
        ]

        current_path = env.get("PATH", "")
        for dir_path in path_dirs:
            if dir_path not in current_path:
                current_path = f"{dir_path}:{current_path}"

        env["PATH"] = current_path

        # 设置Python UTF-8模式
        env["PYTHONIOENCODING"] = "utf-8"

        return env

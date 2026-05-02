"""
终端UI显示模块

提供ANSI彩色输出、Markdown简单渲染、进度指示器等功能。
所有终端显示逻辑集中在此模块，不依赖外部库。
"""

import os
import re
import sys
import time
from typing import Optional


# ANSI颜色代码
class Colors:
    """ANSI终端颜色常量"""
    # 基础颜色
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    # 亮色
    BRIGHT_BLACK = "\033[90m"
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"
    BRIGHT_WHITE = "\033[97m"

    # 样式
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"
    RESET = "\033[0m"

    # 背景
    BG_BLACK = "\033[40m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_MAGENTA = "\033[45m"
    BG_CYAN = "\033[46m"
    BG_WHITE = "\033[47m"


def supports_color() -> bool:
    """
    检测终端是否支持彩色输出

    Returns:
        是否支持ANSI颜色
    """
    # 如果设置了NO_COLOR环境变量，禁用颜色
    if os.environ.get("NO_COLOR"):
        return False

    # Windows需要特殊处理
    if sys.platform == "win32":
        return os.environ.get("ANSICON") is not None or \
               os.environ.get("WT_SESSION") is not None or \
               "256color" in os.environ.get("TERM", "")

    # 检查TERM环境变量
    term = os.environ.get("TERM", "")
    if term in ("dumb", ""):
        return False

    # 检查是否是TTY
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


# 全局颜色开关
_COLOR_ENABLED = supports_color()


def enable_color(enabled: bool = True) -> None:
    """
    启用或禁用彩色输出

    Args:
        enabled: 是否启用颜色
    """
    global _COLOR_ENABLED
    _COLOR_ENABLED = enabled


def colorize(text: str, color: str) -> str:
    """
    为文本添加ANSI颜色

    Args:
        text: 原始文本
        color: ANSI颜色代码

    Returns:
        带颜色代码的文本（如果颜色已禁用则返回原文）
    """
    if not _COLOR_ENABLED:
        return text
    return f"{color}{text}{Colors.RESET}"


def style(text: str, *styles: str) -> str:
    """
    为文本添加多种样式

    Args:
        text: 原始文本
        *styles: ANSI样式代码

    Returns:
        带样式的文本
    """
    if not _COLOR_ENABLED:
        return text
    prefix = "".join(styles)
    return f"{prefix}{text}{Colors.RESET}"


def print_colored(text: str, color: str = "", end: str = "\n") -> None:
    """
    打印彩色文本

    Args:
        text: 要打印的文本
        color: ANSI颜色代码
        end: 行尾字符
    """
    if color:
        print(colorize(text, color), end=end)
    else:
        print(text, end=end)


def render_markdown(text: str) -> str:
    """
    简单的Markdown渲染为终端输出

    支持的Markdown语法:
    - 代码块 (```language ... ```)
    - 行内代码 (`code`)
    - 粗体 (**text**)
    - 斜体 (*text*)
    - 标题 (# ## ###)
    - 列表 (- item, * item, 1. item)
    - 引用 (> text)

    Args:
        text: Markdown格式的文本

    Returns:
        渲染后的终端文本
    """
    if not text:
        return ""

    lines = text.split('\n')
    result = []
    in_code_block = False
    code_lang = ""

    for line in lines:
        # 处理代码块
        if line.strip().startswith('```'):
            if in_code_block:
                # 结束代码块
                in_code_block = False
                result.append(colorize("─" * 40, Colors.DIM))
            else:
                # 开始代码块
                in_code_block = True
                code_lang = line.strip()[3:].strip()
                if code_lang:
                    result.append(colorize(f"  [{code_lang}]", Colors.DIM))
                else:
                    result.append(colorize("─" * 40, Colors.DIM))
            continue

        if in_code_block:
            # 代码块内容 - 使用暗色
            result.append(colorize(f"  {line}", Colors.CYAN))
            continue

        # 处理标题
        if line.startswith('### '):
            result.append(style(f"\n  {line[4:]}", Colors.BOLD, Colors.CYAN))
        elif line.startswith('## '):
            result.append(style(f"\n  {line[3:]}", Colors.BOLD, Colors.BRIGHT_CYAN))
        elif line.startswith('# '):
            result.append(style(f"\n  {line[2:]}", Colors.BOLD, Colors.BRIGHT_WHITE))
        # 处理引用
        elif line.startswith('> '):
            result.append(f"  {colorize('│', Colors.DIM)} {colorize(line[2:], Colors.YELLOW)}")
        # 处理无序列表
        elif re.match(r'^[\-\*]\s+', line):
            result.append(f"  {colorize('•', Colors.GREEN)} {line[2:]}")
        # 处理有序列表
        elif re.match(r'^\d+\.\s+', line):
            result.append(f"  {colorize('▸', Colors.GREEN)} {line}")
        # 处理分隔线
        elif re.match(r'^---+$', line.strip()):
            result.append(colorize("─" * 40, Colors.DIM))
        # 普通文本 - 处理行内格式
        else:
            rendered = _render_inline(line)
            result.append(rendered)

    return '\n'.join(result)


def _render_inline(text: str) -> str:
    """
    渲染行内Markdown格式

    Args:
        text: 包含行内格式的文本

    Returns:
        渲染后的文本
    """
    if not text:
        return ""

    # 行内代码 `code`
    text = re.sub(
        r'`([^`]+)`',
        lambda m: colorize(f" {m.group(1)} ", Colors.BG_BLACK + Colors.BRIGHT_WHITE),
        text
    )

    # 粗体 **text**
    text = re.sub(
        r'\*\*([^*]+)\*\*',
        lambda m: style(m.group(1), Colors.BOLD),
        text
    )

    # 斜体 *text*（避免匹配粗体）
    text = re.sub(
        r'(?<!\*)\*([^*]+)\*(?!\*)',
        lambda m: colorize(m.group(1), Colors.YELLOW),
        text
    )

    return text


class Spinner:
    """
    终端加载动画指示器

    显示旋转的加载动画，用于等待长时间操作时提供视觉反馈。
    """

    def __init__(self, message: str = "处理中"):
        """
        初始化加载动画

        Args:
            message: 显示的提示信息
        """
        self.message = message
        self._frames = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        self._running = False
        self._index = 0

    def __enter__(self):
        """上下文管理器入口 - 启动动画"""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口 - 停止动画"""
        self.stop()
        return False

    def start(self) -> None:
        """启动加载动画"""
        if not _COLOR_ENABLED:
            print(f"{self.message}...", end="", flush=True)
            return

        self._running = True
        self._tick()

    def _tick(self) -> None:
        """动画帧更新"""
        if not self._running:
            return

        frame = self._frames[self._index % len(self._frames)]
        sys.stdout.write(f"\r{colorize(frame, Colors.CYAN)} {self.message}")
        sys.stdout.flush()
        self._index += 1

        # 使用非阻塞方式继续动画
        # 注意：在单线程中，这需要配合主循环使用
        # 这里简化为静态显示
        if self._running:
            time.sleep(0.05)

    def stop(self, final_message: str = "") -> None:
        """
        停止加载动画

        Args:
            final_message: 停止后显示的最终信息
        """
        self._running = False
        # 清除当前行
        sys.stdout.write("\r" + " " * 60 + "\r")
        sys.stdout.flush()

        if final_message:
            print(final_message)


def print_banner() -> None:
    """打印CodePilot启动横幅"""
    banner = r"""
  ╔══════════════════════════════════════════╗
  ║          CodePilot v0.1.0               ║
  ║     轻量级终端AI编程助手                 ║
  ║     零外部依赖 · 多LLM后端               ║
  ╚══════════════════════════════════════════╝
"""
    print(colorize(banner, Colors.BRIGHT_CYAN))


def print_tool_call(tool_name: str, params: dict) -> None:
    """
    格式化显示工具调用信息

    Args:
        tool_name: 工具名称
        params: 工具参数
    """
    icon = colorize("⚙", Colors.YELLOW)
    name = style(tool_name, Colors.BOLD)
    print(f"\n  {icon} 调用工具: {name}")

    for key, value in params.items():
        # 截断过长的参数值
        value_str = str(value)
        if len(value_str) > 100:
            value_str = value_str[:100] + "..."
        print(f"    {colorize(key, Colors.DIM)}: {value_str}")


def print_tool_result(tool_name: str, result: str, success: bool = True) -> None:
    """
    格式化显示工具执行结果

    Args:
        tool_name: 工具名称
        result: 执行结果
        success: 是否执行成功
    """
    if success:
        icon = colorize("✓", Colors.GREEN)
        label = colorize("成功", Colors.GREEN)
    else:
        icon = colorize("✗", Colors.RED)
        label = colorize("失败", Colors.RED)

    print(f"  {icon} {tool_name} {label}")

    # 显示结果（截断过长内容）
    lines = result.split('\n')
    max_lines = 20
    if len(lines) > max_lines:
        result_display = '\n'.join(lines[:max_lines])
        result_display += f"\n    ... [还有 {len(lines) - max_lines} 行]"
    else:
        result_display = result

    for line in result_display.split('\n'):
        print(f"    {colorize(line, Colors.DIM)}")


def print_assistant_message(content: str) -> None:
    """
    格式化显示AI助手的回复消息

    Args:
        content: 回复内容（支持Markdown格式）
    """
    rendered = render_markdown(content)
    print(f"\n{colorize('🤖', Colors.BRIGHT_BLUE)} {style('CodePilot:', Colors.BOLD, Colors.BRIGHT_BLUE)}")
    print(rendered)


def print_user_message(content: str) -> None:
    """
    格式化显示用户消息

    Args:
        content: 用户输入内容
    """
    print(f"\n{colorize('👤', Colors.BRIGHT_GREEN)} {style('你:', Colors.BOLD, Colors.BRIGHT_GREEN)} {content}")


def print_error(message: str) -> None:
    """
    打印错误信息

    Args:
        message: 错误信息
    """
    print(colorize(f"  ✗ 错误: {message}", Colors.RED))


def print_warning(message: str) -> None:
    """
    打印警告信息

    Args:
        message: 警告信息
    """
    print(colorize(f"  ⚠ 警告: {message}", Colors.YELLOW))


def print_info(message: str) -> None:
    """
    打印信息

    Args:
        message: 信息内容
    """
    print(colorize(f"  ℹ {message}", Colors.BRIGHT_BLUE))


def print_success(message: str) -> None:
    """
    打印成功信息

    Args:
        message: 成功信息
    """
    print(colorize(f"  ✓ {message}", Colors.GREEN))


def print_streaming_token(token: str) -> None:
    """
    打印流式输出的token

    Args:
        token: 单个token文本
    """
    sys.stdout.write(token)
    sys.stdout.flush()


def print_newline() -> None:
    """打印换行"""
    print()

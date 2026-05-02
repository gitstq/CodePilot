"""
工具函数模块

提供Token估算、路径安全检查、输出截断、JSON安全解析等通用工具函数。
"""

import json
import os
import re
from typing import Any, Optional


def estimate_tokens(text: str) -> int:
    """
    估算文本的Token数量

    使用简单的启发式规则：英文约4字符/token，中文约1.5字符/token。
    这不是精确计算，但对于上下文窗口管理足够使用。

    Args:
        text: 要估算的文本

    Returns:
        估算的token数量
    """
    if not text:
        return 0

    # 统计中文字符数量
    chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
    # 统计非中文字符数量
    other_chars = len(text) - chinese_chars

    # 中文约1.5字符/token，英文约4字符/token
    chinese_tokens = int(chinese_chars / 1.5)
    other_tokens = int(other_chars / 4)

    return chinese_tokens + other_tokens


def safe_path(base_dir: str, target_path: str) -> str:
    """
    安全路径检查，防止路径遍历攻击

    确保目标路径在基础目录范围内，防止通过 ../ 等方式访问
    基础目录之外的文件。

    Args:
        base_dir: 基础目录（允许访问的根目录）
        target_path: 目标路径（用户请求访问的路径）

    Returns:
        解析后的安全绝对路径

    Raises:
        ValueError: 如果目标路径超出基础目录范围
    """
    # 将两个路径都转换为绝对路径并规范化
    base = os.path.realpath(base_dir)
    target = os.path.realpath(target_path)

    # 检查目标路径是否以基础路径开头
    if not target.startswith(base + os.sep) and target != base:
        raise ValueError(
            f"安全限制: 路径 '{target_path}' 超出允许的工作目录范围 '{base_dir}'"
        )

    return target


def truncate_output(text: str, max_length: int = 8000) -> str:
    """
    截断过长的输出文本

    当工具执行结果过长时，截断到指定长度，并添加提示信息。

    Args:
        text: 原始文本
        max_length: 最大长度限制，默认8000字符

    Returns:
        截断后的文本（如果超长则附加提示）
    """
    if not text or len(text) <= max_length:
        return text

    # 在截断位置附近找到合适的断点（换行符）
    truncated = text[:max_length]
    # 尝试在最后一个换行符处截断
    last_newline = truncated.rfind('\n')
    if last_newline > max_length * 0.7:  # 至少保留70%的内容
        truncated = truncated[:last_newline]

    return truncated + f"\n\n... [输出已截断，原始长度: {len(text)} 字符，显示: {len(truncated)} 字符]"


def safe_json_parse(text: str, default: Optional[Any] = None) -> Any:
    """
    安全地解析JSON字符串

    尝试从文本中提取并解析JSON内容，支持处理各种格式问题。

    Args:
        text: 包含JSON的文本
        default: 解析失败时的默认返回值

    Returns:
        解析后的Python对象，或默认值
    """
    if not text or not text.strip():
        return default

    text = text.strip()

    # 尝试直接解析
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        pass

    # 尝试从文本中提取JSON块（```json ... ``` 或 ``` ... ```）
    json_patterns = [
        r'```json\s*\n?(.*?)\n?\s*```',  # ```json ... ```
        r'```\s*\n?(.*?)\n?\s*```',       # ``` ... ```
        r'\{.*\}',                          # 直接的JSON对象
        r'\[.*\]',                          # 直接的JSON数组
    ]

    for pattern in json_patterns:
        match = re.search(pattern, text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1) if match.lastindex else match.group(0))
            except (json.JSONDecodeError, ValueError):
                continue

    return default


def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小为人类可读格式

    Args:
        size_bytes: 文件大小（字节）

    Returns:
        格式化后的字符串，如 "1.5 KB", "2.3 MB"
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if abs(size_bytes) < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"


def ensure_directory(path: str) -> None:
    """
    确保目录存在，如果不存在则创建

    Args:
        path: 目录路径
    """
    os.makedirs(path, exist_ok=True)


def count_lines(text: str) -> int:
    """
    统计文本行数

    Args:
        text: 文本内容

    Returns:
        行数
    """
    if not text:
        return 0
    return text.count('\n') + (0 if text.endswith('\n') else 1)

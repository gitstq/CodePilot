"""
Tools模块初始化

导出所有工具实现和基类。
"""

from .base import BaseTool, ToolRegistry
from .file_ops import ReadFileTool, WriteFileTool, EditFileTool, ListDirTool
from .shell import RunCommandTool
from .search import GrepSearchTool, GlobSearchTool
from .web import FetchURLTool, WebSearchTool


def get_all_tools() -> list:
    """
    获取所有可用工具的实例列表

    Returns:
        工具实例列表
    """
    return [
        ReadFileTool(),
        WriteFileTool(),
        EditFileTool(),
        ListDirTool(),
        RunCommandTool(),
        GrepSearchTool(),
        GlobSearchTool(),
        FetchURLTool(),
        WebSearchTool(),
    ]


def get_tool_descriptions(tools: list = None) -> str:
    """
    获取所有工具的描述文本（用于系统提示词）

    Args:
        tools: 工具实例列表，默认为所有工具

    Returns:
        工具描述的格式化文本
    """
    if tools is None:
        tools = get_all_tools()

    descriptions = []
    for tool in tools:
        desc = tool.get_description()
        descriptions.append(desc)

    return "\n\n".join(descriptions)


def get_openai_tools_schema(tools: list = None) -> list:
    """
    获取OpenAI函数调用格式的工具schema

    Args:
        tools: 工具实例列表

    Returns:
        OpenAI格式的工具定义列表
    """
    if tools is None:
        tools = get_all_tools()

    schemas = []
    for tool in tools:
        schemas.append(tool.get_openai_schema())

    return schemas


__all__ = [
    "BaseTool",
    "ToolRegistry",
    "ReadFileTool",
    "WriteFileTool",
    "EditFileTool",
    "ListDirTool",
    "RunCommandTool",
    "GrepSearchTool",
    "GlobSearchTool",
    "FetchURLTool",
    "WebSearchTool",
    "get_all_tools",
    "get_tool_descriptions",
    "get_openai_tools_schema",
]

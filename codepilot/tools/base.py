"""
Tool基类与注册机制

定义所有工具的统一接口，提供工具注册和查找功能。
"""

import json
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class BaseTool(ABC):
    """
    工具抽象基类

    所有具体的工具实现都必须继承此类，并实现 execute() 方法。
    每个工具都有名称、描述和参数schema。
    """

    # 工具名称（子类必须设置）
    name: str = ""

    # 工具描述（子类必须设置）
    description: str = ""

    # 参数JSON Schema（子类必须设置）
    parameters_schema: Dict[str, Any] = {}

    def __init__(self):
        """初始化工具"""
        if not self.name:
            raise ValueError(f"{self.__class__.__name__} 必须设置 name 属性")
        if not self.description:
            raise ValueError(f"{self.__class__.__name__} 必须设置 description 属性")

    @abstractmethod
    def execute(self, **kwargs) -> str:
        """
        执行工具操作

        Args:
            **kwargs: 工具参数

        Returns:
            执行结果的文本描述
        """
        raise NotImplementedError

    def get_description(self) -> str:
        """
        获取工具的完整描述（包含参数说明）

        用于生成系统提示词中的工具描述部分。

        Returns:
            格式化的工具描述文本
        """
        desc = f"工具: {self.name}\n{self.description}\n参数:"
        for param_name, param_info in self.parameters_schema.get("properties", {}).items():
            param_type = param_info.get("type", "string")
            param_desc = param_info.get("description", "")
            required = param_name in self.parameters_schema.get("required", [])
            req_str = " (必填)" if required else " (可选)"
            desc += f"\n  - {param_name} ({param_type}){req_str}: {param_desc}"

        return desc

    def get_openai_schema(self) -> Dict[str, Any]:
        """
        获取OpenAI函数调用格式的工具定义

        Returns:
            OpenAI格式的工具schema字典
        """
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters_schema,
            }
        }

    def validate_params(self, params: Dict[str, Any]) -> List[str]:
        """
        验证工具参数是否合法

        Args:
            params: 参数字典

        Returns:
            错误信息列表（空列表表示验证通过）
        """
        errors = []
        required = self.parameters_schema.get("required", [])

        # 检查必填参数
        for param_name in required:
            if param_name not in params or not params[param_name]:
                errors.append(f"缺少必填参数: {param_name}")

        # 检查参数类型
        properties = self.parameters_schema.get("properties", {})
        for param_name, value in params.items():
            if param_name in properties:
                expected_type = properties[param_name].get("type", "string")
                if expected_type == "integer" and not isinstance(value, int):
                    try:
                        int(value)
                    except (ValueError, TypeError):
                        errors.append(f"参数 {param_name} 应为整数类型")

        return errors


class ToolRegistry:
    """
    工具注册表

    管理所有可用工具的注册和查找。
    """

    def __init__(self):
        """初始化工具注册表"""
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """
        注册一个工具

        Args:
            tool: 工具实例

        Raises:
            ValueError: 如果工具名称已存在
        """
        if tool.name in self._tools:
            raise ValueError(f"工具 '{tool.name}' 已注册")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[BaseTool]:
        """
        根据名称获取工具

        Args:
            name: 工具名称

        Returns:
            工具实例，如果不存在则返回None
        """
        return self._tools.get(name)

    def list_tools(self) -> List[str]:
        """
        列出所有已注册的工具名称

        Returns:
            工具名称列表
        """
        return list(self._tools.keys())

    def execute(self, name: str, **kwargs) -> str:
        """
        执行指定工具

        Args:
            name: 工具名称
            **kwargs: 工具参数

        Returns:
            执行结果

        Raises:
            ValueError: 如果工具不存在或参数验证失败
        """
        tool = self.get(name)
        if not tool:
            available = ", ".join(self.list_tools())
            raise ValueError(f"未知工具: '{name}'，可用工具: {available}")

        # 验证参数
        errors = tool.validate_params(kwargs)
        if errors:
            raise ValueError(f"参数错误: {'; '.join(errors)}")

        return tool.execute(**kwargs)

    def get_all_descriptions(self) -> str:
        """
        获取所有工具的描述文本

        Returns:
            格式化的工具描述
        """
        descriptions = []
        for tool in self._tools.values():
            descriptions.append(tool.get_description())

        return "\n\n".join(descriptions)

    def get_all_schemas(self) -> List[Dict[str, Any]]:
        """
        获取所有工具的OpenAI格式schema

        Returns:
            schema列表
        """
        return [tool.get_openai_schema() for tool in self._tools.values()]

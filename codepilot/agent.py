"""
Agent核心模块

实现ReAct（Reasoning + Acting）循环，是CodePilot的核心大脑。
负责维护对话历史、调用工具、管理上下文窗口。
"""

import json
import re
import time
from typing import Any, Dict, Generator, List, Optional, Tuple

from .config import Config
from .display import (
    print_tool_call, print_tool_result, print_assistant_message,
    print_error, print_info, print_streaming_token, print_newline,
    colorize, style, Colors
)
from .providers import BaseProvider, get_provider
from .providers.base import BaseProvider as ProviderBase
from .tools.base import BaseTool, ToolRegistry
from .tools import get_all_tools, get_tool_descriptions, get_openai_tools_schema
from .utils import estimate_tokens, safe_json_parse, truncate_output


# 默认系统提示词
DEFAULT_SYSTEM_PROMPT = """你是CodePilot，一个轻量级终端AI编程助手。你可以帮助用户完成各种编程任务。

## 你的能力
- 读取、写入、编辑文件
- 执行Shell命令
- 搜索文件内容
- 获取网页内容
- 进行Web搜索

## 工作方式
当用户提出需求时，你应该：
1. 分析需求，制定计划
2. 使用可用的工具来完成任务
3. 根据工具返回的结果继续操作
4. 最终给出完整的回答

## 注意事项
- 在执行可能影响系统的操作前，先向用户确认
- 代码要简洁、高效、有良好的注释
- 如果不确定，先搜索或查看相关文件
- 回答要简洁明了，使用中文

## 可用工具
{tool_descriptions}

## 工具调用格式
当你需要使用工具时，请在回复中包含以下格式的工具调用：

[TOOL_CALL]
{{"name": "工具名称", "arguments": {{"参数名": "参数值"}}}}
[/TOOL_CALL]

你可以一次调用多个工具，每个工具调用用上面的格式包裹。"""


class Agent:
    """
    CodePilot Agent核心

    实现ReAct循环：思考(Think) -> 行动(Act) -> 观察(Observe) -> 思考(Think)
    """

    def __init__(self, config: Config, workdir: str = "."):
        """
        初始化Agent

        Args:
            config: 配置管理器实例
            workdir: 工作目录
        """
        self.config = config
        self.workdir = workdir

        # 对话历史
        self.history: List[Dict[str, str]] = []

        # 工具注册表
        self.tool_registry = ToolRegistry()
        self._register_tools()

        # LLM Provider
        self.provider: Optional[BaseProvider] = None
        self._init_provider()

        # Agent状态
        self.max_iterations = 20  # 最大工具调用轮次
        self.total_tokens_used = 0

    def _register_tools(self) -> None:
        """注册所有可用工具"""
        tools = get_all_tools()
        # 更新工具的工作目录
        for tool in tools:
            if hasattr(tool, 'workdir'):
                tool.workdir = self.workdir
            self.tool_registry.register(tool)

    def _init_provider(self) -> None:
        """初始化LLM Provider"""
        provider_name = self.config.get("provider", "openai")
        model = self.config.get("model", "gpt-3.5-turbo")
        api_key = self.config.get_api_key(provider_name)
        base_url = self.config.get_base_url(provider_name)
        max_tokens = self.config.get("max_tokens", 4096)
        temperature = self.config.get("temperature", 0.7)

        try:
            self.provider = get_provider(
                name=provider_name,
                api_key=api_key,
                model=model,
                base_url=base_url,
                max_tokens=max_tokens,
                temperature=temperature,
            )
        except ValueError as e:
            print_error(f"初始化Provider失败: {e}")

    def _build_system_prompt(self) -> str:
        """
        构建系统提示词

        包含可用工具的描述和使用说明。

        Returns:
            完整的系统提示词
        """
        tool_descriptions = self.tool_registry.get_all_descriptions()
        return DEFAULT_SYSTEM_PROMPT.format(tool_descriptions=tool_descriptions)

    def _build_messages(self) -> List[Dict[str, str]]:
        """
        构建发送给LLM的消息列表

        包含系统提示词和对话历史（经过上下文窗口管理）。

        Returns:
            消息列表
        """
        messages = [{"role": "system", "content": self._build_system_prompt()}]

        # 添加对话历史（经过截断管理）
        managed_history = self._manage_context(self.history)
        messages.extend(managed_history)

        return messages

    def _manage_context(self, history: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        管理上下文窗口

        当对话历史过长时，从最早的消息开始删除，保留系统相关的最近消息。
        使用简单的token估算来控制上下文长度。

        Args:
            history: 完整的对话历史

        Returns:
            截断后的对话历史
        """
        max_context_tokens = 120000  # 估算的最大上下文token数
        max_history_items = self.config.get("max_history", 50)

        # 限制历史条目数
        if len(history) > max_history_items:
            history = history[-max_history_items:]

        # 从最新消息开始累加，直到超过限制
        total_tokens = 0
        selected = []

        for msg in reversed(history):
            msg_tokens = estimate_tokens(msg.get("content", ""))
            if total_tokens + msg_tokens > max_context_tokens:
                break
            selected.append(msg)
            total_tokens += msg_tokens

        # 反转回原始顺序
        selected.reverse()

        return selected

    def _parse_tool_calls(self, response: str) -> List[Dict[str, Any]]:
        """
        从LLM响应中解析工具调用

        查找 [TOOL_CALL]...[/TOOL_CALL] 格式的工具调用块。

        Args:
            response: LLM的文本响应

        Returns:
            工具调用列表，每个元素包含 name 和 arguments
        """
        tool_calls = []

        # 匹配 [TOOL_CALL]...[/TOOL_CALL] 格式
        pattern = r'\[TOOL_CALL\]\s*(.*?)\s*\[/TOOL_CALL\]'
        matches = re.findall(pattern, response, re.DOTALL)

        for match in matches:
            # 尝试解析JSON
            data = safe_json_parse(match)
            if data and isinstance(data, dict):
                name = data.get("name", "")
                arguments = data.get("arguments", {})
                if name:
                    tool_calls.append({
                        "name": name,
                        "arguments": arguments if isinstance(arguments, dict) else {},
                    })

        # 如果没找到自定义格式，尝试匹配OpenAI格式的工具调用
        if not tool_calls:
            openai_pattern = r'\[TOOL_CALL\]\s*(\w+)\s*:\s*(.*?)\s*\[/TOOL_CALL\]'
            matches = re.findall(openai_pattern, response, re.DOTALL)
            for name, args_str in matches:
                arguments = safe_json_parse(args_str, default={})
                tool_calls.append({
                    "name": name,
                    "arguments": arguments if isinstance(arguments, dict) else {},
                })

        return tool_calls

    def _execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        执行工具调用

        Args:
            tool_name: 工具名称
            arguments: 工具参数

        Returns:
            工具执行结果
        """
        try:
            result = self.tool_registry.execute(tool_name, **arguments)
            return result
        except ValueError as e:
            return f"工具调用错误: {e}"
        except Exception as e:
            return f"工具执行异常: {e}"

    def _remove_tool_calls_from_response(self, response: str) -> str:
        """
        从响应中移除工具调用标记，保留纯文本部分

        Args:
            response: 原始响应

        Returns:
            清理后的文本
        """
        # 移除 [TOOL_CALL]...[/TOOL_CALL] 块
        cleaned = re.sub(
            r'\[TOOL_CALL\].*?\[/TOOL_CALL\]',
            '', response, flags=re.DOTALL
        )
        # 清理多余空白
        cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
        return cleaned.strip()

    def chat(self, user_message: str, stream: bool = True) -> str:
        """
        处理用户消息（完整的ReAct循环）

        1. 将用户消息添加到历史
        2. 发送给LLM
        3. 解析工具调用
        4. 执行工具并获取结果
        5. 将结果反馈给LLM
        6. 重复直到LLM不再调用工具
        7. 返回最终回复

        Args:
            user_message: 用户输入
            stream: 是否使用流式输出

        Returns:
            Agent的最终回复
        """
        if not self.provider:
            return "错误: LLM Provider未初始化，请检查配置。"

        # 添加用户消息到历史
        self.history.append({"role": "user", "content": user_message})

        iteration = 0
        final_response = ""

        while iteration < self.max_iterations:
            iteration += 1

            # 构建消息
            messages = self._build_messages()

            # 调用LLM
            try:
                if stream:
                    response = self._stream_and_collect(messages)
                else:
                    response = self.provider.send_message(messages)
            except ConnectionError as e:
                error_msg = f"连接LLM失败: {e}"
                print_error(error_msg)
                return error_msg
            except ValueError as e:
                error_msg = f"LLM返回错误: {e}"
                print_error(error_msg)
                return error_msg
            except Exception as e:
                error_msg = f"调用LLM异常: {e}"
                print_error(error_msg)
                return error_msg

            if not response:
                return "错误: LLM返回了空响应。"

            # 估算token使用量
            self.total_tokens_used += estimate_tokens(response)

            # 解析工具调用
            tool_calls = self._parse_tool_calls(response)

            if not tool_calls:
                # 没有工具调用，返回最终回复
                final_response = self._remove_tool_calls_from_response(response)
                self.history.append({"role": "assistant", "content": final_response})
                return final_response

            # 有工具调用，执行工具
            # 先显示LLM的文本部分（如果有）
            text_part = self._remove_tool_calls_from_response(response)
            if text_part:
                print_assistant_message(text_part)

            # 执行所有工具调用
            tool_results = []
            for tc in tool_calls:
                tool_name = tc["name"]
                arguments = tc["arguments"]

                # 显示工具调用信息
                print_tool_call(tool_name, arguments)

                # 执行工具
                result = self._execute_tool(tool_name, arguments)
                success = not result.startswith("错误:")
                print_tool_result(tool_name, result, success)

                tool_results.append({
                    "tool": tool_name,
                    "result": result,
                    "success": success,
                })

            # 将工具结果添加到历史
            results_text = "\n\n".join([
                f"工具 {r['tool']} 执行结果:\n{r['result']}"
                for r in tool_results
            ])
            self.history.append({"role": "assistant", "content": response})
            self.history.append({"role": "user", "content": f"工具执行结果:\n{results_text}\n\n请根据以上工具执行结果继续完成任务。"})

        # 超过最大迭代次数
        final_response = "已达到最大工具调用轮次限制，请简化任务或分步执行。"
        self.history.append({"role": "assistant", "content": final_response})
        return final_response

    def _stream_and_collect(self, messages: List[Dict[str, str]]) -> str:
        """
        流式输出并收集完整响应

        Args:
            messages: 消息列表

        Returns:
            完整的响应文本
        """
        full_response = []

        try:
            for token in self.provider.stream_message(messages):
                full_response.append(token)
                print_streaming_token(token)
        except NotImplementedError:
            # Provider不支持流式输出，回退到普通模式
            return self.provider.send_message(messages)

        print_newline()
        return "".join(full_response)

    def run_single(self, user_message: str) -> str:
        """
        执行单条指令（非交互模式）

        Args:
            user_message: 用户指令

        Returns:
            Agent的回复
        """
        return self.chat(user_message, stream=False)

    def clear_history(self) -> None:
        """清空对话历史"""
        self.history.clear()
        self.total_tokens_used = 0
        print_info("对话历史已清空")

    def get_stats(self) -> Dict[str, Any]:
        """
        获取Agent状态统计

        Returns:
            包含统计信息的字典
        """
        return {
            "history_length": len(self.history),
            "total_tokens_used": self.total_tokens_used,
            "provider": self.provider.get_model_info() if self.provider else None,
            "available_tools": self.tool_registry.list_tools(),
            "workdir": self.workdir,
        }

    def switch_provider(self, provider_name: str, model: str = "") -> bool:
        """
        切换LLM Provider

        Args:
            provider_name: Provider名称
            model: 模型名称（为空则使用配置中的默认值）

        Returns:
            是否切换成功
        """
        if model:
            self.config.set("model", model)

        try:
            self._init_provider()
            print_info(
                f"已切换到 {provider_name} "
                f"(模型: {self.config.get('model')})"
            )
            return True
        except Exception as e:
            print_error(f"切换Provider失败: {e}")
            return False

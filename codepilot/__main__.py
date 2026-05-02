"""
CLI入口模块

CodePilot的命令行入口，处理子命令分发和交互式REPL循环。
"""

import os
import sys
import signal

from . import __version__
from .agent import Agent
from .cli import parse_args
from .config import Config
from .display import (
    print_banner, print_colored, print_error, print_info,
    print_success, print_warning, print_assistant_message,
    print_user_message, print_newline, colorize, style, Colors,
    enable_color, render_markdown
)
from .tools import get_all_tools, get_tool_descriptions


def main(argv: list = None) -> int:
    """
    CodePilot主入口函数

    Args:
        argv: 命令行参数列表

    Returns:
        退出码（0表示成功）
    """
    # 解析命令行参数
    args = parse_args(argv)

    # 处理颜色设置
    if args.no_color:
        enable_color(False)

    # 确定工作目录
    workdir = os.path.abspath(args.workdir)
    if not os.path.isdir(workdir):
        print_error(f"工作目录不存在: {workdir}")
        return 1

    # 加载配置
    config = Config()

    # 应用命令行参数覆盖配置
    if args.provider:
        config.set("provider", args.provider)
    if args.model:
        config.set("model", args.model)

    # 处理子命令
    command = args.command

    if command == "config":
        return handle_config_command(args, config)
    elif command == "tools":
        return handle_tools_command()
    elif command == "run":
        return handle_run_command(args, config, workdir)
    elif command == "chat" or command is None:
        return handle_chat_command(args, config, workdir)
    else:
        print_error(f"未知命令: {command}")
        return 1


def handle_chat_command(args, config: Config, workdir: str) -> int:
    """
    处理chat子命令 - 交互式对话模式

    Args:
        args: 命令行参数
        config: 配置管理器
        workdir: 工作目录

    Returns:
        退出码
    """
    # 显示横幅
    print_banner()

    # 检查配置
    provider = config.get("provider", "openai")
    if not config.is_configured(provider):
        print_warning(f"Provider '{provider}' 尚未配置API密钥")
        print_info("运行 'codepilot config --init' 进行配置")
        print_info("或设置环境变量: OPENAI_API_KEY / ANTHROPIC_API_KEY")
        print()

    # 显示当前配置
    model = config.get("model", "unknown")
    print_info(f"Provider: {provider} | 模型: {model} | 工作目录: {workdir}")
    print_info("输入 'help' 查看帮助，'quit' 退出，'clear' 清空历史")
    print()

    # 初始化Agent
    agent = Agent(config, workdir)

    # 是否启用流式输出
    use_stream = not getattr(args, 'no_stream', False)

    # 设置Ctrl+C处理
    def signal_handler(sig, frame):
        print_newline()
        print_warning("收到中断信号，输入 'quit' 退出")
    signal.signal(signal.SIGINT, signal_handler)

    # REPL循环
    while True:
        try:
            # 读取用户输入
            prompt = colorize(">>> ", Colors.BRIGHT_GREEN)
            user_input = input(prompt).strip()

            if not user_input:
                continue

            # 处理内置命令
            if user_input.lower() in ('quit', 'exit', 'q'):
                print_info("再见！")
                break

            elif user_input.lower() == 'clear':
                agent.clear_history()
                continue

            elif user_input.lower() == 'help':
                print_help()
                continue

            elif user_input.lower() == 'stats':
                stats = agent.get_stats()
                print_info(f"对话轮次: {stats['history_length'] // 2}")
                print_info(f"估算Token使用: {stats['total_tokens_used']}")
                print_info(f"可用工具: {', '.join(stats['available_tools'])}")
                continue

            elif user_input.lower().startswith('switch '):
                parts = user_input.split(maxsplit=2)
                if len(parts) >= 2:
                    new_provider = parts[1]
                    new_model = parts[2] if len(parts) > 2 else ""
                    agent.switch_provider(new_provider, new_model)
                else:
                    print_warning("用法: switch <provider> [model]")
                continue

            elif user_input.lower().startswith('cd '):
                new_dir = user_input[3:].strip()
                if new_dir:
                    abs_dir = os.path.abspath(os.path.join(workdir, new_dir))
                    if os.path.isdir(abs_dir):
                        workdir = abs_dir
                        agent.workdir = workdir
                        # 重新注册工具（更新工作目录）
                        from .tools.base import ToolRegistry
                        agent.tool_registry = ToolRegistry()
                        tools = get_all_tools()
                        for tool in tools:
                            if hasattr(tool, 'workdir'):
                                tool.workdir = workdir
                            agent.tool_registry.register(tool)
                        print_info(f"工作目录已切换到: {workdir}")
                    else:
                        print_error(f"目录不存在: {new_dir}")
                continue

            # 多行输入模式（以 """ 开始和结束）
            if user_input == '"""':
                lines = []
                print_colored("... (多行输入模式，输入 ''' 结束)", Colors.DIM)
                while True:
                    try:
                        line = input("... ").rstrip('\n')
                        if line == "'''":
                            break
                        lines.append(line)
                    except EOFError:
                        break
                user_input = "\n".join(lines)

            # 显示用户消息
            print_user_message(user_input)

            # 调用Agent处理
            response = agent.chat(user_input, stream=use_stream)

            # 如果不是流式输出，显示完整回复
            if not use_stream and response:
                print_assistant_message(response)

            print_newline()

        except EOFError:
            print_newline()
            print_info("再见！")
            break
        except KeyboardInterrupt:
            print_newline()
            continue
        except Exception as e:
            print_error(f"发生异常: {e}")

    return 0


def handle_run_command(args, config: Config, workdir: str) -> int:
    """
    处理run子命令 - 执行单条指令

    Args:
        args: 命令行参数
        config: 配置管理器
        workdir: 工作目录

    Returns:
        退出码
    """
    prompt = args.prompt

    # 初始化Agent
    agent = Agent(config, workdir)

    # 执行指令
    try:
        response = agent.run_single(prompt)

        # 输出结果
        if args.output:
            # 输出到文件
            try:
                with open(args.output, 'w', encoding='utf-8') as f:
                    f.write(response)
                print_success(f"结果已写入: {args.output}")
            except IOError as e:
                print_error(f"写入文件失败: {e}")
                return 1
        else:
            # 输出到终端
            print(response)

        return 0

    except Exception as e:
        print_error(f"执行失败: {e}")
        return 1


def handle_config_command(args, config: Config) -> int:
    """
    处理config子命令 - 配置管理

    Args:
        args: 命令行参数
        config: 配置管理器

    Returns:
        退出码
    """
    if args.reset:
        # 重置配置
        config._data = {}
        config.save()
        print_success("配置已重置为默认值")
        return 0

    if args.init:
        # 运行配置向导
        config.init_wizard()
        return 0

    if args.set:
        # 设置配置项
        for key, value in args.set:
            # 尝试转换数值类型
            if value.lower() in ('true', 'yes'):
                value = True
            elif value.lower() in ('false', 'no'):
                value = False
            else:
                try:
                    value = int(value)
                except ValueError:
                    try:
                        value = float(value)
                    except ValueError:
                        pass

            config.set(key, value)
            print_success(f"已设置 {key} = {value}")

        config.save()
        return 0

    if args.get:
        # 获取配置项
        value = config.get(args.get)
        if value is None:
            print_warning(f"配置项 '{args.get}' 不存在")
        else:
            print(f"{args.get} = {value}")
        return 0

    if args.show:
        # 显示当前配置
        print_config(config)
        return 0

    # 默认行为：显示配置
    print_config(config)
    return 0


def handle_tools_command() -> int:
    """
    处理tools子命令 - 列出可用工具

    Returns:
        退出码
    """
    tools = get_all_tools()
    print(f"\n可用工具 ({len(tools)} 个):\n")
    print("=" * 60)

    for tool in tools:
        desc = tool.get_description()
        print()
        print(desc)

    print()
    print("=" * 60)
    return 0


def print_config(config: Config) -> None:
    """
    打印当前配置

    Args:
        config: 配置管理器
    """
    data = config.to_dict()

    # 隐藏API密钥（只显示前8位）
    sensitive_keys = {'api_key', 'openai_api_key', 'anthropic_api_key'}
    for key in sensitive_keys:
        if key in data and data[key]:
            value = str(data[key])
            if len(value) > 8:
                data[key] = value[:8] + "..." + "*" * 8

    print("\n当前配置:")
    print("=" * 50)
    for key, value in sorted(data.items()):
        print(f"  {key}: {value}")
    print("=" * 50)
    print(f"\n配置文件: {config._config_path}")
    print()


def print_help() -> None:
    """打印交互模式帮助信息"""
    help_text = """
可用命令:
  help              显示此帮助信息
  quit / exit / q   退出程序
  clear             清空对话历史
  stats             显示统计信息
  switch <provider> [model]  切换LLM后端
  cd <directory>    切换工作目录
  """ + '""" ... \'\'\'     多行输入模式'
    print(render_markdown(help_text))

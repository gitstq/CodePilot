"""
命令行参数解析模块

使用argparse解析CodePilot的命令行参数，支持子命令和多种选项。
"""

import argparse
import os
import sys


def build_parser() -> argparse.ArgumentParser:
    """
    构建命令行参数解析器

    Returns:
        配置好的ArgumentParser实例
    """
    parser = argparse.ArgumentParser(
        prog="codepilot",
        description="CodePilot - 轻量级终端AI编程助手 (零外部依赖)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  codepilot chat                    # 启动交互式对话
  codepilot chat -p ollama -m llama3  # 使用Ollama本地模型
  codepilot run "帮我写一个排序函数"  # 执行单条指令
  codepilot config                   # 运行配置向导
  codepilot config --show            # 显示当前配置
  codepilot config --set provider openai --set model gpt-4

支持的Provider:
  openai    - OpenAI API (兼容DeepSeek、通义千问等)
  anthropic - Anthropic Claude API
  ollama    - Ollama本地模型 (无需API密钥)
        """
    )

    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"CodePilot v0.1.0"
    )

    # 全局选项
    parser.add_argument(
        "-p", "--provider",
        type=str,
        default=None,
        choices=["openai", "anthropic", "ollama"],
        help="选择LLM后端 (openai/anthropic/ollama)"
    )
    parser.add_argument(
        "-m", "--model",
        type=str,
        default=None,
        help="模型名称 (如 gpt-3.5-turbo, claude-3-haiku-20240307, llama3)"
    )
    parser.add_argument(
        "-w", "--workdir",
        type=str,
        default=".",
        help="工作目录 (默认为当前目录)"
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="禁用彩色输出"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用调试模式"
    )

    # 子命令
    subparsers = parser.add_subparsers(dest="command", help="可用子命令")

    # chat 子命令 - 交互式对话
    chat_parser = subparsers.add_parser(
        "chat",
        help="启动交互式对话模式",
        description="启动交互式REPL对话模式，支持多行输入。"
    )
    chat_parser.add_argument(
        "-p", "--provider",
        type=str,
        default=None,
        choices=["openai", "anthropic", "ollama"],
        help="选择LLM后端"
    )
    chat_parser.add_argument(
        "-m", "--model",
        type=str,
        default=None,
        help="模型名称"
    )
    chat_parser.add_argument(
        "--no-stream",
        action="store_true",
        help="禁用流式输出"
    )

    # run 子命令 - 执行单条指令
    run_parser = subparsers.add_parser(
        "run",
        help="执行单条指令",
        description="执行单条指令并输出结果，适合脚本调用。"
    )
    run_parser.add_argument(
        "prompt",
        type=str,
        help="要执行的指令"
    )
    run_parser.add_argument(
        "-p", "--provider",
        type=str,
        default=None,
        choices=["openai", "anthropic", "ollama"],
        help="选择LLM后端"
    )
    run_parser.add_argument(
        "-m", "--model",
        type=str,
        default=None,
        help="模型名称"
    )
    run_parser.add_argument(
        "-o", "--output",
        type=str,
        default=None,
        help="将结果输出到文件"
    )

    # config 子命令 - 配置管理
    config_parser = subparsers.add_parser(
        "config",
        help="配置管理",
        description="管理CodePilot的配置，包括API密钥、默认Provider等。"
    )
    config_parser.add_argument(
        "--show",
        action="store_true",
        help="显示当前配置"
    )
    config_parser.add_argument(
        "--init",
        action="store_true",
        help="运行配置初始化向导"
    )
    config_parser.add_argument(
        "--set",
        nargs=2,
        action="append",
        metavar=("KEY", "VALUE"),
        help="设置配置项 (可多次使用)"
    )
    config_parser.add_argument(
        "--get",
        type=str,
        default=None,
        metavar="KEY",
        help="获取指定配置项"
    )
    config_parser.add_argument(
        "--reset",
        action="store_true",
        help="重置配置为默认值"
    )

    # tools 子命令 - 列出可用工具
    tools_parser = subparsers.add_parser(
        "tools",
        help="列出可用工具",
        description="显示所有可用的工具及其描述。"
    )

    return parser


def parse_args(args: list = None) -> argparse.Namespace:
    """
    解析命令行参数

    Args:
        args: 参数列表（默认为sys.argv[1:]）

    Returns:
        解析后的参数命名空间
    """
    parser = build_parser()
    return parser.parse_args(args)

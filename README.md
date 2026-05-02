# CodePilot

轻量级终端AI编程助手 - 零外部依赖

## 特性

- **零外部依赖** - 仅使用Python标准库，无需pip install任何第三方包
- **多LLM后端** - 支持OpenAI、Anthropic、Ollama本地模型
- **编程辅助** - 代码生成、文件操作、Shell命令执行
- **交互式REPL** - 支持多行输入、流式输出
- **安全设计** - 路径安全检查、危险命令拦截

## 安装

```bash
# 开发模式安装
pip install -e .

# 或直接运行
python -m codepilot
```

## 快速开始

```bash
# 启动交互式对话
codepilot chat

# 使用Ollama本地模型
codepilot chat -p ollama -m llama3

# 执行单条指令
codepilot run "帮我写一个Python快速排序"

# 配置管理
codepilot config --init
```

## 配置

支持环境变量:
- `OPENAI_API_KEY` - OpenAI API密钥
- `ANTHROPIC_API_KEY` - Anthropic API密钥
- `CODEPILOT_PROVIDER` - 默认Provider
- `CODEPILOT_MODEL` - 默认模型

## License

MIT

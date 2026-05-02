<p align="center">
  <h1 align="center">🚀 CodePilot</h1>
  <p align="center">
    <strong>轻量级终端 AI 编程助手</strong><br/>
    <em>Zero Dependencies · Multi-LLM Backend · ReAct Agent · Built-in Tools</em>
  </p>
  <p align="center">
    <a href="#简体中文">简体中文</a> ·
    <a href="#繁體中文">繁體中文</a> ·
    <a href="#english">English</a>
  </p>
</p>

---

<a id="简体中文"></a>

## 🎉 项目介绍

**CodePilot** 是一款轻量级的终端 AI 编程助手，专为开发者打造。它采用纯 Python 标准库实现，**零外部依赖**，开箱即用。

### 💡 灵感来源

受 GitHub Trending 热门项目 jcode（Coding Agent Harness）启发，我们注意到现有 AI 编程助手普遍依赖付费订阅或繁重的第三方库。CodePilot 致力于解决这一痛点——让每一位开发者都能以**最低门槛**体验 AI 辅助编程。

### 🔥 自研差异化亮点

- **真正的零依赖**：仅使用 Python 标准库（http.client、urllib、subprocess 等），无需 pip install 任何第三方包
- **多 LLM 后端自由切换**：支持 OpenAI、Anthropic、Ollama 本地模型，一键切换
- **本地模型支持**：通过 Ollama 接入本地大模型，**零成本、零网络延迟**，数据完全本地化
- **ReAct 智能体循环**：思考→行动→观察的推理模式，支持多轮工具调用
- **安全沙箱设计**：路径穿越防护、危险命令拦截、输出安全截断

---

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 📦 **零外部依赖** | 纯 Python 标准库实现，`pip install` 后即可使用，无任何第三方包 |
| 🤖 **多 LLM 后端** | 支持 **OpenAI**（含 DeepSeek、通义千问等兼容接口）、**Anthropic**、**Ollama** 本地模型 |
| 🧠 **ReAct Agent** | 思考→行动→观察的智能推理循环，支持多轮工具调用与上下文管理 |
| 🛠️ **10+ 内置工具** | 文件读写、Shell 执行、代码搜索（Grep/Glob）、Web 获取与搜索 |
| 🎨 **彩色终端 UI** | ANSI 彩色输出、Markdown 渲染、流式实时显示、进度指示器 |
| 🔒 **安全防护** | 路径穿越检测、危险命令黑名单、文件大小限制、输出截断 |
| ⚡ **流式输出** | 所有 LLM 后端均支持 SSE/NDJSON 流式响应，实时显示生成内容 |
| 💾 **配置持久化** | 支持 `~/.codepilot/config.json` 配置文件 + 环境变量双重管理 |
| 🧪 **完整测试** | 76 个单元测试覆盖核心模块，确保代码质量 |

---

## 🚀 快速开始

### 环境要求

- **Python 3.9+**（推荐 3.10+）
- 至少一个 LLM 后端：
  - **OpenAI 兼容 API**：需要 API Key
  - **Anthropic API**：需要 API Key
  - **Ollama 本地模型**：需要安装 [Ollama](https://ollama.ai) 并下载模型

### 安装

```bash
# 方式一：pip 安装（推荐）
pip install git+https://github.com/gitstq/CodePilot.git

# 方式二：克隆后本地安装
git clone https://github.com/gitstq/CodePilot.git
cd CodePilot
pip install -e .

# 方式三：直接运行（无需安装）
git clone https://github.com/gitstq/CodePilot.git
cd CodePilot
python -m codepilot
```

### 首次配置

```bash
# 交互式配置向导
codepilot config --init

# 或通过环境变量配置
export OPENAI_API_KEY="sk-your-key-here"
export ANTHROPIC_API_KEY="sk-ant-your-key-here"
```

### 基本使用

```bash
# 🎯 启动交互式对话（默认 OpenAI）
codepilot chat

# 🦙 使用 Ollama 本地模型（零成本）
codepilot chat -p ollama -m llama3

# 🤖 使用 Anthropic Claude
codepilot chat -p anthropic -m claude-sonnet-4-20250514

# 🏃 执行单条指令
codepilot run "帮我写一个Python快速排序并解释原理"

# 📁 指定工作目录
codepilot chat -w /path/to/your/project

# 📤 将结果输出到文件
codepilot run "分析这个项目的架构" -o analysis.md
```

---

## 📖 详细使用指南

### 交互式 REPL 命令

在交互式对话中，你可以使用以下内置命令：

| 命令 | 说明 |
|------|------|
| `/help` | 显示帮助信息 |
| `/quit` 或 `/exit` | 退出对话 |
| `/clear` | 清空对话历史 |
| `/stats` | 显示当前会话统计 |
| `/switch <provider>` | 切换 LLM 后端 |
| `/cd <path>` | 切换工作目录 |
| `"""` | 多行输入模式（再次输入 `"""` 结束） |

### 内置工具一览

CodePilot 内置了以下工具，AI Agent 可以自动调用：

| 工具 | 功能 | 示例 |
|------|------|------|
| 📄 `read_file` | 读取文件内容（支持行号和范围选择） | 读取 main.py 的第 10-50 行 |
| ✏️ `write_file` | 创建或覆盖写入文件 | 创建新的配置文件 |
| 🔧 `edit_file` | 精确替换文件中的文本片段 | 修改函数签名 |
| 📂 `list_dir` | 列出目录内容（支持模式匹配） | 列出所有 .py 文件 |
| 💻 `run_command` | 执行 Shell 命令（带超时控制） | 运行 pytest 测试 |
| 🔍 `grep_search` | 正则表达式搜索文件内容 | 查找所有 TODO 注释 |
| 📁 `glob_search` | 模式匹配搜索文件名 | 查找所有测试文件 |
| 🌐 `fetch_url` | 获取网页内容 | 读取 API 文档 |
| 🔎 `web_search` | DuckDuckGo 搜索引擎 | 搜索技术方案 |

### 高级配置

```bash
# 查看当前配置
codepilot config --show

# 设置默认 Provider
codepilot config --set provider ollama

# 设置默认模型
codepilot config --set model llama3

# 设置自定义 API 地址（兼容 DeepSeek、通义千问等）
codepilot config --set openai_base_url https://api.deepseek.com/v1

# 重置配置
codepilot config --reset
```

### 环境变量参考

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `OPENAI_API_KEY` | OpenAI API 密钥 | `sk-...` |
| `ANTHROPIC_API_KEY` | Anthropic API 密钥 | `sk-ant-...` |
| `CODEPILOT_API_KEY` | 通用 API 密钥（覆盖以上） | `sk-...` |
| `CODEPILOT_PROVIDER` | 默认 LLM 后端 | `openai`/`anthropic`/`ollama` |
| `CODEPILOT_MODEL` | 默认模型名称 | `gpt-4o`/`llama3` |

---

## 💡 设计思路与迭代规划

### 设计理念

CodePilot 的核心设计哲学是 **"最小依赖，最大能力"**：

1. **零依赖策略**：通过仅使用 Python 标准库，消除了版本冲突、安全漏洞、安装失败等常见问题
2. **Provider 抽象层**：统一的消息格式和流式接口，让切换 LLM 后端如同切换频道
3. **ReAct 推理模式**：让 AI 不只是"说"，而是"想→做→看→再想"，实现真正的编程辅助
4. **安全优先**：每一层操作都有安全检查，防止 AI 执行危险操作

### 技术选型原因

| 选型 | 原因 |
|------|------|
| Python 标准库 | 最大的生态兼容性，零安装成本 |
| http.client | 比 urllib 更底层的 HTTP 控制，支持流式读取 |
| argparse | 标准库 CLI 解析，无额外依赖 |
| ANSI 转义码 | 跨平台彩色终端输出，无需 colorama |
| ReAct 模式 | 业界验证的 Agent 推理范式 |

### 后续迭代计划

- [ ] 🔄 **对话历史持久化**：支持保存和恢复对话会话
- [ ] 📊 **Token 使用统计**：实时显示 Token 消耗和成本估算
- [ ] 🔌 **插件系统**：支持用户自定义工具扩展
- [ ] 🖥️ **TUI 界面**：基于 curses 的全屏终端界面
- [ ] 📝 **代码补全**：集成 LSP 的代码补全功能
- [ ] 🔄 **MCP 协议支持**：兼容 Model Context Protocol
- [ ] 🌍 **更多语言文档**：日语、韩语、西班牙语版本

---

## 📦 打包与部署指南

### 作为 CLI 工具安装

```bash
# 从 PyPI 安装（未来发布后）
pip install codepilot

# 从 GitHub 安装
pip install git+https://github.com/gitstq/CodePilot.git

# 开发模式安装
git clone https://github.com/gitstq/CodePilot.git
cd CodePilot
pip install -e .
```

### 使用 PyInstaller 打包为可执行文件

```bash
# 安装 PyInstaller
pip install pyinstaller

# 打包为单文件可执行程序
pyinstaller --onefile --name codepilot -c "codepilot/__main__.py"

# 生成的可执行文件在 dist/ 目录下
./dist/codepilot chat
```

### Docker 部署

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -e .
ENTRYPOINT ["codepilot"]
CMD ["chat"]
```

### 兼容环境

| 环境 | 支持情况 |
|------|---------|
| Linux (Ubuntu/Debian/CentOS) | ✅ 完全支持 |
| macOS (Intel/Apple Silicon) | ✅ 完全支持 |
| Windows (PowerShell/CMD) | ✅ 完全支持 |
| WSL2 | ✅ 完全支持 |

---

## 🤝 贡献指南

我们欢迎所有形式的贡献！无论是 Bug 报告、功能建议还是代码提交。

### 提交 PR 规范

请遵循 [Angular 提交规范](https://github.com/angular/angular/blob/master/CONTRIBUTING.md#commit)：

```
feat: 新增功能
fix: 修复问题
docs: 文档更新
refactor: 代码重构
test: 测试相关
chore: 构建/工具链更新
```

### Issue 反馈规则

1. 使用清晰的标题描述问题
2. 附上复现步骤和环境信息（Python 版本、操作系统、LLM 后端）
3. 如有错误日志，请完整粘贴

### 开发流程

```bash
# 克隆项目
git clone https://github.com/gitstq/CodePilot.git
cd CodePilot

# 安装开发模式
pip install -e .

# 运行测试
python -m pytest tests/ -v

# 运行代码检查
python -m py_compile codepilot/*.py
```

---

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源，可自由使用、修改和分发。

---

<a id="繁體中文"></a>

## 🎉 專案介紹

**CodePilot** 是一款輕量級的終端 AI 程式設計助手，專為開發者打造。它採用純 Python 標準函式庫實現，**零外部依賴**，開箱即用。

### 💡 靈感來源

受 GitHub Trending 熱門專案 jcode（Coding Agent Harness）啟發，我們注意到現有 AI 程式設計助手普遍依賴付費訂閱或繁重的第三方函式庫。CodePilot 致力於解決這一痛點——讓每一位開發者都能以**最低門檻**體驗 AI 輔助程式設計。

### 🔥 自研差異化亮點

- **真正的零依賴**：僅使用 Python 標準函式庫（http.client、urllib、subprocess 等），無需 pip install 任何第三方套件
- **多 LLM 後端自由切換**：支援 OpenAI、Anthropic、Ollama 本地模型，一鍵切換
- **本地模型支援**：透過 Ollama 接入本地大模型，**零成本、零網路延遲**，資料完全本地化
- **ReAct 智慧體迴圈**：思考→行動→觀察的推理模式，支援多輪工具呼叫
- **安全沙箱設計**：路徑穿越防護、危險命令攔截、輸出安全截斷

---

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 📦 **零外部依賴** | 純 Python 標準函式庫實現，`pip install` 後即可使用，無任何第三方套件 |
| 🤖 **多 LLM 後端** | 支援 **OpenAI**（含 DeepSeek、通義千問等相容介面）、**Anthropic**、**Ollama** 本地模型 |
| 🧠 **ReAct Agent** | 思考→行動→觀察的智慧推理迴圈，支援多輪工具呼叫與上下文管理 |
| 🛠️ **10+ 內建工具** | 檔案讀寫、Shell 執行、程式碼搜尋（Grep/Glob）、Web 獲取與搜尋 |
| 🎨 **彩色終端 UI** | ANSI 彩色輸出、Markdown 渲染、串流即時顯示、進度指示器 |
| 🔒 **安全防護** | 路徑穿越檢測、危險命令黑名單、檔案大小限制、輸出截斷 |
| ⚡ **串流輸出** | 所有 LLM 後端均支援 SSE/NDJSON 串流回應，即時顯示生成內容 |
| 💾 **設定持久化** | 支援 `~/.codepilot/config.json` 設定檔 + 環境變數雙重管理 |
| 🧪 **完整測試** | 76 個單元測試覆蓋核心模組，確保程式碼品質 |

---

## 🚀 快速開始

### 環境要求

- **Python 3.9+**（推薦 3.10+）
- 至少一個 LLM 後端：
  - **OpenAI 相容 API**：需要 API Key
  - **Anthropic API**：需要 API Key
  - **Ollama 本地模型**：需要安裝 [Ollama](https://ollama.ai) 並下載模型

### 安裝

```bash
# 方式一：pip 安裝（推薦）
pip install git+https://github.com/gitstq/CodePilot.git

# 方式二：克隆後本地安裝
git clone https://github.com/gitstq/CodePilot.git
cd CodePilot
pip install -e .

# 方式三：直接執行（無需安裝）
git clone https://github.com/gitstq/CodePilot.git
cd CodePilot
python -m codepilot
```

### 首次設定

```bash
# 互動式設定精靈
codepilot config --init

# 或透過環境變數設定
export OPENAI_API_KEY="sk-your-key-here"
export ANTHROPIC_API_KEY="sk-ant-your-key-here"
```

### 基本使用

```bash
# 🎯 啟動互動式對話（預設 OpenAI）
codepilot chat

# 🦙 使用 Ollama 本地模型（零成本）
codepilot chat -p ollama -m llama3

# 🤖 使用 Anthropic Claude
codepilot chat -p anthropic -m claude-sonnet-4-20250514

# 🏃 執行單條指令
codepilot run "幫我寫一個Python快速排序並解釋原理"

# 📁 指定工作目錄
codepilot chat -w /path/to/your/project

# 📤 將結果輸出到檔案
codepilot run "分析這個專案的架構" -o analysis.md
```

---

## 📖 詳細使用指南

### 互動式 REPL 命令

在互動式對話中，你可以使用以下內建命令：

| 命令 | 說明 |
|------|------|
| `/help` | 顯示幫助資訊 |
| `/quit` 或 `/exit` | 退出對話 |
| `/clear` | 清空對話歷史 |
| `/stats` | 顯示當前會話統計 |
| `/switch <provider>` | 切換 LLM 後端 |
| `/cd <path>` | 切換工作目錄 |
| `"""` | 多行輸入模式（再次輸入 `"""` 結束） |

### 內建工具一覽

| 工具 | 功能 | 範例 |
|------|------|------|
| 📄 `read_file` | 讀取檔案內容（支援行號和範圍選擇） | 讀取 main.py 的第 10-50 行 |
| ✏️ `write_file` | 建立或覆蓋寫入檔案 | 建立新的設定檔 |
| 🔧 `edit_file` | 精確替換檔案中的文字片段 | 修改函式簽名 |
| 📂 `list_dir` | 列出目錄內容（支援模式匹配） | 列出所有 .py 檔案 |
| 💻 `run_command` | 執行 Shell 命令（帶逾時控制） | 執行 pytest 測試 |
| 🔍 `grep_search` | 正規表示式搜尋檔案內容 | 查找所有 TODO 註解 |
| 📁 `glob_search` | 模式匹配搜尋檔案名稱 | 查找所有測試檔案 |
| 🌐 `fetch_url` | 取得網頁內容 | 讀取 API 文件 |
| 🔎 `web_search` | DuckDuckGo 搜尋引擎 | 搜尋技術方案 |

---

## 💡 設計思路與迭代規劃

### 設計理念

CodePilot 的核心設計哲學是 **「最小依賴，最大能力」**：

1. **零依賴策略**：透過僅使用 Python 標準函式庫，消除了版本衝突、安全漏洞、安裝失敗等常見問題
2. **Provider 抽象層**：統一的訊息格式和串流介面，讓切換 LLM 後端如同切換頻道
3. **ReAct 推理模式**：讓 AI 不只是「說」，而是「想→做→看→再想」，實現真正的程式設計輔助
4. **安全優先**：每一層操作都有安全檢查，防止 AI 執行危險操作

### 後續迭代計劃

- [ ] 🔄 **對話歷史持久化**：支援儲存和恢復對話會話
- [ ] 📊 **Token 使用統計**：即時顯示 Token 消耗和成本估算
- [ ] 🔌 **外掛系統**：支援使用者自訂工具擴展
- [ ] 🖥️ **TUI 介面**：基於 curses 的全螢幕終端介面
- [ ] 📝 **程式碼補全**：整合 LSP 的程式碼補全功能
- [ ] 🔄 **MCP 協議支援**：相容 Model Context Protocol

---

## 📦 打包與部署指南

### 作為 CLI 工具安裝

```bash
# 從 GitHub 安裝
pip install git+https://github.com/gitstq/CodePilot.git

# 開發模式安裝
git clone https://github.com/gitstq/CodePilot.git
cd CodePilot
pip install -e .
```

### 使用 PyInstaller 打包為可執行檔

```bash
pip install pyinstaller
pyinstaller --onefile --name codepilot -c "codepilot/__main__.py"
./dist/codepilot chat
```

### 相容環境

| 環境 | 支援情況 |
|------|---------|
| Linux (Ubuntu/Debian/CentOS) | ✅ 完全支援 |
| macOS (Intel/Apple Silicon) | ✅ 完全支援 |
| Windows (PowerShell/CMD) | ✅ 完全支援 |
| WSL2 | ✅ 完全支援 |

---

## 🤝 貢獻指南

我們歡迎所有形式的貢獻！無論是 Bug 回報、功能建議還是程式碼提交。

### 提交 PR 規範

請遵循 [Angular 提交規範](https://github.com/angular/angular/blob/master/CONTRIBUTING.md#commit)：

```
feat: 新增功能
fix: 修復問題
docs: 文件更新
refactor: 程式碼重構
test: 測試相關
chore: 建構/工具鏈更新
```

---

## 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源，可自由使用、修改和分發。

---

<a id="english"></a>

## 🎉 Introduction

**CodePilot** is a lightweight terminal AI coding assistant built exclusively for developers. Implemented entirely with Python's standard library, it boasts **zero external dependencies** and works right out of the box.

### 💡 Inspiration

Inspired by the trending GitHub project jcode (Coding Agent Harness), we noticed that existing AI coding assistants普遍 require paid subscriptions or heavy third-party libraries. CodePilot aims to solve this pain point — enabling every developer to experience AI-assisted coding with the **lowest barrier to entry**.

### 🔥 Differentiated Highlights

- **Truly Zero Dependencies**: Uses only Python standard library (http.client, urllib, subprocess, etc.) — no third-party packages needed
- **Multi-LLM Backend Switching**: Seamlessly switch between OpenAI, Anthropic, and Ollama local models
- **Local Model Support**: Connect to local LLMs via Ollama for **zero cost, zero latency**, with fully local data
- **ReAct Agent Loop**: Think→Act→Observe reasoning pattern with multi-turn tool calling
- **Security Sandbox Design**: Path traversal protection, dangerous command interception, safe output truncation

---

## ✨ Core Features

| Feature | Description |
|---------|-------------|
| 📦 **Zero Dependencies** | Pure Python standard library — install and run, no third-party packages |
| 🤖 **Multi-LLM Backend** | **OpenAI** (compatible with DeepSeek, Qwen, etc.), **Anthropic**, **Ollama** local models |
| 🧠 **ReAct Agent** | Think→Act→Observe intelligent reasoning loop with context management |
| 🛠️ **10+ Built-in Tools** | File I/O, Shell execution, Code search (Grep/Glob), Web fetch & search |
| 🎨 **Colorful Terminal UI** | ANSI color output, Markdown rendering, real-time streaming, progress indicators |
| 🔒 **Security Protection** | Path traversal detection, dangerous command blacklist, file size limits, output truncation |
| ⚡ **Streaming Output** | All LLM backends support SSE/NDJSON streaming for real-time content display |
| 💾 **Persistent Config** | `~/.codepilot/config.json` config file + environment variable management |
| 🧪 **Comprehensive Tests** | 76 unit tests covering core modules for quality assurance |

---

## 🚀 Quick Start

### Requirements

- **Python 3.9+** (3.10+ recommended)
- At least one LLM backend:
  - **OpenAI-compatible API**: Requires API Key
  - **Anthropic API**: Requires API Key
  - **Ollama Local Models**: Requires [Ollama](https://ollama.ai) installed with downloaded models

### Installation

```bash
# Option 1: pip install (recommended)
pip install git+https://github.com/gitstq/CodePilot.git

# Option 2: Clone and install locally
git clone https://github.com/gitstq/CodePilot.git
cd CodePilot
pip install -e .

# Option 3: Run directly (no installation needed)
git clone https://github.com/gitstq/CodePilot.git
cd CodePilot
python -m codepilot
```

### Initial Setup

```bash
# Interactive configuration wizard
codepilot config --init

# Or configure via environment variables
export OPENAI_API_KEY="sk-your-key-here"
export ANTHROPIC_API_KEY="sk-ant-your-key-here"
```

### Basic Usage

```bash
# 🎯 Start interactive chat (default: OpenAI)
codepilot chat

# 🦙 Use Ollama local model (zero cost)
codepilot chat -p ollama -m llama3

# 🤖 Use Anthropic Claude
codepilot chat -p anthropic -m claude-sonnet-4-20250514

# 🏃 Execute a single command
codepilot run "Write a Python quicksort and explain how it works"

# 📁 Specify working directory
codepilot chat -w /path/to/your/project

# 📤 Output results to a file
codepilot run "Analyze the architecture of this project" -o analysis.md
```

---

## 📖 Detailed Usage Guide

### Interactive REPL Commands

| Command | Description |
|---------|-------------|
| `/help` | Show help information |
| `/quit` or `/exit` | Exit the conversation |
| `/clear` | Clear conversation history |
| `/stats` | Show current session statistics |
| `/switch <provider>` | Switch LLM backend |
| `/cd <path>` | Change working directory |
| `"""` | Multi-line input mode (type `"""` again to finish) |

### Built-in Tools

| Tool | Function | Example |
|------|----------|---------|
| 📄 `read_file` | Read file contents (with line numbers and range selection) | Read lines 10-50 of main.py |
| ✏️ `write_file` | Create or overwrite files | Create a new config file |
| 🔧 `edit_file` | Precisely replace text segments in files | Modify a function signature |
| 📂 `list_dir` | List directory contents (with pattern matching) | List all .py files |
| 💻 `run_command` | Execute shell commands (with timeout control) | Run pytest tests |
| 🔍 `grep_search` | Regex search in file contents | Find all TODO comments |
| 📁 `glob_search` | Pattern-match file names | Find all test files |
| 🌐 `fetch_url` | Fetch web page content | Read API documentation |
| 🔎 `web_search` | DuckDuckGo search engine | Search for technical solutions |

### Advanced Configuration

```bash
# View current configuration
codepilot config --show

# Set default provider
codepilot config --set provider ollama

# Set default model
codepilot config --set model llama3

# Set custom API endpoint (compatible with DeepSeek, Qwen, etc.)
codepilot config --set openai_base_url https://api.deepseek.com/v1

# Reset configuration
codepilot config --reset
```

### Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key | `sk-...` |
| `ANTHROPIC_API_KEY` | Anthropic API key | `sk-ant-...` |
| `CODEPILOT_API_KEY` | Universal API key (overrides above) | `sk-...` |
| `CODEPILOT_PROVIDER` | Default LLM backend | `openai`/`anthropic`/`ollama` |
| `CODEPILOT_MODEL` | Default model name | `gpt-4o`/`llama3` |

---

## 💡 Design Philosophy & Roadmap

### Design Principles

CodePilot's core design philosophy is **"Minimum Dependencies, Maximum Capability"**:

1. **Zero Dependency Strategy**: By using only the Python standard library, we eliminate version conflicts, security vulnerabilities, and installation failures
2. **Provider Abstraction Layer**: Unified message format and streaming interface make switching LLM backends as easy as changing channels
3. **ReAct Reasoning Pattern**: Enables AI to not just "talk" but "think→do→observe→think again" for genuine coding assistance
4. **Security First**: Every operation layer has safety checks to prevent AI from executing dangerous operations

### Technology Choices

| Choice | Rationale |
|--------|-----------|
| Python Standard Library | Maximum ecosystem compatibility, zero installation cost |
| http.client | Lower-level HTTP control than urllib, supports streaming reads |
| argparse | Standard library CLI parsing, no extra dependencies |
| ANSI Escape Codes | Cross-platform colored terminal output without colorama |
| ReAct Pattern | Industry-validated agent reasoning paradigm |

### Roadmap

- [ ] 🔄 **Persistent Chat History**: Save and restore conversation sessions
- [ ] 📊 **Token Usage Statistics**: Real-time token consumption and cost estimation
- [ ] 🔌 **Plugin System**: User-defined tool extensions
- [ ] 🖥️ **TUI Interface**: Full-screen terminal UI based on curses
- [ ] 📝 **Code Completion**: LSP-integrated code completion
- [ ] 🔄 **MCP Protocol Support**: Model Context Protocol compatibility

---

## 📦 Packaging & Deployment

### Install as CLI Tool

```bash
# Install from GitHub
pip install git+https://github.com/gitstq/CodePilot.git

# Development mode
git clone https://github.com/gitstq/CodePilot.git
cd CodePilot
pip install -e .
```

### Package as Executable with PyInstaller

```bash
pip install pyinstaller
pyinstaller --onefile --name codepilot -c "codepilot/__main__.py"
./dist/codepilot chat
```

### Docker Deployment

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -e .
ENTRYPOINT ["codepilot"]
CMD ["chat"]
```

### Compatible Environments

| Environment | Support |
|-------------|---------|
| Linux (Ubuntu/Debian/CentOS) | ✅ Fully supported |
| macOS (Intel/Apple Silicon) | ✅ Fully supported |
| Windows (PowerShell/CMD) | ✅ Fully supported |
| WSL2 | ✅ Fully supported |

---

## 🤝 Contributing

We welcome all forms of contribution! Whether it's bug reports, feature suggestions, or code submissions.

### PR Commit Convention

Please follow the [Angular Commit Convention](https://github.com/angular/angular/blob/master/CONTRIBUTING.md#commit):

```
feat: New feature
fix: Bug fix
docs: Documentation update
refactor: Code refactoring
test: Test-related
chore: Build/toolchain update
```

### Development Workflow

```bash
# Clone the project
git clone https://github.com/gitstq/CodePilot.git
cd CodePilot

# Install in development mode
pip install -e .

# Run tests
python -m pytest tests/ -v

# Code check
python -m py_compile codepilot/*.py
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE). Free to use, modify, and distribute.

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

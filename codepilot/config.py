"""
配置管理模块

管理CodePilot的全局配置，包括API密钥、默认Provider/Model等设置。
支持配置文件读写和环境变量覆盖。
"""

import json
import os
from typing import Any, Dict, Optional


# 默认配置
DEFAULT_CONFIG = {
    "provider": "openai",
    "model": "gpt-3.5-turbo",
    "api_key": "",
    "base_url": "",
    "max_tokens": 4096,
    "temperature": 0.7,
    "max_history": 50,
    "workdir": ".",
    "ollama_host": "http://localhost:11434",
    "anthropic_api_key": "",
    "openai_api_key": "",
    "theme": "default",
}

# 配置文件路径
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".codepilot")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")


class Config:
    """
    配置管理器

    负责加载、保存和管理CodePilot的所有配置项。
    配置优先级：环境变量 > 配置文件 > 默认值
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            config_path: 自定义配置文件路径，默认为 ~/.codepilot/config.json
        """
        self._config_path = config_path or CONFIG_FILE
        self._data: Dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        """
        从配置文件加载配置

        如果配置文件不存在，使用默认配置并创建配置文件。
        环境变量会覆盖配置文件中的值。
        """
        # 从默认配置开始
        self._data = DEFAULT_CONFIG.copy()

        # 尝试从配置文件加载
        if os.path.exists(self._config_path):
            try:
                with open(self._config_path, 'r', encoding='utf-8') as f:
                    file_config = json.load(f)
                # 合并配置，文件配置覆盖默认配置
                self._data.update(file_config)
            except (json.JSONDecodeError, IOError) as e:
                print(f"[警告] 配置文件读取失败: {e}，使用默认配置")

        # 环境变量覆盖
        self._apply_env_overrides()

    def save(self) -> None:
        """
        保存当前配置到配置文件

        会自动创建配置目录（如果不存在）。
        """
        # 确保配置目录存在
        os.makedirs(os.path.dirname(self._config_path), exist_ok=True)

        try:
            with open(self._config_path, 'w', encoding='utf-8') as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"[错误] 配置文件保存失败: {e}")

    def _apply_env_overrides(self) -> None:
        """
        应用环境变量覆盖

        支持的环境变量:
        - CODEPILOT_API_KEY: 通用API密钥
        - OPENAI_API_KEY: OpenAI API密钥
        - ANTHROPIC_API_KEY: Anthropic API密钥
        - CODEPILOT_PROVIDER: 默认Provider
        - CODEPILOT_MODEL: 默认模型
        - CODEPILOT_BASE_URL: 自定义API基础URL
        """
        env_mapping = {
            "CODEPILOT_API_KEY": "api_key",
            "OPENAI_API_KEY": "openai_api_key",
            "ANTHROPIC_API_KEY": "anthropic_api_key",
            "CODEPILOT_PROVIDER": "provider",
            "CODEPILOT_MODEL": "model",
            "CODEPILOT_BASE_URL": "base_url",
        }

        for env_var, config_key in env_mapping.items():
            value = os.environ.get(env_var)
            if value:
                self._data[config_key] = value

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键名
            default: 默认值（当键不存在时返回）

        Returns:
            配置值
        """
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """
        设置配置值

        Args:
            key: 配置键名
            value: 配置值
        """
        self._data[key] = value

    def get_api_key(self, provider: Optional[str] = None) -> str:
        """
        获取指定Provider的API密钥

        按优先级查找: provider专属key > 通用api_key > 环境变量

        Args:
            provider: Provider名称（openai/anthropic/ollama）

        Returns:
            API密钥字符串
        """
        provider = provider or self.get("provider", "")

        # Provider专属密钥
        if provider == "openai":
            key = self.get("openai_api_key") or self.get("api_key") or ""
        elif provider == "anthropic":
            key = self.get("anthropic_api_key") or self.get("api_key") or ""
        else:
            key = self.get("api_key") or ""

        return key.strip()

    def get_base_url(self, provider: Optional[str] = None) -> str:
        """
        获取API基础URL

        Args:
            provider: Provider名称

        Returns:
            API基础URL
        """
        provider = provider or self.get("provider", "")

        if provider == "ollama":
            return self.get("ollama_host", "http://localhost:11434")
        elif provider == "anthropic":
            return "https://api.anthropic.com"
        else:
            return self.get("base_url") or "https://api.openai.com"

    def to_dict(self) -> Dict[str, Any]:
        """
        获取所有配置的字典副本

        Returns:
            配置字典
        """
        return self._data.copy()

    def is_configured(self, provider: Optional[str] = None) -> bool:
        """
        检查指定Provider是否已配置

        Args:
            provider: Provider名称

        Returns:
            是否已配置（有API密钥或为本地模型）
        """
        provider = provider or self.get("provider", "")

        # Ollama是本地模型，不需要API密钥
        if provider == "ollama":
            return True

        return bool(self.get_api_key(provider))

    def init_wizard(self) -> None:
        """
        交互式配置初始化向导

        引导用户完成基本配置，包括选择Provider和输入API密钥。
        """
        print("=" * 50)
        print("  CodePilot 配置向导")
        print("=" * 50)
        print()
        print("请选择默认的LLM后端:")
        print("  1. OpenAI (兼容DeepSeek、通义千问等)")
        print("  2. Anthropic (Claude)")
        print("  3. Ollama (本地模型，无需API密钥)")
        print()

        choice = input("请输入选项 [1/2/3]: ").strip()

        if choice == "1":
            self.set("provider", "openai")
            self.set("model", "gpt-3.5-turbo")
            api_key = input("请输入OpenAI API密钥 (可留空，后续通过环境变量设置): ").strip()
            if api_key:
                self.set("openai_api_key", api_key)
            base_url = input("请输入API基础URL (默认为 https://api.openai.com，回车跳过): ").strip()
            if base_url:
                self.set("base_url", base_url)
        elif choice == "2":
            self.set("provider", "anthropic")
            self.set("model", "claude-3-haiku-20240307")
            api_key = input("请输入Anthropic API密钥 (可留空，后续通过环境变量设置): ").strip()
            if api_key:
                self.set("anthropic_api_key", api_key)
        elif choice == "3":
            self.set("provider", "ollama")
            self.set("model", "llama3")
            host = input("请输入Ollama服务地址 (默认为 http://localhost:11434，回车跳过): ").strip()
            if host:
                self.set("ollama_host", host)
        else:
            print("无效选项，使用默认配置 (OpenAI)")
            self.set("provider", "openai")
            self.set("model", "gpt-3.5-turbo")

        self.save()
        print()
        print("配置已保存到:", self._config_path)
        print()

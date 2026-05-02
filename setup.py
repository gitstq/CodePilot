"""
CodePilot 安装配置

使用 setuptools 进行包安装配置。
支持 pip install -e . 进行开发模式安装。
"""

from setuptools import setup, find_packages

# 读取版本信息
about = {}
with open("codepilot/__init__.py", "r", encoding="utf-8") as f:
    exec(f.read(), about)

setup(
    name="codepilot",
    version=about.get("__version__", "0.1.0"),
    description=about.get("__description__", "轻量级终端AI编程助手"),
    long_description=open("README.md", "r", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    author=about.get("__author__", "CodePilot Team"),
    license="MIT",
    python_requires=">=3.9",
    packages=find_packages(),
    install_requires=[],  # 零外部依赖
    extras_require={
        "dev": [
            "pytest>=7.0",
            "pytest-cov>=4.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "codepilot=codepilot.__main__:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Environment :: Console",
        "Operating System :: OS Independent",
    ],
    keywords=["ai", "coding", "assistant", "cli", "llm", "gpt", "claude", "ollama"],
    project_urls={
        "Bug Reports": "https://github.com/codepilot/codepilot/issues",
        "Source": "https://github.com/codepilot/codepilot",
    },
)

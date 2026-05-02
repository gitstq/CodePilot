"""
Web工具

提供URL内容获取和Web搜索功能。
使用Python标准库 urllib 实现HTTP请求。
"""

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict
from html.parser import HTMLParser

from .base import BaseTool
from ..utils import truncate_output


class _HTMLTextExtractor(HTMLParser):
    """
    HTML文本提取器

    从HTML中提取纯文本内容，去除所有标签和脚本。
    """

    def __init__(self):
        """初始化HTML文本提取器"""
        super().__init__()
        self._text_parts = []
        self._skip_tags = {'script', 'style', 'head', 'meta', 'link', 'noscript'}
        self._skip_depth = 0
        self._in_title = False
        self._title = ""

    def handle_starttag(self, tag: str, attrs: list) -> None:
        """处理开始标签"""
        tag_lower = tag.lower()
        if tag_lower in self._skip_tags:
            self._skip_depth += 1
        if tag_lower == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        """处理结束标签"""
        tag_lower = tag.lower()
        if tag_lower in self._skip_tags:
            self._skip_depth = max(0, self._skip_depth - 1)
        if tag_lower == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        """处理文本数据"""
        if self._skip_depth > 0:
            return

        text = data.strip()
        if not text:
            return

        if self._in_title:
            self._title += text
        else:
            self._text_parts.append(text)

    def get_text(self) -> str:
        """
        获取提取的纯文本

        Returns:
            清理后的文本内容
        """
        # 合并文本并规范化空白
        text = " ".join(self._text_parts)
        # 将多个空白字符替换为单个空格
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def get_title(self) -> str:
        """
        获取页面标题

        Returns:
            页面标题
        """
        return self._title.strip()


class FetchURLTool(BaseTool):
    """
    URL内容获取工具

    获取指定URL的网页内容，提取纯文本。
    """

    name = "fetch_url"
    description = "获取指定URL的网页内容，提取纯文本。适用于获取文档、API说明等网页内容。"

    parameters_schema = {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "要获取的URL地址"
            },
            "max_length": {
                "type": "integer",
                "description": "返回内容的最大字符数，默认为8000"
            },
        },
        "required": ["url"],
    }

    def execute(self, url: str, max_length: int = 8000, **kwargs) -> str:
        """
        获取URL内容

        Args:
            url: URL地址
            max_length: 最大返回长度
            **kwargs: 额外参数（忽略）

        Returns:
            网页的纯文本内容
        """
        try:
            # 验证URL格式
            parsed = urllib.parse.urlparse(url)
            if parsed.scheme not in ('http', 'https'):
                return f"错误: 不支持的URL协议 '{parsed.scheme}'，仅支持 http 和 https"

            # 构建请求
            request = urllib.request.Request(
                url,
                headers={
                    'User-Agent': 'CodePilot/0.1.0 (AI Coding Assistant)',
                    'Accept': 'text/html,application/xhtml+xml,text/plain,application/json',
                    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                }
            )

            # 发送请求（30秒超时）
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    content_type = response.headers.get('Content-Type', '')
                    raw_content = response.read()

                    # 尝试检测编码
                    encoding = 'utf-8'
                    if 'charset=' in content_type:
                        charset_match = re.search(r'charset=([\w-]+)', content_type)
                        if charset_match:
                            encoding = charset_match.group(1)

                    # 解码内容
                    try:
                        html_content = raw_content.decode(encoding)
                    except (UnicodeDecodeError, LookupError):
                        html_content = raw_content.decode('utf-8', errors='replace')

            except urllib.error.HTTPError as e:
                return f"错误: HTTP {e.code} - {e.reason}"
            except urllib.error.URLError as e:
                return f"错误: 无法连接到URL - {e.reason}"
            except TimeoutError:
                return "错误: 请求超时（30秒）"

            # 提取纯文本
            extractor = _HTMLTextExtractor()
            try:
                extractor.feed(html_content)
            except Exception:
                # 如果HTML解析失败，直接返回原始内容
                text = html_content
            else:
                text = extractor.get_text()

            if not text:
                return "错误: 无法从页面中提取文本内容"

            # 构建结果
            title = extractor.get_title()
            result_parts = []
            if title:
                result_parts.append(f"标题: {title}")
            result_parts.append(f"URL: {url}")
            result_parts.append(f"内容长度: {len(text)} 字符")
            result_parts.append("-" * 50)
            result_parts.append(truncate_output(text, max_length))

            return "\n".join(result_parts)

        except Exception as e:
            return f"错误: 获取URL内容失败 - {e}"


class WebSearchTool(BaseTool):
    """
    Web搜索工具

    使用DuckDuckGo进行Web搜索（无需API密钥）。
    """

    name = "web_search"
    description = "使用DuckDuckGo搜索引擎搜索信息。返回搜索结果标题、链接和摘要。"

    parameters_schema = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "搜索关键词"
            },
            "max_results": {
                "type": "integer",
                "description": "最大返回结果数，默认为5"
            },
        },
        "required": ["query"],
    }

    def execute(self, query: str, max_results: int = 5, **kwargs) -> str:
        """
        执行Web搜索

        使用DuckDuckGo Lite版本（HTML版）进行搜索，解析搜索结果。

        Args:
            query: 搜索关键词
            max_results: 最大结果数
            **kwargs: 额外参数（忽略）

        Returns:
            搜索结果列表
        """
        try:
            # 构建DuckDuckGo Lite搜索URL
            params = urllib.parse.urlencode({'q': query})
            search_url = f"https://lite.duckduckgo.com/lite/?{params}"

            # 发送搜索请求
            request = urllib.request.Request(
                search_url,
                headers={
                    'User-Agent': 'CodePilot/0.1.0 (AI Coding Assistant)',
                    'Accept': 'text/html,application/xhtml+xml',
                    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                }
            )

            try:
                with urllib.request.urlopen(request, timeout=15) as response:
                    html_content = response.read().decode('utf-8', errors='replace')
            except urllib.error.HTTPError as e:
                return f"错误: 搜索请求失败 (HTTP {e.code})"
            except urllib.error.URLError as e:
                return f"错误: 无法连接到搜索引擎 - {e.reason}"
            except TimeoutError:
                return "错误: 搜索请求超时"

            # 解析搜索结果
            results = self._parse_ddg_results(html_content, max_results)

            if not results:
                return f"未找到 '{query}' 的搜索结果"

            # 格式化结果
            result_parts = [f"搜索 '{query}' - 找到 {len(results)} 个结果"]
            result_parts.append("-" * 50)

            for i, result in enumerate(results, 1):
                result_parts.append(f"\n{i}. {result.get('title', '无标题')}")
                result_parts.append(f"   链接: {result.get('url', '')}")
                snippet = result.get('snippet', '')
                if snippet:
                    result_parts.append(f"   摘要: {snippet}")

            return "\n".join(result_parts)

        except Exception as e:
            return f"错误: 搜索失败 - {e}"

    def _parse_ddg_results(self, html: str, max_results: int) -> list:
        """
        解析DuckDuckGo Lite的搜索结果

        Args:
            html: HTML内容
            max_results: 最大结果数

        Returns:
            搜索结果列表
        """
        results = []

        # DuckDuckGo Lite的HTML结构比较简单
        # 搜索结果在 <a> 标签中，class通常包含 "result-link"
        # 摘要在相邻的 <td> 中

        # 使用正则表达式提取结果（因为HTML结构可能变化）
        # 匹配链接和标题
        link_pattern = re.compile(
            r'<a[^>]+rel="nofollow"[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
            re.DOTALL | re.IGNORECASE
        )

        # 清理HTML标签的函数
        def strip_tags(text: str) -> str:
            return re.sub(r'<[^>]+>', '', text).strip()

        # 查找所有结果链接
        matches = link_pattern.findall(html)

        for url, title_html in matches:
            if len(results) >= max_results:
                break

            # 跳过DuckDuckGo自身的链接
            if 'duckduckgo.com' in url:
                continue

            # 清理URL（DuckDuckGo使用重定向URL）
            if 'uddg=' in url:
                # 从重定向URL中提取实际URL
                parsed = urllib.parse.urlparse(url)
                params = urllib.parse.parse_qs(parsed.query)
                if 'uddg' in params:
                    actual_url = params['uddg'][0]
                    try:
                        actual_url = urllib.parse.unquote(actual_url)
                    except Exception:
                        actual_url = url
                else:
                    actual_url = url
            else:
                actual_url = url

            title = strip_tags(title_html)

            if title and actual_url:
                results.append({
                    'title': title,
                    'url': actual_url,
                    'snippet': '',
                })

        # 尝试提取摘要（在结果链接后面的文本中）
        # DuckDuckGo Lite的摘要在 class="result-snippet" 的元素中
        snippet_pattern = re.compile(
            r'class="result-snippet"[^>]*>(.*?)</td>',
            re.DOTALL | re.IGNORECASE
        )
        snippets = snippet_pattern.findall(html)

        for i, snippet_html in enumerate(snippets):
            if i < len(results):
                results[i]['snippet'] = strip_tags(snippet_html)

        return results

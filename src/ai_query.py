"""
AI 问答集成模块

可选集成 OpenAI / Claude API，基于图谱数据进行代码知识问答。
此模块为可选依赖，需要 requests 库。
"""

import json
import os
from typing import Any, Dict, Optional


def _check_requests() -> bool:
    """检查 requests 库是否可用"""
    try:
        import requests  # noqa: F401
        return True
    except ImportError:
        return False


class AIQueryEngine:
    """
    AI 问答引擎

    支持基于知识图谱数据的智能代码问答。
    集成 OpenAI 和 Claude (Anthropic) API。
    """

    # 支持的 AI 提供商
    PROVIDER_OPENAI = "openai"
    PROVIDER_CLAUDE = "claude"

    def __init__(
        self,
        provider: str = "openai",
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
    ):
        """
        初始化 AI 问答引擎

        Args:
            provider: AI 提供商 ("openai" 或 "claude")
            api_key: API 密钥，也可通过环境变量设置
            model: 模型名称
            base_url: 自定义 API 基础 URL
        """
        if not _check_requests():
            raise ImportError(
                "AI 问答功能需要 requests 库。"
                "请运行: pip install requests"
            )

        import requests  # noqa: F401
        self._requests = requests
        self.provider = provider
        self.model = model
        self.base_url = base_url

        # 设置 API 密钥
        if api_key:
            self.api_key = api_key
        elif provider == self.PROVIDER_OPENAI:
            self.api_key = os.environ.get("OPENAI_API_KEY", "")
        elif provider == self.PROVIDER_CLAUDE:
            self.api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        else:
            self.api_key = ""

        # 设置默认模型
        if not self.model:
            if provider == self.PROVIDER_OPENAI:
                self.model = "gpt-3.5-turbo"
            elif provider == self.PROVIDER_CLAUDE:
                self.model = "claude-3-haiku-20240307"

        # 设置默认 API URL
        if not self.base_url:
            if provider == self.PROVIDER_OPENAI:
                self.base_url = "https://api.openai.com/v1"
            elif provider == self.PROVIDER_CLAUDE:
                self.base_url = "https://api.anthropic.com/v1"

        # 对话历史
        self._conversation_history: list = []

    def _build_system_prompt(self, graph_summary: Dict[str, Any]) -> str:
        """
        构建系统提示词

        Args:
            graph_summary: 图谱统计摘要

        Returns:
            系统提示词字符串
        """
        return (
            "你是一个代码知识图谱分析助手。基于以下代码项目信息回答用户问题。\n\n"
            "## 项目概览\n"
            f"- 节点总数: {graph_summary.get('total_nodes', 0)}\n"
            f"- 关系边总数: {graph_summary.get('total_edges', 0)}\n"
            f"- 文件总数: {graph_summary.get('total_files', 0)}\n"
            f"- 编程语言: {', '.join(graph_summary.get('languages', {}).keys())}\n"
            f"- 节点类型分布: {json.dumps(graph_summary.get('node_types', {}), ensure_ascii=False)}\n"
            f"- 关系类型分布: {json.dumps(graph_summary.get('edge_types', {}), ensure_ascii=False)}\n\n"
            "请根据以上信息回答关于代码结构、依赖关系、架构设计等问题。\n"
            "如果问题涉及具体代码细节，请说明需要查看哪些文件和函数。\n"
            "回答请使用中文。"
        )

    def _build_context(self, graph_data: Dict[str, Any],
                       max_nodes: int = 50) -> str:
        """
        构建图谱上下文信息

        Args:
            graph_data: 完整图谱数据
            max_nodes: 最大包含节点数

        Returns:
            上下文字符串
        """
        nodes = graph_data.get("nodes", [])[:max_nodes]
        edges = graph_data.get("edges", [])

        context_parts = ["## 代码结构详情\n"]

        # 按文件分组节点
        file_groups = {}
        for node in nodes:
            fp = node.get("file_path", "unknown")
            if fp not in file_groups:
                file_groups[fp] = []
            file_groups[fp].append(node)

        for file_path, file_nodes in file_groups.items():
            context_parts.append(f"\n### {file_path}")
            for node in file_nodes:
                ntype = node.get("type", "unknown")
                name = node.get("name", "unknown")
                sig = node.get("signature", "")
                doc = node.get("docstring", "")
                line = node.get("line_start", 0)

                entry = f"- [{ntype}] {name}"
                if sig:
                    entry += f"  `{sig}`"
                if line:
                    entry += f"  (行 {line})"
                if doc:
                    # 截断过长的文档字符串
                    doc_short = doc[:100] + "..." if len(doc) > 100 else doc
                    entry += f"\n  {doc_short}"
                context_parts.append(entry)

        # 关键依赖关系
        context_parts.append("\n### 关键依赖关系")
        shown_edges = 0
        for edge in edges:
            if shown_edges >= 100:
                break
            etype = edge.get("type", "unknown")
            source = edge.get("source", "")
            target = edge.get("target", "")
            context_parts.append(f"- {source} --[{etype}]--> {target}")
            shown_edges += 1

        return "\n".join(context_parts)

    def ask(
        self,
        question: str,
        graph_data: Dict[str, Any],
        include_context: bool = True,
    ) -> str:
        """
        向 AI 提问

        Args:
            question: 用户问题
            graph_data: 图谱数据字典
            include_context: 是否包含图谱上下文

        Returns:
            AI 回答字符串
        """
        graph_summary = graph_data.get("statistics", {})

        # 构建消息
        messages = [
            {"role": "system", "content": self._build_system_prompt(graph_summary)}
        ]

        if include_context:
            context = self._build_context(graph_data)
            messages.append({
                "role": "system",
                "content": f"以下是详细的代码结构信息：\n{context}",
            })

        # 添加对话历史
        messages.extend(self._conversation_history)

        # 添加当前问题
        messages.append({"role": "user", "content": question})

        # 调用 API
        if self.provider == self.PROVIDER_OPENAI:
            response = self._call_openai(messages)
        elif self.provider == self.PROVIDER_CLAUDE:
            response = self._call_claude(messages)
        else:
            response = f"不支持的 AI 提供商: {self.provider}"

        # 更新对话历史
        self._conversation_history.append({"role": "user", "content": question})
        self._conversation_history.append({"role": "assistant", "content": response})

        # 限制历史长度
        if len(self._conversation_history) > 20:
            self._conversation_history = self._conversation_history[-20:]

        return response

    def _call_openai(self, messages: list) -> str:
        """调用 OpenAI API"""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 2000,
        }

        try:
            resp = self._requests.post(
                url, headers=headers, json=payload, timeout=30
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            return f"[OpenAI API 调用失败] {e}"

    def _call_claude(self, messages: list) -> str:
        """调用 Claude (Anthropic) API"""
        url = f"{self.base_url}/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }

        # Claude API 格式：system 单独传递
        system_content = ""
        user_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_content += msg["content"] + "\n\n"
            else:
                user_messages.append(msg)

        payload = {
            "model": self.model,
            "max_tokens": 2000,
            "system": system_content.strip(),
            "messages": user_messages,
        }

        try:
            resp = self._requests.post(
                url, headers=headers, json=payload, timeout=30
            )
            resp.raise_for_status()
            data = resp.json()
            return data["content"][0]["text"]
        except Exception as e:
            return f"[Claude API 调用失败] {e}"

    def clear_history(self):
        """清除对话历史"""
        self._conversation_history = []

    def interactive_mode(self, graph_data: Dict[str, Any]):
        """
        启动交互式问答模式

        Args:
            graph_data: 图谱数据字典
        """
        print("\n  CodeInsight-Graph AI 问答模式")
        print("  输入问题进行提问，输入 'quit' 退出，输入 'clear' 清除历史\n")

        while True:
            try:
                question = input("  你: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n  再见！")
                break

            if not question:
                continue

            if question.lower() in ("quit", "exit", "q"):
                print("  再见！")
                break

            if question.lower() == "clear":
                self.clear_history()
                print("  对话历史已清除\n")
                continue

            answer = self.ask(question, graph_data)
            print(f"\n  AI: {answer}\n")

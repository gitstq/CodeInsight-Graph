"""
内置 Web 服务器模块

使用 Python 标准库 http.server 实现轻量级 Web 服务，
提供交互式知识图谱可视化界面和 REST API。
"""

import json
import os
import sys
import threading
import webbrowser
from http.server import HTTPServer, SimpleHTTPRequestHandler
from typing import Optional
from urllib.parse import parse_qs, urlparse

from .analyzer import CodeAnalyzer
from .graph import KnowledgeGraph


class GraphRequestHandler(SimpleHTTPRequestHandler):
    """
    自定义 HTTP 请求处理器

    提供以下路由:
    - GET /              -> 图谱可视化页面
    - GET /api/graph     -> 图谱 JSON 数据
    - GET /api/stats     -> 图谱统计信息
    - GET /api/search?q= -> 节点搜索
    - GET /api/node/:id  -> 节点详情
    - GET /api/analysis  -> 分析报告
    - 其他静态文件       -> 从 templates 目录提供
    """

    # 类变量，由 serve 函数设置
    graph: KnowledgeGraph = None  # type: ignore
    analysis_report: dict = None  # type: ignore
    templates_dir: str = ""

    def log_message(self, format: str, *args):
        """自定义日志格式"""
        sys.stderr.write(
            f"[CodeInsight] {self.address_string()} - {format % args}\n"
        )

    def _send_json(self, data: dict, status: int = 200):
        """发送 JSON 响应"""
        body = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html_content: str, status: int = 200):
        """发送 HTML 响应"""
        body = html_content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_template(self, filename: str) -> str:
        """读取模板文件"""
        filepath = os.path.join(self.templates_dir, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            return f"<h1>Template not found: {filename}</h1>"

    def do_GET(self):  # noqa: N802
        """处理 GET 请求"""
        parsed = urlparse(self.path)
        path = parsed.path

        # API 路由
        if path == "/api/graph":
            self._handle_api_graph()
        elif path == "/api/stats":
            self._handle_api_stats()
        elif path == "/api/search":
            query = parse_qs(parsed.query).get("q", [""])[0]
            self._handle_api_search(query)
        elif path.startswith("/api/node/"):
            node_id = path[len("/api/node/"):]
            self._handle_api_node(node_id)
        elif path == "/api/analysis":
            self._handle_api_analysis()
        elif path == "/" or path == "/index.html":
            self._handle_index()
        else:
            # 尝试从 templates 目录提供静态文件
            self._handle_static(path)

    def _handle_index(self):
        """处理首页请求"""
        html = self._read_template("graph.html")

        # 注入图谱数据到 HTML
        if self.graph:
            graph_data = self.graph.to_dict()
            # 将图谱数据嵌入到页面的 script 标签中
            data_script = (
                f"<script>\n"
                f"window.GRAPH_DATA = {json.dumps(graph_data, ensure_ascii=False)};\n"
                f"</script>"
            )
            # 在 </head> 前插入数据
            html = html.replace("</head>", f"{data_script}\n</head>")

        self._send_html(html)

    def _handle_api_graph(self):
        """API: 获取完整图谱数据"""
        if not self.graph:
            self._send_json({"error": "图谱未加载"}, 404)
            return
        self._send_json(self.graph.to_dict())

    def _handle_api_stats(self):
        """API: 获取图谱统计信息"""
        if not self.graph:
            self._send_json({"error": "图谱未加载"}, 404)
            return
        self._send_json(self.graph.get_statistics())

    def _handle_api_search(self, query: str):
        """API: 搜索节点"""
        if not self.graph:
            self._send_json({"error": "图谱未加载"}, 404)
            return

        if not query:
            self._send_json({"results": [], "query": ""})
            return

        nodes = self.graph.search_nodes(query)
        results = [node.to_dict() for node in nodes[:50]]
        self._send_json({"results": results, "query": query, "count": len(results)})

    def _handle_api_node(self, node_id: str):
        """API: 获取节点详情"""
        if not self.graph:
            self._send_json({"error": "图谱未加载"}, 404)
            return

        node = self.graph.get_node(node_id)
        if not node:
            self._send_json({"error": f"节点不存在: {node_id}"}, 404)
            return

        # 获取关联信息
        neighbors = self.graph.get_neighbors(node_id)
        predecessors = self.graph.get_predecessors(node_id)
        edges_from = self.graph.get_edges_from(node_id)

        detail = node.to_dict()
        detail["neighbors"] = neighbors
        detail["predecessors"] = predecessors
        detail["edges"] = [e.to_dict() for e in edges_from]

        self._send_json(detail)

    def _handle_api_analysis(self):
        """API: 获取分析报告"""
        if self.analysis_report:
            self._send_json(self.analysis_report)
        else:
            self._send_json({"error": "分析报告未生成"}, 404)

    def _handle_static(self, path: str):
        """处理静态文件请求"""
        # 安全检查：防止路径遍历
        filepath = os.path.normpath(
            os.path.join(self.templates_dir, path.lstrip("/"))
        )
        if not filepath.startswith(os.path.normpath(self.templates_dir)):
            self._send_json({"error": "禁止访问"}, 403)
            return

        if os.path.isfile(filepath):
            self.path = filepath
            super().do_GET()
        else:
            self._send_json({"error": "文件不存在"}, 404)


def serve(
    graph: KnowledgeGraph,
    host: str = "127.0.0.1",
    port: int = 8080,
    open_browser: bool = True,
    analysis_report: Optional[dict] = None,
):
    """
    启动 Web 服务器

    Args:
        graph: 知识图谱实例
        host: 监听地址
        port: 监听端口
        open_browser: 是否自动打开浏览器
        analysis_report: 可选的分析报告数据
    """
    # 确定 templates 目录
    templates_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "templates"
    )
    if not os.path.isdir(templates_dir):
        # 尝试从包内查找
        templates_dir = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "..", "templates"
        )

    # 设置请求处理器的类变量
    GraphRequestHandler.graph = graph
    GraphRequestHandler.templates_dir = templates_dir
    GraphRequestHandler.analysis_report = analysis_report

    server = HTTPServer((host, port), GraphRequestHandler)

    url = f"http://{host}:{port}"
    print(f"\n  CodeInsight-Graph Web 服务器已启动")
    print(f"  地址: {url}")
    print(f"  节点数: {graph.node_count}")
    print(f"  边数: {graph.edge_count}")
    print(f"  按 Ctrl+C 停止服务器\n")

    if open_browser:
        # 延迟打开浏览器，等服务器就绪
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  服务器已停止")
        server.server_close()

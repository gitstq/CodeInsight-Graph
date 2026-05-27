"""
知识图谱构建引擎模块

将代码解析结果构建为节点（函数/类/模块）和边（调用/依赖/继承关系）
的图结构，支持 JSON 序列化和图遍历查询。
"""

import json
from collections import defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple

from .parser import (
    CodeEdge, CodeNode, CodeParser, EdgeType, Language,
    NodeType, ParseResult,
)


class KnowledgeGraph:
    """
    代码知识图谱

    存储代码节点和关系边，提供图遍历、查询和序列化功能。
    """

    def __init__(self):
        """初始化空图谱"""
        self._nodes: Dict[str, CodeNode] = {}
        self._edges: List[CodeEdge] = []
        self._adjacency: Dict[str, List[str]] = defaultdict(list)
        self._reverse_adjacency: Dict[str, List[str]] = defaultdict(list)
        self._edge_map: Dict[str, List[CodeEdge]] = defaultdict(list)
        self._files: Set[str] = set()
        self._languages: Set[str] = set()

    # ------------------------------------------------------------------
    # 图构建
    # ------------------------------------------------------------------

    def add_node(self, node: CodeNode):
        """
        添加节点到图谱

        Args:
            node: 代码节点
        """
        self._nodes[node.node_id] = node
        self._files.add(node.file_path)
        if node.language:
            self._languages.add(node.language.value)

    def add_edge(self, edge: CodeEdge):
        """
        添加边到图谱

        Args:
            edge: 代码关系边
        """
        self._edges.append(edge)
        self._adjacency[edge.source_id].append(edge.target_id)
        self._reverse_adjacency[edge.target_id].append(edge.source_id)
        self._edge_map[edge.source_id].append(edge)

    def merge_parse_result(self, result: ParseResult):
        """
        将解析结果合并到图谱中

        Args:
            result: 单个文件的解析结果
        """
        for node in result.nodes:
            self.add_node(node)
        for edge in result.edges:
            self.add_edge(edge)

    def build_from_parser(self, parser: CodeParser,
                          parse_results: List[ParseResult]):
        """
        从解析器结果批量构建图谱

        Args:
            parser: 代码解析器实例
            parse_results: 解析结果列表
        """
        for result in parse_results:
            self.merge_parse_result(result)

    def build_from_directory(self, directory: str,
                             extensions: Optional[set] = None,
                             max_files: int = 1000):
        """
        从目录直接构建图谱

        Args:
            directory: 代码目录路径
            extensions: 限定文件扩展名
            max_files: 最大解析文件数
        """
        parser = CodeParser()
        results = parser.parse_directory(directory, extensions, max_files)
        self.build_from_parser(parser, results)

    # ------------------------------------------------------------------
    # 图查询
    # ------------------------------------------------------------------

    def get_node(self, node_id: str) -> Optional[CodeNode]:
        """根据 ID 获取节点"""
        return self._nodes.get(node_id)

    def get_all_nodes(self) -> List[CodeNode]:
        """获取所有节点"""
        return list(self._nodes.values())

    def get_all_edges(self) -> List[CodeEdge]:
        """获取所有边"""
        return list(self._edges)

    def get_nodes_by_type(self, node_type: NodeType) -> List[CodeNode]:
        """根据类型获取节点列表"""
        return [
            n for n in self._nodes.values()
            if n.node_type == node_type
        ]

    def get_nodes_by_file(self, file_path: str) -> List[CodeNode]:
        """根据文件路径获取节点列表"""
        return [
            n for n in self._nodes.values()
            if n.file_path == file_path
        ]

    def get_neighbors(self, node_id: str) -> List[str]:
        """获取节点的直接邻居（出边方向）"""
        return self._adjacency.get(node_id, [])

    def get_predecessors(self, node_id: str) -> List[str]:
        """获取指向该节点的所有前驱节点"""
        return self._reverse_adjacency.get(node_id, [])

    def get_edges_from(self, node_id: str) -> List[CodeEdge]:
        """获取从指定节点出发的所有边"""
        return self._edge_map.get(node_id, [])

    def get_edges_by_type(self, edge_type: EdgeType) -> List[CodeEdge]:
        """根据类型获取边列表"""
        return [e for e in self._edges if e.edge_type == edge_type]

    def search_nodes(self, keyword: str) -> List[CodeNode]:
        """
        按关键词搜索节点（匹配名称、签名、文档字符串）

        Args:
            keyword: 搜索关键词（不区分大小写）

        Returns:
            匹配的节点列表
        """
        keyword_lower = keyword.lower()
        results = []
        for node in self._nodes.values():
            if (keyword_lower in node.name.lower()
                    or keyword_lower in node.signature.lower()
                    or keyword_lower in node.docstring.lower()):
                results.append(node)
        return results

    def get_dependency_depth(self, node_id: str,
                             visited: Optional[Set[str]] = None) -> int:
        """
        计算节点的依赖深度（BFS 遍历）

        Args:
            node_id: 起始节点 ID
            visited: 已访问节点集合（递归用）

        Returns:
            最大依赖深度
        """
        if visited is None:
            visited = set()

        if node_id in visited or node_id not in self._nodes:
            return 0

        visited.add(node_id)
        neighbors = self._adjacency.get(node_id, [])

        if not neighbors:
            return 1

        max_depth = 0
        for neighbor in neighbors:
            depth = self.get_dependency_depth(neighbor, visited.copy())
            if depth > max_depth:
                max_depth = depth

        return max_depth + 1

    def get_call_graph(self, node_id: str,
                       visited: Optional[Set[str]] = None) -> Dict:
        """
        获取从指定节点开始的调用图（递归）

        Args:
            node_id: 起始函数节点 ID
            visited: 已访问节点集合

        Returns:
            调用图字典 {node_id: [called_ids]}
        """
        if visited is None:
            visited = set()

        if node_id in visited or node_id not in self._nodes:
            return {}

        visited.add(node_id)
        call_edges = [
            e for e in self._edge_map.get(node_id, [])
            if e.edge_type == EdgeType.CALLS
        ]

        graph = {node_id: [e.target_id for e in call_edges]}
        for edge in call_edges:
            sub_graph = self.get_call_graph(edge.target_id, visited)
            graph.update(sub_graph)

        return graph

    def find_shortest_path(self, source_id: str,
                           target_id: str) -> Optional[List[str]]:
        """
        使用 BFS 查找两个节点之间的最短路径

        Args:
            source_id: 起始节点 ID
            target_id: 目标节点 ID

        Returns:
            路径节点 ID 列表，如果不存在路径则返回 None
        """
        if source_id not in self._nodes or target_id not in self._nodes:
            return None

        if source_id == target_id:
            return [source_id]

        queue = [[source_id]]
        visited = {source_id}

        while queue:
            path = queue.pop(0)
            current = path[-1]

            for neighbor in self._adjacency.get(current, []):
                if neighbor == target_id:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(path + [neighbor])

            # 也检查反向邻接
            for neighbor in self._reverse_adjacency.get(current, []):
                if neighbor == target_id:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(path + [neighbor])

        return None

    # ------------------------------------------------------------------
    # 图统计
    # ------------------------------------------------------------------

    @property
    def node_count(self) -> int:
        """节点总数"""
        return len(self._nodes)

    @property
    def edge_count(self) -> int:
        """边总数"""
        return len(self._edges)

    @property
    def file_count(self) -> int:
        """文件总数"""
        return len(self._files)

    @property
    def language_set(self) -> Set[str]:
        """使用的编程语言集合"""
        return set(self._languages)

    def get_statistics(self) -> Dict[str, Any]:
        """
        获取图谱统计信息

        Returns:
            统计信息字典
        """
        type_counts = defaultdict(int)
        edge_type_counts = defaultdict(int)
        lang_counts = defaultdict(int)

        for node in self._nodes.values():
            type_counts[node.node_type.value] += 1
            if node.language:
                lang_counts[node.language.value] += 1

        for edge in self._edges:
            edge_type_counts[edge.edge_type.value] += 1

        return {
            "total_nodes": self.node_count,
            "total_edges": self.edge_count,
            "total_files": self.file_count,
            "languages": dict(lang_counts),
            "node_types": dict(type_counts),
            "edge_types": dict(edge_type_counts),
        }

    # ------------------------------------------------------------------
    # 序列化
    # ------------------------------------------------------------------

    def to_dict(self) -> Dict[str, Any]:
        """
        序列化为字典格式（用于 JSON 导出和 Web 可视化）

        Returns:
            包含 nodes 和 edges 的字典
        """
        return {
            "nodes": [node.to_dict() for node in self._nodes.values()],
            "edges": [edge.to_dict() for edge in self._edges],
            "statistics": self.get_statistics(),
        }

    def to_json(self, indent: int = 2) -> str:
        """
        序列化为 JSON 字符串

        Args:
            indent: JSON 缩进空格数

        Returns:
            JSON 格式字符串
        """
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    def to_json_file(self, file_path: str, indent: int = 2):
        """
        导出为 JSON 文件

        Args:
            file_path: 输出文件路径
            indent: JSON 缩进空格数
        """
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(self.to_json(indent))

    @classmethod
    def from_json(cls, json_str: str) -> "KnowledgeGraph":
        """
        从 JSON 字符串反序列化

        Args:
            json_str: JSON 格式字符串

        Returns:
            KnowledgeGraph 实例
        """
        data = json.loads(json_str)
        graph = cls()

        for node_data in data.get("nodes", []):
            node = CodeNode(
                node_id=node_data["id"],
                name=node_data["name"],
                node_type=NodeType(node_data["type"]),
                file_path=node_data["file_path"],
                line_start=node_data.get("line_start", 0),
                line_end=node_data.get("line_end", 0),
                language=Language(node_data.get("language", "unknown")),
                docstring=node_data.get("docstring", ""),
                signature=node_data.get("signature", ""),
                parent_id=node_data.get("parent_id"),
                metadata=node_data.get("metadata", {}),
            )
            graph.add_node(node)

        for edge_data in data.get("edges", []):
            edge = CodeEdge(
                source_id=edge_data["source"],
                target_id=edge_data["target"],
                edge_type=EdgeType(edge_data["type"]),
                file_path=edge_data.get("file_path", ""),
                line_number=edge_data.get("line_number", 0),
                metadata=edge_data.get("metadata", {}),
            )
            graph.add_edge(edge)

        return graph

    @classmethod
    def from_json_file(cls, file_path: str) -> "KnowledgeGraph":
        """
        从 JSON 文件加载图谱

        Args:
            file_path: JSON 文件路径

        Returns:
            KnowledgeGraph 实例
        """
        with open(file_path, "r", encoding="utf-8") as f:
            return cls.from_json(f.read())

    def __repr__(self) -> str:
        return (f"KnowledgeGraph(nodes={self.node_count}, "
                f"edges={self.edge_count}, "
                f"files={self.file_count})")

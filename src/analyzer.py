"""
代码分析引擎模块

提供代码复杂度分析（圈复杂度）、代码行数统计、
依赖深度分析、热点函数识别等功能。
"""

import ast
import os
import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .graph import KnowledgeGraph
from .parser import (
    CodeEdge, CodeNode, EdgeType, Language, NodeType,
)


@dataclass
class FileMetrics:
    """单个文件的分析指标"""
    file_path: str
    language: str = ""
    total_lines: int = 0
    code_lines: int = 0
    comment_lines: int = 0
    blank_lines: int = 0
    function_count: int = 0
    class_count: int = 0
    avg_complexity: float = 0.0
    max_complexity: int = 0

    def to_dict(self) -> Dict:
        """序列化为字典"""
        return {
            "file_path": self.file_path,
            "language": self.language,
            "total_lines": self.total_lines,
            "code_lines": self.code_lines,
            "comment_lines": self.comment_lines,
            "blank_lines": self.blank_lines,
            "function_count": self.function_count,
            "class_count": self.class_count,
            "avg_complexity": round(self.avg_complexity, 2),
            "max_complexity": self.max_complexity,
        }


@dataclass
class FunctionMetrics:
    """单个函数的分析指标"""
    function_id: str
    function_name: str
    file_path: str
    line_start: int = 0
    line_end: int = 0
    cyclomatic_complexity: int = 1
    line_count: int = 0
    parameter_count: int = 0
    call_count: int = 0  # 被其他函数调用的次数
    calls_out: int = 0   # 调用其他函数的次数

    def to_dict(self) -> Dict:
        """序列化为字典"""
        return {
            "function_id": self.function_id,
            "function_name": self.function_name,
            "file_path": self.file_path,
            "line_start": self.line_start,
            "line_end": self.line_end,
            "cyclomatic_complexity": self.cyclomatic_complexity,
            "line_count": self.line_count,
            "parameter_count": self.parameter_count,
            "call_count": self.call_count,
            "calls_out": self.calls_out,
        }


@dataclass
class AnalysisReport:
    """完整的分析报告"""
    project_path: str = ""
    total_files: int = 0
    total_lines: int = 0
    total_code_lines: int = 0
    total_functions: int = 0
    total_classes: int = 0
    file_metrics: List[FileMetrics] = field(default_factory=list)
    function_metrics: List[FunctionMetrics] = field(default_factory=list)
    hot_functions: List[FunctionMetrics] = field(default_factory=list)
    complex_functions: List[FunctionMetrics] = field(default_factory=list)
    dependency_depths: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """序列化为字典"""
        return {
            "project_path": self.project_path,
            "total_files": self.total_files,
            "total_lines": self.total_lines,
            "total_code_lines": self.total_code_lines,
            "total_functions": self.total_functions,
            "total_classes": self.total_classes,
            "file_metrics": [fm.to_dict() for fm in self.file_metrics],
            "function_metrics": [fm.to_dict() for fm in self.function_metrics],
            "hot_functions": [hf.to_dict() for hf in self.hot_functions],
            "complex_functions": [cf.to_dict() for cf in self.complex_functions],
            "dependency_depths": self.dependency_depths,
        }

    def summary(self) -> str:
        """生成文本摘要"""
        lines = [
            "=" * 60,
            "  CodeInsight-Graph 代码分析报告",
            "=" * 60,
            f"  项目路径: {self.project_path}",
            f"  文件数量: {self.total_files}",
            f"  代码总行数: {self.total_code_lines}",
            f"  函数数量: {self.total_functions}",
            f"  类数量: {self.total_classes}",
            "-" * 60,
        ]

        if self.hot_functions:
            lines.append("  热点函数 (被调用最多):")
            for i, fn in enumerate(self.hot_functions[:5], 1):
                lines.append(
                    f"    {i}. {fn.function_name} "
                    f"(被调用 {fn.call_count} 次, "
                    f"复杂度 {fn.cyclomatic_complexity})"
                )

        if self.complex_functions:
            lines.append("")
            lines.append("  高复杂度函数:")
            for i, fn in enumerate(self.complex_functions[:5], 1):
                lines.append(
                    f"    {i}. {fn.function_name} "
                    f"(复杂度 {fn.cyclomatic_complexity}, "
                    f"{fn.line_count} 行)"
                )

        lines.append("=" * 60)
        return "\n".join(lines)


class CodeAnalyzer:
    """
    代码分析引擎

    基于知识图谱和源代码进行多维度的代码质量分析。
    """

    # 复杂度阈值
    COMPLEXITY_THRESHOLD = 10
    HOT_FUNCTION_THRESHOLD = 3

    def __init__(self, graph: KnowledgeGraph):
        """
        初始化分析引擎

        Args:
            graph: 已构建的知识图谱
        """
        self.graph = graph
        self._call_count_map: Dict[str, int] = defaultdict(int)
        self._calls_out_map: Dict[str, int] = defaultdict(int)

    def analyze(self, project_path: str = "") -> AnalysisReport:
        """
        执行完整的代码分析

        Args:
            project_path: 项目根目录路径

        Returns:
            AnalysisReport 完整分析报告
        """
        report = AnalysisReport(project_path=project_path or "unknown")

        # 统计调用关系
        self._count_calls()

        # 分析每个文件
        analyzed_files = set()
        for node in self.graph.get_all_nodes():
            if node.file_path not in analyzed_files:
                file_metric = self._analyze_file(node.file_path)
                report.file_metrics.append(file_metric)
                analyzed_files.add(node.file_path)

        # 汇总文件指标
        report.total_files = len(report.file_metrics)
        report.total_lines = sum(fm.total_lines for fm in report.file_metrics)
        report.total_code_lines = sum(
            fm.code_lines for fm in report.file_metrics
        )
        report.total_functions = sum(
            fm.function_count for fm in report.file_metrics
        )
        report.total_classes = sum(
            fm.class_count for fm in report.file_metrics
        )

        # 分析函数指标
        self._analyze_functions(report)

        # 识别热点函数
        report.hot_functions = self._find_hot_functions(
            report.function_metrics
        )

        # 识别高复杂度函数
        report.complex_functions = self._find_complex_functions(
            report.function_metrics
        )

        # 计算依赖深度
        self._compute_dependency_depths(report)

        return report

    def _count_calls(self):
        """统计函数调用关系"""
        for edge in self.graph.get_all_edges():
            if edge.edge_type == EdgeType.CALLS:
                self._call_count_map[edge.target_id] += 1
                self._calls_out_map[edge.source_id] += 1

    def _analyze_file(self, file_path: str) -> FileMetrics:
        """
        分析单个文件的指标

        Args:
            file_path: 文件路径

        Returns:
            FileMetrics 文件指标
        """
        metrics = FileMetrics(file_path=file_path)

        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
        except (IOError, OSError):
            return metrics

        metrics.total_lines = len(lines)

        # 获取文件中的节点
        file_nodes = self.graph.get_nodes_by_file(file_path)
        if file_nodes:
            metrics.language = file_nodes[0].language.value

        # 统计代码行、注释行、空行
        in_block_comment = False
        for line in lines:
            stripped = line.strip()

            if not stripped:
                metrics.blank_lines += 1
                continue

            if in_block_comment:
                metrics.comment_lines += 1
                if "*/" in stripped:
                    in_block_comment = False
                continue

            if stripped.startswith("/*"):
                metrics.comment_lines += 1
                if "*/" not in stripped[2:]:
                    in_block_comment = True
                continue

            if stripped.startswith(("//", "#")):
                metrics.comment_lines += 1
                continue

            # 行内注释
            code_part = stripped
            for marker in ["//", "#"]:
                idx = code_part.find(marker)
                if idx > 0:
                    # 确保不在字符串内（简单判断）
                    before = code_part[:idx]
                    if before.count('"') % 2 == 0 and \
                       before.count("'") % 2 == 0:
                        code_part = before
                        break

            if code_part.strip():
                metrics.code_lines += 1

        # 统计函数和类数量
        for node in file_nodes:
            if node.node_type in (NodeType.FUNCTION, NodeType.METHOD):
                metrics.function_count += 1
            elif node.node_type in (NodeType.CLASS, NodeType.STRUCT):
                metrics.class_count += 1

        # 计算复杂度（仅 Python 文件使用 AST）
        if file_path.endswith(".py"):
            complexities = self._compute_python_complexities(
                "".join(lines), file_path
            )
            if complexities:
                metrics.avg_complexity = sum(complexities) / len(complexities)
                metrics.max_complexity = max(complexities)

        return metrics

    def _compute_python_complexities(
        self, source: str, file_path: str
    ) -> List[int]:
        """
        计算 Python 文件中所有函数的圈复杂度

        Args:
            source: 源代码字符串
            file_path: 文件路径

        Returns:
            各函数的圈复杂度列表
        """
        complexities = []
        try:
            tree = ast.parse(source, filename=file_path)
        except SyntaxError:
            return complexities

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                cc = self._cyclomatic_complexity(node)
                complexities.append(cc)

        return complexities

    def _cyclomatic_complexity(self, func_node: ast.AST) -> int:
        """
        计算单个 Python 函数的圈复杂度

        圈复杂度 = 1 + 分支判断数量
        分支判断包括: if, elif, for, while, except, and, or, with,
                     assert, 列表推导中的 if

        Args:
            func_node: 函数 AST 节点

        Returns:
            圈复杂度值
        """
        complexity = 1

        for child in ast.walk(func_node):
            # 跳过嵌套函数定义（它们会被独立计算）
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if child is not func_node:
                    continue

            if isinstance(child, (ast.If, ast.IfExp)):
                complexity += 1
            elif isinstance(child, ast.For):
                complexity += 1
            elif isinstance(child, ast.While):
                complexity += 1
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1
            elif isinstance(child, ast.With):
                complexity += 1
            elif isinstance(child, ast.Assert):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                # and/or 每个操作数增加 1
                complexity += len(child.values) - 1

        return complexity

    def _analyze_functions(self, report: AnalysisReport):
        """分析所有函数的指标"""
        for node in self.graph.get_all_nodes():
            if node.node_type not in (NodeType.FUNCTION, NodeType.METHOD):
                continue

            func_id = node.node_id
            line_count = 0
            if node.line_end > 0 and node.line_start > 0:
                line_count = node.line_end - node.line_start + 1

            param_count = 0
            if "args" in node.metadata:
                param_count = len(node.metadata["args"])

            metrics = FunctionMetrics(
                function_id=func_id,
                function_name=node.name,
                file_path=node.file_path,
                line_start=node.line_start,
                line_end=node.line_end,
                line_count=line_count,
                parameter_count=param_count,
                call_count=self._call_count_map.get(func_id, 0),
                calls_out=self._calls_out_map.get(func_id, 0),
            )

            # 计算复杂度（Python 文件）
            if node.file_path.endswith(".py") and line_count > 0:
                try:
                    with open(node.file_path, "r",
                              encoding="utf-8", errors="replace") as f:
                        source = f.read()
                    tree = ast.parse(source)
                    for fn in ast.walk(tree):
                        if isinstance(
                            fn, (ast.FunctionDef, ast.AsyncFunctionDef)
                        ):
                            if fn.name == node.name and \
                               fn.lineno == node.line_start:
                                metrics.cyclomatic_complexity = \
                                    self._cyclomatic_complexity(fn)
                                break
                except (SyntaxError, IOError):
                    pass

            report.function_metrics.append(metrics)

    def _find_hot_functions(
        self, metrics: List[FunctionMetrics]
    ) -> List[FunctionMetrics]:
        """
        识别热点函数（被调用次数最多的函数）

        Args:
            metrics: 所有函数指标列表

        Returns:
            按调用次数降序排列的热点函数列表
        """
        hot = [
            m for m in metrics
            if m.call_count >= self.HOT_FUNCTION_THRESHOLD
        ]
        hot.sort(key=lambda x: x.call_count, reverse=True)
        return hot

    def _find_complex_functions(
        self, metrics: List[FunctionMetrics]
    ) -> List[FunctionMetrics]:
        """
        识别高复杂度函数

        Args:
            metrics: 所有函数指标列表

        Returns:
            按复杂度降序排列的高复杂度函数列表
        """
        complex_fns = [
            m for m in metrics
            if m.cyclomatic_complexity >= self.COMPLEXITY_THRESHOLD
        ]
        complex_fns.sort(
            key=lambda x: x.cyclomatic_complexity, reverse=True
        )
        return complex_fns

    def _compute_dependency_depths(self, report: AnalysisReport):
        """计算各模块的依赖深度"""
        for node in self.graph.get_all_nodes():
            if node.node_type == NodeType.MODULE:
                depth = self.graph.get_dependency_depth(node.node_id)
                report.dependency_depths[node.node_id] = depth

    @staticmethod
    def complexity_label(complexity: int) -> str:
        """
        根据圈复杂度返回风险等级标签

        Args:
            complexity: 圈复杂度值

        Returns:
            风险等级字符串
        """
        if complexity <= 5:
            return "低"
        elif complexity <= 10:
            return "中"
        elif complexity <= 20:
            return "高"
        else:
            return "极高"

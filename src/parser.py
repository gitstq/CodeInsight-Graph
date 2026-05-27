"""
多语言代码解析器模块

支持 Python、JavaScript/TypeScript、Go、Rust、Java 的 AST 解析，
提取函数/类/模块定义、import 依赖关系、函数调用关系。

使用标准库 ast 模块进行 Python 解析，其余语言使用正则表达式进行
轻量级模式匹配解析。
"""

import ast
import os
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set


class Language(Enum):
    """支持的编程语言枚举"""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    GO = "go"
    RUST = "rust"
    JAVA = "java"
    UNKNOWN = "unknown"


class NodeType(Enum):
    """代码节点类型枚举"""
    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    INTERFACE = "interface"
    STRUCT = "struct"
    ENUM = "enum"
    TRAIT = "trait"
    IMPL = "impl"


class EdgeType(Enum):
    """代码关系边类型枚举"""
    IMPORTS = "imports"
    CALLS = "calls"
    INHERITS = "inherits"
    IMPLEMENTS = "implements"
    CONTAINS = "contains"
    REFERENCES = "references"


@dataclass
class CodeNode:
    """代码节点数据结构"""
    node_id: str
    name: str
    node_type: NodeType
    file_path: str
    line_start: int = 0
    line_end: int = 0
    language: Language = Language.UNKNOWN
    docstring: str = ""
    signature: str = ""
    parent_id: Optional[str] = None
    metadata: Dict = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """序列化为字典"""
        return {
            "id": self.node_id,
            "name": self.name,
            "type": self.node_type.value,
            "file_path": self.file_path,
            "line_start": self.line_start,
            "line_end": self.line_end,
            "language": self.language.value,
            "docstring": self.docstring,
            "signature": self.signature,
            "parent_id": self.parent_id,
            "metadata": self.metadata,
        }


@dataclass
class CodeEdge:
    """代码关系边数据结构"""
    source_id: str
    target_id: str
    edge_type: EdgeType
    file_path: str = ""
    line_number: int = 0
    metadata: Dict = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """序列化为字典"""
        return {
            "source": self.source_id,
            "target": self.target_id,
            "type": self.edge_type.value,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "metadata": self.metadata,
        }


@dataclass
class ParseResult:
    """单个文件的解析结果"""
    file_path: str
    language: Language
    nodes: List[CodeNode] = field(default_factory=list)
    edges: List[CodeEdge] = field(default_factory=list)
    imports: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        """序列化为字典"""
        return {
            "file_path": self.file_path,
            "language": self.language.value,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
            "imports": self.imports,
            "errors": self.errors,
        }


# ---------------------------------------------------------------------------
# 语言检测
# ---------------------------------------------------------------------------

# 文件扩展名到语言的映射
EXTENSION_MAP = {
    ".py": Language.PYTHON,
    ".pyw": Language.PYTHON,
    ".js": Language.JAVASCRIPT,
    ".mjs": Language.JAVASCRIPT,
    ".cjs": Language.JAVASCRIPT,
    ".jsx": Language.JAVASCRIPT,
    ".ts": Language.TYPESCRIPT,
    ".tsx": Language.TYPESCRIPT,
    ".go": Language.GO,
    ".rs": Language.RUST,
    ".java": Language.JAVA,
}


def detect_language(file_path: str) -> Language:
    """根据文件扩展名检测编程语言"""
    _, ext = os.path.splitext(file_path)
    return EXTENSION_MAP.get(ext.lower(), Language.UNKNOWN)


# ---------------------------------------------------------------------------
# Python 解析器
# ---------------------------------------------------------------------------

class PythonParser:
    """Python 代码解析器，使用标准库 ast 模块"""

    def parse(self, file_path: str, source_code: str) -> ParseResult:
        """解析 Python 源代码文件"""
        result = ParseResult(
            file_path=file_path,
            language=Language.PYTHON,
        )
        module_name = self._file_to_module_name(file_path)

        # 创建模块节点
        module_node = CodeNode(
            node_id=f"mod:{module_name}",
            name=module_name,
            node_type=NodeType.MODULE,
            file_path=file_path,
            language=Language.PYTHON,
        )
        result.nodes.append(module_node)

        try:
            tree = ast.parse(source_code, filename=file_path)
        except SyntaxError as e:
            result.errors.append(f"语法错误 (行 {e.lineno}): {e.msg}")
            return result

        # 提取模块级文档字符串
        docstring = ast.get_docstring(tree) or ""
        module_node.docstring = docstring

        # 提取 import 语句
        self._extract_imports(tree, result, module_node.node_id)

        # 遍历 AST 提取定义和调用关系
        for node in ast.iter_child_nodes(tree):
            self._visit_node(node, result, module_node.node_id, file_path)

        return result

    def _file_to_module_name(self, file_path: str) -> str:
        """将文件路径转换为模块名"""
        base = os.path.splitext(os.path.basename(file_path))[0]
        return base

    def _extract_imports(self, tree: ast.AST, result: ParseResult,
                         module_id: str):
        """提取 import 语句"""
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    import_name = alias.asname or alias.name
                    result.imports.append(import_name)
                    result.edges.append(CodeEdge(
                        source_id=module_id,
                        target_id=f"mod:{import_name}",
                        edge_type=EdgeType.IMPORTS,
                        file_path=result.file_path,
                        line_number=node.lineno,
                    ))
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    result.imports.append(node.module)
                    result.edges.append(CodeEdge(
                        source_id=module_id,
                        target_id=f"mod:{node.module}",
                        edge_type=EdgeType.IMPORTS,
                        file_path=result.file_path,
                        line_number=node.lineno,
                    ))

    def _visit_node(self, node: ast.AST, result: ParseResult,
                    parent_id: str, file_path: str):
        """递归访问 AST 节点"""
        if isinstance(node, ast.ClassDef):
            self._handle_class_def(node, result, parent_id, file_path)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            self._handle_function_def(node, result, parent_id, file_path)

    def _handle_class_def(self, node: ast.ClassDef, result: ParseResult,
                          parent_id: str, file_path: str):
        """处理类定义"""
        class_id = f"cls:{node.name}"
        bases = []
        for base in node.bases:
            if isinstance(base, ast.Name):
                bases.append(base.id)
            elif isinstance(base, ast.Attribute):
                bases.append(ast.unparse(base))

        class_node = CodeNode(
            node_id=class_id,
            name=node.name,
            node_type=NodeType.CLASS,
            file_path=file_path,
            line_start=node.lineno,
            line_end=node.end_lineno or node.lineno,
            language=Language.PYTHON,
            docstring=ast.get_docstring(node) or "",
            signature=self._build_class_signature(node, bases),
            parent_id=parent_id,
            metadata={"bases": bases, "decorators": self._get_decorators(node)},
        )
        result.nodes.append(class_node)

        # 包含关系
        result.edges.append(CodeEdge(
            source_id=parent_id,
            target_id=class_id,
            edge_type=EdgeType.CONTAINS,
            file_path=file_path,
            line_number=node.lineno,
        ))

        # 继承关系
        for base_name in bases:
            result.edges.append(CodeEdge(
                source_id=class_id,
                target_id=f"cls:{base_name}",
                edge_type=EdgeType.INHERITS,
                file_path=file_path,
                line_number=node.lineno,
            ))

        # 处理类中的方法
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self._handle_function_def(
                    item, result, class_id, file_path, is_method=True
                )

    def _handle_function_def(self, node: ast.FunctionDef,
                             result: ParseResult, parent_id: str,
                             file_path: str, is_method: bool = False):
        """处理函数/方法定义"""
        func_id = f"fn:{node.name}"
        node_type = NodeType.METHOD if is_method else NodeType.FUNCTION

        # 提取函数调用
        calls = self._extract_calls(node)

        func_node = CodeNode(
            node_id=func_id,
            name=node.name,
            node_type=node_type,
            file_path=file_path,
            line_start=node.lineno,
            line_end=node.end_lineno or node.lineno,
            language=Language.PYTHON,
            docstring=ast.get_docstring(node) or "",
            signature=self._build_func_signature(node),
            parent_id=parent_id,
            metadata={
                "is_async": isinstance(node, ast.AsyncFunctionDef),
                "decorators": self._get_decorators(node),
                "args": self._get_arg_names(node),
            },
        )
        result.nodes.append(func_node)

        # 包含关系
        result.edges.append(CodeEdge(
            source_id=parent_id,
            target_id=func_id,
            edge_type=EdgeType.CONTAINS,
            file_path=file_path,
            line_number=node.lineno,
        ))

        # 调用关系
        for call_name, call_line in calls:
            result.edges.append(CodeEdge(
                source_id=func_id,
                target_id=f"fn:{call_name}",
                edge_type=EdgeType.CALLS,
                file_path=file_path,
                line_number=call_line,
            ))

    def _extract_calls(self, node: ast.AST) -> List[tuple]:
        """从函数体中提取函数调用"""
        calls = []
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                if isinstance(child.func, ast.Name):
                    calls.append((child.func.id, child.lineno))
                elif isinstance(child.func, ast.Attribute):
                    calls.append((child.func.attr, child.lineno))
        return calls

    def _build_func_signature(self, node: ast.FunctionDef) -> str:
        """构建函数签名"""
        args = []
        for arg in node.args.args:
            args.append(arg.arg)
        if node.args.vararg:
            args.append(f"*{node.args.vararg.arg}")
        if node.args.kwarg:
            args.append(f"**{node.args.kwarg.arg}")
        prefix = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
        return f"{prefix}def {node.name}({', '.join(args)})"

    def _build_class_signature(self, node: ast.ClassDef,
                               bases: List[str]) -> str:
        """构建类签名"""
        bases_str = ", ".join(bases) if bases else ""
        return f"class {node.name}({bases_str})"

    def _get_decorators(self, node: ast.AST) -> List[str]:
        """获取装饰器列表"""
        decorators = []
        if hasattr(node, "decorator_list"):
            for dec in node.decorator_list:
                try:
                    decorators.append(ast.unparse(dec))
                except Exception:
                    decorators.append("<decorator>")
        return decorators

    def _get_arg_names(self, node: ast.FunctionDef) -> List[str]:
        """获取参数名列表"""
        args = []
        for arg in node.args.args:
            args.append(arg.arg)
        if node.args.vararg:
            args.append(f"*{node.args.vararg.arg}")
        if node.args.kwarg:
            args.append(f"**{node.args.kwarg.arg}")
        return args


# ---------------------------------------------------------------------------
# JavaScript/TypeScript 解析器
# ---------------------------------------------------------------------------

class JSParser:
    """JavaScript/TypeScript 代码解析器，使用正则表达式"""

    def parse(self, file_path: str, source_code: str) -> ParseResult:
        """解析 JavaScript/TypeScript 源代码文件"""
        language = detect_language(file_path)
        module_name = os.path.splitext(os.path.basename(file_path))[0]

        result = ParseResult(
            file_path=file_path,
            language=language,
        )

        module_node = CodeNode(
            node_id=f"mod:{module_name}",
            name=module_name,
            node_type=NodeType.MODULE,
            file_path=file_path,
            language=language,
        )
        result.nodes.append(module_node)

        # 提取 import/export 语句
        self._extract_imports(source_code, result, module_node.node_id)

        # 提取类定义
        self._extract_classes(source_code, result, module_node.node_id,
                              file_path, language)

        # 提取函数定义
        self._extract_functions(source_code, result, module_node.node_id,
                                file_path, language)

        # 提取接口定义（TypeScript）
        if language == Language.TYPESCRIPT:
            self._extract_interfaces(source_code, result,
                                     module_node.node_id, file_path)

        return result

    def _extract_imports(self, source: str, result: ParseResult,
                         module_id: str):
        """提取 import 语句"""
        # import ... from 'module'
        pattern = r"""import\s+(?:(?:\{[^}]*\}|\*\s+as\s+\w+|\w+)(?:\s*,\s*(?:\{[^}]*\}|\*\s+as\s+\w+|\w+))*\s+from\s+)?['"]([^'"]+)['"]"""
        for m in re.finditer(pattern, source):
            module_name = m.group(1)
            line_num = source[:m.start()].count("\n") + 1
            result.imports.append(module_name)
            result.edges.append(CodeEdge(
                source_id=module_id,
                target_id=f"mod:{module_name}",
                edge_type=EdgeType.IMPORTS,
                file_path=result.file_path,
                line_number=line_num,
            ))

        # require('module')
        require_pattern = r"""require\s*\(\s*['"]([^'"]+)['"]\s*\)"""
        for m in re.finditer(require_pattern, source):
            module_name = m.group(1)
            line_num = source[:m.start()].count("\n") + 1
            result.imports.append(module_name)
            result.edges.append(CodeEdge(
                source_id=module_id,
                target_id=f"mod:{module_name}",
                edge_type=EdgeType.IMPORTS,
                file_path=result.file_path,
                line_number=line_num,
            ))

    def _extract_classes(self, source: str, result: ParseResult,
                         parent_id: str, file_path: str,
                         language: Language):
        """提取类定义"""
        # class ClassName extends BaseClass
        pattern = r"""(?:export\s+)?(?:default\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?"""
        for m in re.finditer(pattern, source):
            class_name = m.group(1)
            base_name = m.group(2)
            line_num = source[:m.start()].count("\n") + 1

            class_id = f"cls:{class_name}"
            bases = [base_name] if base_name else []

            class_node = CodeNode(
                node_id=class_id,
                name=class_name,
                node_type=NodeType.CLASS,
                file_path=file_path,
                line_start=line_num,
                language=language,
                signature=f"class {class_name}" +
                          (f" extends {base_name}" if base_name else ""),
                parent_id=parent_id,
                metadata={"bases": bases},
            )
            result.nodes.append(class_node)

            result.edges.append(CodeEdge(
                source_id=parent_id,
                target_id=class_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))

            if base_name:
                result.edges.append(CodeEdge(
                    source_id=class_id,
                    target_id=f"cls:{base_name}",
                    edge_type=EdgeType.INHERITS,
                    file_path=file_path,
                    line_number=line_num,
                ))

    def _extract_functions(self, source: str, result: ParseResult,
                           parent_id: str, file_path: str,
                           language: Language):
        """提取函数定义"""
        # function funcName(...) 或 const/let/var funcName = (...) =>
        patterns = [
            # function 关键字
            r"""(?:export\s+)?(?:async\s+)?function\s*\*?\s+(\w+)\s*\(""",
            # 箭头函数赋值
            r"""(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?(?:\([^)]*\)|[^=])\s*=>""",
        ]

        seen = set()
        for pattern in patterns:
            for m in re.finditer(pattern, source):
                func_name = m.group(1)
                if func_name in seen:
                    continue
                seen.add(func_name)

                line_num = source[:m.start()].count("\n") + 1
                func_id = f"fn:{func_name}"

                func_node = CodeNode(
                    node_id=func_id,
                    name=func_name,
                    node_type=NodeType.FUNCTION,
                    file_path=file_path,
                    line_start=line_num,
                    language=language,
                    signature=f"function {func_name}()",
                    parent_id=parent_id,
                )
                result.nodes.append(func_node)

                result.edges.append(CodeEdge(
                    source_id=parent_id,
                    target_id=func_id,
                    edge_type=EdgeType.CONTAINS,
                    file_path=file_path,
                    line_number=line_num,
                ))

    def _extract_interfaces(self, source: str, result: ParseResult,
                            parent_id: str, file_path: str):
        """提取 TypeScript 接口定义"""
        pattern = r"""(?:export\s+)?interface\s+(\w+)(?:\s+extends\s+([\w,\s]+))?"""
        for m in re.finditer(pattern, source):
            iface_name = m.group(1)
            extends_str = m.group(2)
            line_num = source[:m.start()].count("\n") + 1

            iface_id = f"iface:{iface_name}"
            extends_list = []
            if extends_str:
                extends_list = [e.strip() for e in extends_str.split(",")]

            iface_node = CodeNode(
                node_id=iface_id,
                name=iface_name,
                node_type=NodeType.INTERFACE,
                file_path=file_path,
                line_start=line_num,
                language=Language.TYPESCRIPT,
                signature=f"interface {iface_name}",
                parent_id=parent_id,
                metadata={"extends": extends_list},
            )
            result.nodes.append(iface_node)

            result.edges.append(CodeEdge(
                source_id=parent_id,
                target_id=iface_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))

            for ext in extends_list:
                result.edges.append(CodeEdge(
                    source_id=iface_id,
                    target_id=f"iface:{ext}",
                    edge_type=EdgeType.INHERITS,
                    file_path=file_path,
                    line_number=line_num,
                ))


# ---------------------------------------------------------------------------
# Go 解析器
# ---------------------------------------------------------------------------

class GoParser:
    """Go 代码解析器，使用正则表达式"""

    def parse(self, file_path: str, source_code: str) -> ParseResult:
        """解析 Go 源代码文件"""
        module_name = os.path.splitext(os.path.basename(file_path))[0]

        result = ParseResult(
            file_path=file_path,
            language=Language.GO,
        )

        module_node = CodeNode(
            node_id=f"mod:{module_name}",
            name=module_name,
            node_type=NodeType.MODULE,
            file_path=file_path,
            language=Language.GO,
        )
        result.nodes.append(module_node)

        # 提取 import
        self._extract_imports(source_code, result, module_node.node_id)

        # 提取 struct 定义
        self._extract_structs(source_code, result, module_node.node_id,
                              file_path)

        # 提取 interface 定义
        self._extract_interfaces(source_code, result, module_node.node_id,
                                 file_path)

        # 提取函数定义
        self._extract_functions(source_code, result, module_node.node_id,
                                file_path)

        # 提取方法定义
        self._extract_methods(source_code, result, file_path)

        return result

    def _extract_imports(self, source: str, result: ParseResult,
                         module_id: str):
        """提取 Go import 语句"""
        # import "package"
        pattern1 = r"""import\s+['"]([^'"]+)['"]"""
        for m in re.finditer(pattern1, source):
            pkg = m.group(1)
            line_num = source[:m.start()].count("\n") + 1
            result.imports.append(pkg)
            result.edges.append(CodeEdge(
                source_id=module_id,
                target_id=f"mod:{pkg}",
                edge_type=EdgeType.IMPORTS,
                file_path=result.file_path,
                line_number=line_num,
            ))

        # import ( ... )
        pattern2 = r"""import\s*\(\s*([\s\S]*?)\s*\)"""
        for m in re.finditer(pattern2, source):
            block = m.group(1)
            for line in block.strip().split("\n"):
                line = line.strip().strip('"').strip("'")
                if line and not line.startswith("_"):
                    result.imports.append(line)
                    line_num = source[:m.start()].count("\n") + 1
                    result.edges.append(CodeEdge(
                        source_id=module_id,
                        target_id=f"mod:{line}",
                        edge_type=EdgeType.IMPORTS,
                        file_path=result.file_path,
                        line_number=line_num,
                    ))

    def _extract_structs(self, source: str, result: ParseResult,
                         parent_id: str, file_path: str):
        """提取 Go struct 定义"""
        pattern = r"""type\s+(\w+)\s+struct\s*\{"""
        for m in re.finditer(pattern, source):
            name = m.group(1)
            line_num = source[:m.start()].count("\n") + 1
            struct_id = f"struct:{name}"

            node = CodeNode(
                node_id=struct_id,
                name=name,
                node_type=NodeType.STRUCT,
                file_path=file_path,
                line_start=line_num,
                language=Language.GO,
                signature=f"type {name} struct",
                parent_id=parent_id,
            )
            result.nodes.append(node)

            result.edges.append(CodeEdge(
                source_id=parent_id,
                target_id=struct_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))

    def _extract_interfaces(self, source: str, result: ParseResult,
                            parent_id: str, file_path: str):
        """提取 Go interface 定义"""
        pattern = r"""type\s+(\w+)\s+interface\s*\{"""
        for m in re.finditer(pattern, source):
            name = m.group(1)
            line_num = source[:m.start()].count("\n") + 1
            iface_id = f"iface:{name}"

            node = CodeNode(
                node_id=iface_id,
                name=name,
                node_type=NodeType.INTERFACE,
                file_path=file_path,
                line_start=line_num,
                language=Language.GO,
                signature=f"type {name} interface",
                parent_id=parent_id,
            )
            result.nodes.append(node)

            result.edges.append(CodeEdge(
                source_id=parent_id,
                target_id=iface_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))

    def _extract_functions(self, source: str, result: ParseResult,
                           parent_id: str, file_path: str):
        """提取 Go 函数定义"""
        pattern = r"""func\s+(\w+)\s*\("""
        for m in re.finditer(pattern, source):
            name = m.group(1)
            line_num = source[:m.start()].count("\n") + 1
            func_id = f"fn:{name}"

            node = CodeNode(
                node_id=func_id,
                name=name,
                node_type=NodeType.FUNCTION,
                file_path=file_path,
                line_start=line_num,
                language=Language.GO,
                signature=f"func {name}()",
                parent_id=parent_id,
            )
            result.nodes.append(node)

            result.edges.append(CodeEdge(
                source_id=parent_id,
                target_id=func_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))

    def _extract_methods(self, source: str, result: ParseResult,
                         file_path: str):
        """提取 Go 方法定义 (func (receiver) MethodName(...))"""
        pattern = r"""func\s*\(\s*\w+\s+\*?\s*(\w+)\s*\)\s+(\w+)\s*\("""
        for m in re.finditer(pattern, source):
            receiver = m.group(1)
            method_name = m.group(2)
            line_num = source[:m.start()].count("\n") + 1
            method_id = f"fn:{method_name}"
            receiver_id = f"struct:{receiver}"

            node = CodeNode(
                node_id=method_id,
                name=method_name,
                node_type=NodeType.METHOD,
                file_path=file_path,
                line_start=line_num,
                language=Language.GO,
                signature=f"func ({receiver}) {method_name}()",
                parent_id=receiver_id,
            )
            result.nodes.append(node)

            result.edges.append(CodeEdge(
                source_id=receiver_id,
                target_id=method_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))


# ---------------------------------------------------------------------------
# Rust 解析器
# ---------------------------------------------------------------------------

class RustParser:
    """Rust 代码解析器，使用正则表达式"""

    def parse(self, file_path: str, source_code: str) -> ParseResult:
        """解析 Rust 源代码文件"""
        module_name = os.path.splitext(os.path.basename(file_path))[0]

        result = ParseResult(
            file_path=file_path,
            language=Language.RUST,
        )

        module_node = CodeNode(
            node_id=f"mod:{module_name}",
            name=module_name,
            node_type=NodeType.MODULE,
            file_path=file_path,
            language=Language.RUST,
        )
        result.nodes.append(module_node)

        # 提取 use 语句
        self._extract_uses(source_code, result, module_node.node_id)

        # 提取 struct 定义
        self._extract_structs(source_code, result, module_node.node_id,
                              file_path)

        # 提取 enum 定义
        self._extract_enums(source_code, result, module_node.node_id,
                            file_path)

        # 提取 trait 定义
        self._extract_traits(source_code, result, module_node.node_id,
                             file_path)

        # 提取 impl 块
        self._extract_impls(source_code, result, module_node.node_id,
                            file_path)

        # 提取函数定义
        self._extract_functions(source_code, result, module_node.node_id,
                                file_path)

        return result

    def _extract_uses(self, source: str, result: ParseResult,
                      module_id: str):
        """提取 Rust use 语句"""
        pattern = r"""use\s+([\w:]+)(?:::\{[^}]*\})?\s*;"""
        for m in re.finditer(pattern, source):
            crate_path = m.group(1)
            line_num = source[:m.start()].count("\n") + 1
            result.imports.append(crate_path)
            result.edges.append(CodeEdge(
                source_id=module_id,
                target_id=f"mod:{crate_path}",
                edge_type=EdgeType.IMPORTS,
                file_path=result.file_path,
                line_number=line_num,
            ))

    def _extract_structs(self, source: str, result: ParseResult,
                         parent_id: str, file_path: str):
        """提取 Rust struct 定义"""
        pattern = r"""(?:pub\s+)?struct\s+(\w+)"""
        for m in re.finditer(pattern, source):
            name = m.group(1)
            line_num = source[:m.start()].count("\n") + 1
            struct_id = f"struct:{name}"

            node = CodeNode(
                node_id=struct_id,
                name=name,
                node_type=NodeType.STRUCT,
                file_path=file_path,
                line_start=line_num,
                language=Language.RUST,
                signature=f"struct {name}",
                parent_id=parent_id,
            )
            result.nodes.append(node)

            result.edges.append(CodeEdge(
                source_id=parent_id,
                target_id=struct_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))

    def _extract_enums(self, source: str, result: ParseResult,
                       parent_id: str, file_path: str):
        """提取 Rust enum 定义"""
        pattern = r"""(?:pub\s+)?enum\s+(\w+)"""
        for m in re.finditer(pattern, source):
            name = m.group(1)
            line_num = source[:m.start()].count("\n") + 1
            enum_id = f"enum:{name}"

            node = CodeNode(
                node_id=enum_id,
                name=name,
                node_type=NodeType.ENUM,
                file_path=file_path,
                line_start=line_num,
                language=Language.RUST,
                signature=f"enum {name}",
                parent_id=parent_id,
            )
            result.nodes.append(node)

            result.edges.append(CodeEdge(
                source_id=parent_id,
                target_id=enum_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))

    def _extract_traits(self, source: str, result: ParseResult,
                        parent_id: str, file_path: str):
        """提取 Rust trait 定义"""
        pattern = r"""(?:pub\s+)?trait\s+(\w+)(?:\s*<[^>]*>)?(?:\s*:\s*([\w\s,<>]+))?"""
        for m in re.finditer(pattern, source):
            name = m.group(1)
            line_num = source[:m.start()].count("\n") + 1
            trait_id = f"trait:{name}"

            node = CodeNode(
                node_id=trait_id,
                name=name,
                node_type=NodeType.TRAIT,
                file_path=file_path,
                line_start=line_num,
                language=Language.RUST,
                signature=f"trait {name}",
                parent_id=parent_id,
            )
            result.nodes.append(node)

            result.edges.append(CodeEdge(
                source_id=parent_id,
                target_id=trait_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))

    def _extract_impls(self, source: str, result: ParseResult,
                       parent_id: str, file_path: str):
        """提取 Rust impl 块"""
        # impl Trait for Struct
        pattern = r"""impl\s+(?:(\w+)\s+for\s+)?(\w+)"""
        for m in re.finditer(pattern, source):
            trait_name = m.group(1)
            struct_name = m.group(2)
            line_num = source[:m.start()].count("\n") + 1
            impl_id = f"impl:{struct_name}"

            node = CodeNode(
                node_id=impl_id,
                name=f"impl {struct_name}",
                node_type=NodeType.IMPL,
                file_path=file_path,
                line_start=line_num,
                language=Language.RUST,
                signature=f"impl {struct_name}",
                parent_id=parent_id,
                metadata={"trait": trait_name},
            )
            result.nodes.append(node)

            result.edges.append(CodeEdge(
                source_id=parent_id,
                target_id=impl_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))

            if trait_name:
                result.edges.append(CodeEdge(
                    source_id=impl_id,
                    target_id=f"trait:{trait_name}",
                    edge_type=EdgeType.IMPLEMENTS,
                    file_path=file_path,
                    line_number=line_num,
                ))

    def _extract_functions(self, source: str, result: ParseResult,
                           parent_id: str, file_path: str):
        """提取 Rust 函数定义"""
        pattern = r"""(?:pub\s+)?(?:async\s+)?fn\s+(\w+)\s*[\(<]"""
        for m in re.finditer(pattern, source):
            name = m.group(1)
            # 跳过 impl 块内的方法（已由 impl 处理）
            line_num = source[:m.start()].count("\n") + 1
            func_id = f"fn:{name}"

            node = CodeNode(
                node_id=func_id,
                name=name,
                node_type=NodeType.FUNCTION,
                file_path=file_path,
                line_start=line_num,
                language=Language.RUST,
                signature=f"fn {name}()",
                parent_id=parent_id,
            )
            result.nodes.append(node)

            result.edges.append(CodeEdge(
                source_id=parent_id,
                target_id=func_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))


# ---------------------------------------------------------------------------
# Java 解析器
# ---------------------------------------------------------------------------

class JavaParser:
    """Java 代码解析器，使用正则表达式"""

    def parse(self, file_path: str, source_code: str) -> ParseResult:
        """解析 Java 源代码文件"""
        class_name = os.path.splitext(os.path.basename(file_path))[0]

        result = ParseResult(
            file_path=file_path,
            language=Language.JAVA,
        )

        module_node = CodeNode(
            node_id=f"mod:{class_name}",
            name=class_name,
            node_type=NodeType.MODULE,
            file_path=file_path,
            language=Language.JAVA,
        )
        result.nodes.append(module_node)

        # 提取 import
        self._extract_imports(source_code, result, module_node.node_id)

        # 提取 package
        self._extract_package(source_code, result)

        # 提取类定义
        self._extract_classes(source_code, result, module_node.node_id,
                              file_path)

        # 提取接口定义
        self._extract_interfaces(source_code, result, module_node.node_id,
                                 file_path)

        return result

    def _extract_package(self, source: str, result: ParseResult):
        """提取 Java package 声明"""
        pattern = r"""package\s+([\w.]+)\s*;"""
        m = re.search(pattern, source)
        if m:
            result.imports.insert(0, m.group(1))

    def _extract_imports(self, source: str, result: ParseResult,
                         module_id: str):
        """提取 Java import 语句"""
        pattern = r"""import\s+(?:static\s+)?([\w.*]+)\s*;"""
        for m in re.finditer(pattern, source):
            import_path = m.group(1)
            line_num = source[:m.start()].count("\n") + 1
            result.imports.append(import_path)
            result.edges.append(CodeEdge(
                source_id=module_id,
                target_id=f"mod:{import_path}",
                edge_type=EdgeType.IMPORTS,
                file_path=result.file_path,
                line_number=line_num,
            ))

    def _extract_classes(self, source: str, result: ParseResult,
                         parent_id: str, file_path: str):
        """提取 Java 类定义"""
        pattern = (
            r"""(?:(?:public|private|protected)\s+)?"""
            r"""(?:abstract\s+|final\s+|static\s+)*"""
            r"""class\s+(\w+)"""
            r"""(?:\s+extends\s+(\w+))?"""
            r"""(?:\s+implements\s+([\w,\s]+))?"""
        )
        for m in re.finditer(pattern, source):
            class_name = m.group(1)
            extends = m.group(2)
            implements_str = m.group(3)
            line_num = source[:m.start()].count("\n") + 1

            class_id = f"cls:{class_name}"
            bases = []
            impl_list = []

            if extends:
                bases.append(extends)
            if implements_str:
                impl_list = [i.strip() for i in implements_str.split(",")]

            node = CodeNode(
                node_id=class_id,
                name=class_name,
                node_type=NodeType.CLASS,
                file_path=file_path,
                line_start=line_num,
                language=Language.JAVA,
                signature=f"class {class_name}" +
                          (f" extends {extends}" if extends else "") +
                          (f" implements {implements_str}"
                           if implements_str else ""),
                parent_id=parent_id,
                metadata={"extends": extends, "implements": impl_list},
            )
            result.nodes.append(node)

            result.edges.append(CodeEdge(
                source_id=parent_id,
                target_id=class_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))

            if extends:
                result.edges.append(CodeEdge(
                    source_id=class_id,
                    target_id=f"cls:{extends}",
                    edge_type=EdgeType.INHERITS,
                    file_path=file_path,
                    line_number=line_num,
                ))

            for impl in impl_list:
                result.edges.append(CodeEdge(
                    source_id=class_id,
                    target_id=f"iface:{impl}",
                    edge_type=EdgeType.IMPLEMENTS,
                    file_path=file_path,
                    line_number=line_num,
                ))

            # 提取类中的方法
            self._extract_methods_in_class(
                source, class_id, class_name, file_path, result
            )

    def _extract_methods_in_class(self, source: str, class_id: str,
                                  class_name: str, file_path: str,
                                  result: ParseResult):
        """提取类中的方法定义"""
        # 简单方法提取：在类定义范围内查找方法
        pattern = (
            r"""(?:(?:public|private|protected)\s+)?"""
            r"""(?:static\s+|abstract\s+|final\s+|synchronized\s+)*"""
            r"""(?:[\w<>\[\],\s]+\s+)"""  # 返回类型
            r"""(\w+)\s*\("""  # 方法名
        )
        for m in re.finditer(pattern, source):
            method_name = m.group(1)
            # 过滤掉关键字
            if method_name in ("class", "interface", "enum", "if",
                               "for", "while", "switch", "return",
                               "new", "throw", "try", "catch"):
                continue
            line_num = source[:m.start()].count("\n") + 1
            method_id = f"fn:{method_name}"

            node = CodeNode(
                node_id=method_id,
                name=method_name,
                node_type=NodeType.METHOD,
                file_path=file_path,
                line_start=line_num,
                language=Language.JAVA,
                signature=f"{method_name}()",
                parent_id=class_id,
            )
            result.nodes.append(node)

            result.edges.append(CodeEdge(
                source_id=class_id,
                target_id=method_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))

    def _extract_interfaces(self, source: str, result: ParseResult,
                            parent_id: str, file_path: str):
        """提取 Java 接口定义"""
        pattern = (
            r"""(?:(?:public|private|protected)\s+)?"""
            r"""(?:abstract\s+)?"""
            r"""interface\s+(\w+)"""
            r"""(?:\s+extends\s+([\w,\s]+))?"""
        )
        for m in re.finditer(pattern, source):
            iface_name = m.group(1)
            extends_str = m.group(2)
            line_num = source[:m.start()].count("\n") + 1

            iface_id = f"iface:{iface_name}"
            extends_list = []
            if extends_str:
                extends_list = [e.strip() for e in extends_str.split(",")]

            node = CodeNode(
                node_id=iface_id,
                name=iface_name,
                node_type=NodeType.INTERFACE,
                file_path=file_path,
                line_start=line_num,
                language=Language.JAVA,
                signature=f"interface {iface_name}",
                parent_id=parent_id,
                metadata={"extends": extends_list},
            )
            result.nodes.append(node)

            result.edges.append(CodeEdge(
                source_id=parent_id,
                target_id=iface_id,
                edge_type=EdgeType.CONTAINS,
                file_path=file_path,
                line_number=line_num,
            ))

            for ext in extends_list:
                result.edges.append(CodeEdge(
                    source_id=iface_id,
                    target_id=f"iface:{ext}",
                    edge_type=EdgeType.INHERITS,
                    file_path=file_path,
                    line_number=line_num,
                ))


# ---------------------------------------------------------------------------
# 统一解析器入口
# ---------------------------------------------------------------------------

# 解析器映射
PARSERS = {
    Language.PYTHON: PythonParser,
    Language.JAVASCRIPT: JSParser,
    Language.TYPESCRIPT: JSParser,
    Language.GO: GoParser,
    Language.RUST: RustParser,
    Language.JAVA: JavaParser,
}


class CodeParser:
    """
    统一代码解析器入口

    根据文件扩展名自动选择对应语言的解析器，
    支持单文件解析和目录批量解析。
    """

    # 需要跳过的目录名
    SKIP_DIRS = {
        "__pycache__", ".git", ".svn", "node_modules", "vendor",
        "venv", ".venv", "env", ".env", "dist", "build", ".idea",
        ".vscode", "target", "bin", "obj",
    }

    # 需要跳过的文件前缀
    SKIP_PREFIXES = (".", "_")

    def __init__(self):
        """初始化解析器"""
        self._parsers = {
            lang: parser_cls() for lang, parser_cls in PARSERS.items()
        }

    def parse_file(self, file_path: str) -> Optional[ParseResult]:
        """
        解析单个文件

        Args:
            file_path: 文件的绝对路径

        Returns:
            ParseResult 解析结果，如果不支持该语言则返回 None
        """
        language = detect_language(file_path)
        if language == Language.UNKNOWN:
            return None

        parser = self._parsers.get(language)
        if parser is None:
            return None

        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                source_code = f.read()
        except (IOError, OSError) as e:
            return ParseResult(
                file_path=file_path,
                language=language,
                errors=[f"读取文件失败: {e}"],
            )

        return parser.parse(file_path, source_code)

    def parse_directory(self, directory: str,
                        extensions: Optional[Set[str]] = None,
                        max_files: int = 1000) -> List[ParseResult]:
        """
        递归解析目录中的所有代码文件

        Args:
            directory: 目录路径
            extensions: 限定文件扩展名集合，None 表示使用默认支持列表
            max_files: 最大解析文件数量

        Returns:
            所有文件的解析结果列表
        """
        results = []
        file_count = 0

        if extensions is None:
            extensions = set(EXTENSION_MAP.keys())

        for root, dirs, files in os.walk(directory):
            # 过滤需要跳过的目录
            dirs[:] = [
                d for d in dirs
                if d not in self.SKIP_DIRS
                and not d.startswith(self.SKIP_PREFIXES)
            ]

            for filename in sorted(files):
                _, ext = os.path.splitext(filename)
                if ext.lower() not in extensions:
                    continue

                file_path = os.path.join(root, filename)
                result = self.parse_file(file_path)
                if result is not None:
                    results.append(result)
                    file_count += 1
                    if file_count >= max_files:
                        return results

        return results

    @staticmethod
    def get_supported_extensions() -> Set[str]:
        """获取所有支持的文件扩展名"""
        return set(EXTENSION_MAP.keys())

    @staticmethod
    def get_supported_languages() -> List[str]:
        """获取所有支持的编程语言"""
        return [lang.value for lang in Language if lang != Language.UNKNOWN]

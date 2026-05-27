"""
CodeParser 单元测试

测试多语言代码解析器的各项功能，包括:
- 语言检测
- Python AST 解析
- JavaScript/TypeScript 正则解析
- Go 代码解析
- Rust 代码解析
- Java 代码解析
- 目录批量解析
"""

import os
import sys
import tempfile
import unittest

# 将项目根目录添加到路径，以便作为包导入
_project_root = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, _project_root)

from src.parser import (
    CodeParser, CodeNode, CodeEdge, EdgeType, Language,
    NodeType, ParseResult, PythonParser, JSParser, GoParser,
    RustParser, JavaParser, detect_language,
)
from src.graph import KnowledgeGraph
from src.analyzer import CodeAnalyzer


class TestLanguageDetection(unittest.TestCase):
    """语言检测测试"""

    def test_python_file(self):
        self.assertEqual(detect_language("test.py"), Language.PYTHON)
        self.assertEqual(detect_language("app.pyw"), Language.PYTHON)

    def test_javascript_file(self):
        self.assertEqual(detect_language("app.js"), Language.JAVASCRIPT)
        self.assertEqual(detect_language("index.jsx"), Language.JAVASCRIPT)
        self.assertEqual(detect_language("app.mjs"), Language.JAVASCRIPT)

    def test_typescript_file(self):
        self.assertEqual(detect_language("app.ts"), Language.TYPESCRIPT)
        self.assertEqual(detect_language("app.tsx"), Language.TYPESCRIPT)

    def test_go_file(self):
        self.assertEqual(detect_language("main.go"), Language.GO)

    def test_rust_file(self):
        self.assertEqual(detect_language("lib.rs"), Language.RUST)

    def test_java_file(self):
        self.assertEqual(detect_language("App.java"), Language.JAVA)

    def test_unknown_file(self):
        self.assertEqual(detect_language("readme.txt"), Language.UNKNOWN)
        self.assertEqual(detect_language("data.csv"), Language.UNKNOWN)


class TestPythonParser(unittest.TestCase):
    """Python 解析器测试"""

    def setUp(self):
        self.parser = PythonParser()

    def test_basic_function(self):
        code = '''
def hello(name):
    """Say hello."""
    print(f"Hello, {name}!")
'''
        result = self.parser.parse("test.py", code)
        self.assertEqual(len(result.nodes), 2)  # module + function
        self.assertEqual(len(result.errors), 0)

        func_nodes = [n for n in result.nodes if n.node_type == NodeType.FUNCTION]
        self.assertEqual(len(func_nodes), 1)
        self.assertEqual(func_nodes[0].name, "hello")
        self.assertEqual(func_nodes[0].docstring, "Say hello.")

    def test_class_with_methods(self):
        code = '''
class Animal:
    """Base animal class."""

    def __init__(self, name):
        self.name = name

    def speak(self):
        return "..."
'''
        result = self.parser.parse("animal.py", code)
        class_nodes = [n for n in result.nodes if n.node_type == NodeType.CLASS]
        method_nodes = [n for n in result.nodes if n.node_type == NodeType.METHOD]

        self.assertEqual(len(class_nodes), 1)
        self.assertEqual(class_nodes[0].name, "Animal")
        self.assertEqual(len(method_nodes), 2)

    def test_inheritance(self):
        code = '''
class Dog(Animal):
    def speak(self):
        return "Woof!"
'''
        result = self.parser.parse("dog.py", code)
        inherit_edges = [e for e in result.edges if e.edge_type == EdgeType.INHERITS]
        self.assertEqual(len(inherit_edges), 1)
        self.assertEqual(inherit_edges[0].target_id, "cls:Animal")

    def test_imports(self):
        code = '''
import os
import sys
from collections import defaultdict
'''
        result = self.parser.parse("test.py", code)
        import_edges = [e for e in result.edges if e.edge_type == EdgeType.IMPORTS]
        self.assertEqual(len(import_edges), 3)
        self.assertIn("os", result.imports)
        self.assertIn("sys", result.imports)
        self.assertIn("collections", result.imports)

    def test_function_calls(self):
        code = '''
def process():
    data = read_file()
    result = transform(data)
    save(result)
'''
        result = self.parser.parse("test.py", code)
        call_edges = [e for e in result.edges if e.edge_type == EdgeType.CALLS]
        call_targets = [e.target_id for e in call_edges]
        self.assertIn("fn:read_file", call_targets)
        self.assertIn("fn:transform", call_targets)
        self.assertIn("fn:save", call_targets)

    def test_async_function(self):
        code = '''
async def fetch_data(url):
    return await request(url)
'''
        result = self.parser.parse("test.py", code)
        func_nodes = [n for n in result.nodes if n.node_type == NodeType.FUNCTION]
        self.assertEqual(len(func_nodes), 1)
        self.assertTrue(func_nodes[0].metadata.get("is_async", False))

    def test_syntax_error(self):
        code = 'def broken(\n'
        result = self.parser.parse("broken.py", code)
        self.assertEqual(len(result.errors), 1)


class TestJSParser(unittest.TestCase):
    """JavaScript/TypeScript 解析器测试"""

    def setUp(self):
        self.parser = JSParser()

    def test_function_declaration(self):
        code = '''
function greet(name) {
    return "Hello, " + name;
}
'''
        result = self.parser.parse("app.js", code)
        func_nodes = [n for n in result.nodes if n.node_type == NodeType.FUNCTION]
        self.assertEqual(len(func_nodes), 1)
        self.assertEqual(func_nodes[0].name, "greet")

    def test_arrow_function(self):
        code = '''
const add = (a, b) => a + b;
const multiply = (x, y) => { return x * y; };
'''
        result = self.parser.parse("utils.js", code)
        func_nodes = [n for n in result.nodes if n.node_type == NodeType.FUNCTION]
        self.assertTrue(len(func_nodes) >= 1)

    def test_class_definition(self):
        code = '''
class Person {
    constructor(name) {
        this.name = name;
    }
}
'''
        result = self.parser.parse("person.js", code)
        class_nodes = [n for n in result.nodes if n.node_type == NodeType.CLASS]
        self.assertEqual(len(class_nodes), 1)
        self.assertEqual(class_nodes[0].name, "Person")

    def test_class_extends(self):
        code = '''
class Dog extends Animal {
    bark() { return "Woof!"; }
}
'''
        result = self.parser.parse("dog.js", code)
        inherit_edges = [e for e in result.edges if e.edge_type == EdgeType.INHERITS]
        self.assertEqual(len(inherit_edges), 1)

    def test_import_statement(self):
        code = '''
import React from 'react';
import { useState } from 'react';
const fs = require('fs');
'''
        result = self.parser.parse("app.js", code)
        self.assertTrue(len(result.imports) >= 2)

    def test_typescript_interface(self):
        code = '''
interface User {
    name: string;
    age: number;
}

interface Admin extends User {
    permissions: string[];
}
'''
        result = self.parser.parse("types.ts", code)
        iface_nodes = [n for n in result.nodes
                       if n.node_type == NodeType.INTERFACE]
        self.assertEqual(len(iface_nodes), 2)


class TestGoParser(unittest.TestCase):
    """Go 解析器测试"""

    def setUp(self):
        self.parser = GoParser()

    def test_struct_definition(self):
        code = '''
type User struct {
    Name string
    Age  int
}
'''
        result = self.parser.parse("user.go", code)
        struct_nodes = [n for n in result.nodes if n.node_type == NodeType.STRUCT]
        self.assertEqual(len(struct_nodes), 1)
        self.assertEqual(struct_nodes[0].name, "User")

    def test_interface_definition(self):
        code = '''
type Reader interface {
    Read(p []byte) (n int, err error)
}
'''
        result = self.parser.parse("io.go", code)
        iface_nodes = [n for n in result.nodes
                       if n.node_type == NodeType.INTERFACE]
        self.assertEqual(len(iface_nodes), 1)
        self.assertEqual(iface_nodes[0].name, "Reader")

    def test_function_definition(self):
        code = '''
func Add(a int, b int) int {
    return a + b
}
'''
        result = self.parser.parse("math.go", code)
        func_nodes = [n for n in result.nodes if n.node_type == NodeType.FUNCTION]
        self.assertEqual(len(func_nodes), 1)
        self.assertEqual(func_nodes[0].name, "Add")

    def test_method_definition(self):
        code = '''
func (u *User) GetName() string {
    return u.Name
}
'''
        result = self.parser.parse("user.go", code)
        method_nodes = [n for n in result.nodes if n.node_type == NodeType.METHOD]
        self.assertEqual(len(method_nodes), 1)
        self.assertEqual(method_nodes[0].name, "GetName")

    def test_import_statement(self):
        code = '''
import "fmt"
import (
    "os"
    "strings"
)
'''
        result = self.parser.parse("main.go", code)
        self.assertIn("fmt", result.imports)
        self.assertIn("os", result.imports)
        self.assertIn("strings", result.imports)


class TestRustParser(unittest.TestCase):
    """Rust 解析器测试"""

    def setUp(self):
        self.parser = RustParser()

    def test_struct_definition(self):
        code = '''
pub struct Config {
    name: String,
    debug: bool,
}
'''
        result = self.parser.parse("config.rs", code)
        struct_nodes = [n for n in result.nodes if n.node_type == NodeType.STRUCT]
        self.assertEqual(len(struct_nodes), 1)
        self.assertEqual(struct_nodes[0].name, "Config")

    def test_enum_definition(self):
        code = '''
enum Result<T, E> {
    Ok(T),
    Err(E),
}
'''
        result = self.parser.parse("result.rs", code)
        enum_nodes = [n for n in result.nodes if n.node_type == NodeType.ENUM]
        self.assertEqual(len(enum_nodes), 1)
        self.assertEqual(enum_nodes[0].name, "Result")

    def test_trait_definition(self):
        code = '''
pub trait Display {
    fn fmt(&self) -> String;
}
'''
        result = self.parser.parse("display.rs", code)
        trait_nodes = [n for n in result.nodes if n.node_type == NodeType.TRAIT]
        self.assertEqual(len(trait_nodes), 1)
        self.assertEqual(trait_nodes[0].name, "Display")

    def test_impl_block(self):
        code = '''
impl User {
    pub fn new(name: &str) -> Self {
        User { name: name.to_string() }
    }
}
'''
        result = self.parser.parse("user.rs", code)
        impl_nodes = [n for n in result.nodes if n.node_type == NodeType.IMPL]
        self.assertEqual(len(impl_nodes), 1)

    def test_use_statement(self):
        code = '''
use std::collections::HashMap;
use std::io::{self, Read};
'''
        result = self.parser.parse("main.rs", code)
        self.assertTrue(len(result.imports) >= 1)


class TestJavaParser(unittest.TestCase):
    """Java 解析器测试"""

    def setUp(self):
        self.parser = JavaParser()

    def test_class_definition(self):
        code = '''
public class Person {
    private String name;

    public String getName() {
        return name;
    }
}
'''
        result = self.parser.parse("Person.java", code)
        class_nodes = [n for n in result.nodes if n.node_type == NodeType.CLASS]
        self.assertEqual(len(class_nodes), 1)
        self.assertEqual(class_nodes[0].name, "Person")

    def test_class_extends(self):
        code = '''
public class Dog extends Animal {
    public void bark() {}
}
'''
        result = self.parser.parse("Dog.java", code)
        inherit_edges = [e for e in result.edges if e.edge_type == EdgeType.INHERITS]
        self.assertEqual(len(inherit_edges), 1)

    def test_interface_definition(self):
        code = '''
public interface Serializable {
    void serialize();
}
'''
        result = self.parser.parse("Serializable.java", code)
        iface_nodes = [n for n in result.nodes
                       if n.node_type == NodeType.INTERFACE]
        self.assertEqual(len(iface_nodes), 1)
        self.assertEqual(iface_nodes[0].name, "Serializable")

    def test_implements(self):
        code = '''
public class DataStore implements Serializable, Comparable {
    public void serialize() {}
    public int compareTo(Object o) { return 0; }
}
'''
        result = self.parser.parse("DataStore.java", code)
        impl_edges = [e for e in result.edges
                      if e.edge_type == EdgeType.IMPLEMENTS]
        self.assertEqual(len(impl_edges), 2)

    def test_import_statement(self):
        code = '''
import java.util.List;
import java.util.ArrayList;
'''
        result = self.parser.parse("Main.java", code)
        self.assertIn("java.util.List", result.imports)
        self.assertIn("java.util.ArrayList", result.imports)


class TestCodeParser(unittest.TestCase):
    """统一解析器测试"""

    def setUp(self):
        self.parser = CodeParser()

    def test_supported_extensions(self):
        exts = CodeParser.get_supported_extensions()
        self.assertIn(".py", exts)
        self.assertIn(".js", exts)
        self.assertIn(".ts", exts)
        self.assertIn(".go", exts)
        self.assertIn(".rs", exts)
        self.assertIn(".java", exts)

    def test_supported_languages(self):
        langs = CodeParser.get_supported_languages()
        self.assertIn("python", langs)
        self.assertIn("javascript", langs)

    def test_parse_directory(self):
        """测试目录批量解析"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建测试文件
            py_file = os.path.join(tmpdir, "main.py")
            with open(py_file, "w") as f:
                f.write("""
def main():
    print('hello')

class App:
    def run(self):
        main()
""")

            js_file = os.path.join(tmpdir, "utils.js")
            with open(js_file, "w") as f:
                f.write("""
function helper() {
    return true;
}
""")

            results = self.parser.parse_directory(tmpdir)
            self.assertEqual(len(results), 2)

            # 验证 Python 解析结果
            py_result = [r for r in results if r.language == Language.PYTHON][0]
            self.assertTrue(len(py_result.nodes) > 0)

            # 验证 JS 解析结果
            js_result = [r for r in results if r.language == Language.JAVASCRIPT][0]
            self.assertTrue(len(js_result.nodes) > 0)

    def test_skip_directories(self):
        """测试跳过特定目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 创建正常文件
            py_file = os.path.join(tmpdir, "main.py")
            with open(py_file, "w") as f:
                f.write("def main(): pass\n")

            # 创建应跳过的目录
            node_modules = os.path.join(tmpdir, "node_modules")
            os.makedirs(node_modules)
            skip_file = os.path.join(node_modules, "lib.js")
            with open(skip_file, "w") as f:
                f.write("function lib() {}\n")

            results = self.parser.parse_directory(tmpdir)
            self.assertEqual(len(results), 1)

    def test_parse_unknown_file(self):
        """测试解析不支持的文件类型"""
        result = self.parser.parse_file("readme.txt")
        self.assertIsNone(result)


class TestKnowledgeGraph(unittest.TestCase):
    """知识图谱测试"""

    def setUp(self):
        self.graph = KnowledgeGraph()
        self.parser = CodeParser()

    def test_add_node_and_edge(self):
        node = CodeNode(
            node_id="fn:test",
            name="test",
            node_type=NodeType.FUNCTION,
            file_path="test.py",
            language=Language.PYTHON,
        )
        self.graph.add_node(node)

        edge = CodeEdge(
            source_id="fn:main",
            target_id="fn:test",
            edge_type=EdgeType.CALLS,
        )
        self.graph.add_edge(edge)

        self.assertEqual(self.graph.node_count, 1)
        self.assertEqual(self.graph.edge_count, 1)

    def test_search_nodes(self):
        self.graph.add_node(CodeNode(
            node_id="fn:calculate",
            name="calculate",
            node_type=NodeType.FUNCTION,
            file_path="math.py",
        ))
        self.graph.add_node(CodeNode(
            node_id="fn:validate",
            name="validate",
            node_type=NodeType.FUNCTION,
            file_path="check.py",
        ))

        results = self.graph.search_nodes("calc")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].name, "calculate")

    def test_serialization(self):
        """测试 JSON 序列化和反序列化"""
        self.graph.add_node(CodeNode(
            node_id="mod:mymodule",
            name="mymodule",
            node_type=NodeType.MODULE,
            file_path="module.py",
            language=Language.PYTHON,
        ))
        self.graph.add_edge(CodeEdge(
            source_id="mod:mymodule",
            target_id="mod:os",
            edge_type=EdgeType.IMPORTS,
        ))

        json_str = self.graph.to_json()
        self.assertIn("mymodule", json_str)

        # 反序列化
        restored = KnowledgeGraph.from_json(json_str)
        self.assertEqual(restored.node_count, 1)
        self.assertEqual(restored.edge_count, 1)

    def test_build_from_directory(self):
        """测试从目录构建图谱"""
        with tempfile.TemporaryDirectory() as tmpdir:
            py_file = os.path.join(tmpdir, "app.py")
            with open(py_file, "w") as f:
                f.write("""
import os

class App:
    def start(self):
        self.init()

    def init(self):
        os.getcwd()
""")

            self.graph.build_from_directory(tmpdir)
            self.assertTrue(self.graph.node_count > 0)
            self.assertTrue(self.graph.edge_count > 0)

    def test_get_statistics(self):
        """测试统计信息"""
        self.graph.add_node(CodeNode(
            node_id="mod:app",
            name="app",
            node_type=NodeType.MODULE,
            file_path="app.py",
            language=Language.PYTHON,
        ))
        stats = self.graph.get_statistics()
        self.assertEqual(stats["total_nodes"], 1)
        self.assertIn("python", stats["languages"])


class TestCodeAnalyzer(unittest.TestCase):
    """代码分析引擎测试"""

    def setUp(self):
        self.graph = KnowledgeGraph()

    def test_complexity_label(self):
        self.assertEqual(CodeAnalyzer.complexity_label(3), "低")
        self.assertEqual(CodeAnalyzer.complexity_label(7), "中")
        self.assertEqual(CodeAnalyzer.complexity_label(15), "高")
        self.assertEqual(CodeAnalyzer.complexity_label(25), "极高")

    def test_analyze_python_code(self):
        """测试 Python 代码分析"""
        with tempfile.TemporaryDirectory() as tmpdir:
            py_file = os.path.join(tmpdir, "complex.py")
            with open(py_file, "w") as f:
                f.write("""
def simple():
    return 1

def complex_func(x, y, z):
    if x > 0:
        if y > 0:
            for i in range(z):
                if i % 2 == 0:
                    pass
        elif y < 0:
            while x > 10:
                x -= 1
    else:
        try:
            x / y
        except ZeroDivisionError:
            return -1
    return x + y + z
""")

            self.graph.build_from_directory(tmpdir)
            analyzer = CodeAnalyzer(self.graph)
            report = analyzer.analyze(project_path=tmpdir)

            self.assertEqual(report.total_files, 1)
            self.assertTrue(report.total_functions >= 2)
            self.assertTrue(len(report.function_metrics) >= 2)

            # 验证复杂度计算
            complex_fn = next(
                (f for f in report.function_metrics
                 if f.function_name == "complex_func"),
                None,
            )
            if complex_fn:
                self.assertTrue(complex_fn.cyclomatic_complexity > 1)

    def test_report_summary(self):
        """测试报告摘要生成"""
        with tempfile.TemporaryDirectory() as tmpdir:
            py_file = os.path.join(tmpdir, "app.py")
            with open(py_file, "w") as f:
                f.write("""
class App:
    def run(self):
        print('running')
""")

            self.graph.build_from_directory(tmpdir)
            analyzer = CodeAnalyzer(self.graph)
            report = analyzer.analyze(project_path=tmpdir)

            summary = report.summary()
            self.assertIn("CodeInsight-Graph", summary)
            self.assertIn(str(report.total_files), summary)


if __name__ == "__main__":
    unittest.main()

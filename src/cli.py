"""
CLI 入口模块

使用 argparse 提供命令行接口，支持以下子命令:
- analyze: 分析代码目录，生成图谱和分析报告
- serve:  启动 Web 可视化服务器
- export: 导出图谱为 JSON 文件
- ask:    AI 问答（可选）
"""

import argparse
import json
import os
import sys


def cmd_analyze(args):
    """
    analyze 子命令：分析代码目录

    解析指定目录中的代码文件，构建知识图谱，
    输出分析报告摘要。
    """
    from .parser import CodeParser
    from .graph import KnowledgeGraph
    from .analyzer import CodeAnalyzer

    target_dir = os.path.abspath(args.directory)
    if not os.path.isdir(target_dir):
        print(f"错误: 目录不存在 - {target_dir}", file=sys.stderr)
        sys.exit(1)

    print(f"\n  正在分析目录: {target_dir}")
    print("  " + "-" * 40)

    # 构建图谱
    graph = KnowledgeGraph()
    graph.build_from_directory(
        target_dir,
        max_files=args.max_files,
    )

    if graph.node_count == 0:
        print("  未找到可分析的代码文件。")
        print(f"  支持的语言: {', '.join(CodeParser.get_supported_languages())}")
        sys.exit(0)

    # 代码分析
    analyzer = CodeAnalyzer(graph)
    report = analyzer.analyze(project_path=target_dir)

    # 输出报告
    print(report.summary())

    # 可选：导出 JSON
    if args.output:
        output_path = os.path.abspath(args.output)
        graph.to_json_file(output_path)
        print(f"\n  图谱数据已导出: {output_path}")

    if args.analysis_output:
        analysis_path = os.path.abspath(args.analysis_output)
        with open(analysis_path, "w", encoding="utf-8") as f:
            json.dump(report.to_dict(), f, indent=2, ensure_ascii=False)
        print(f"  分析报告已导出: {analysis_path}")


def cmd_serve(args):
    """
    serve 子命令：启动 Web 可视化服务器

    加载已分析的图谱数据（或实时分析），启动 HTTP 服务器。
    """
    from .graph import KnowledgeGraph
    from .analyzer import CodeAnalyzer
    from .server import serve

    target_dir = os.path.abspath(args.directory)
    if not os.path.isdir(target_dir):
        print(f"错误: 目录不存在 - {target_dir}", file=sys.stderr)
        sys.exit(1)

    # 构建图谱
    print(f"  正在分析目录: {target_dir}")
    graph = KnowledgeGraph()
    graph.build_from_directory(
        target_dir,
        max_files=args.max_files,
    )

    if graph.node_count == 0:
        print("  未找到可分析的代码文件。")
        sys.exit(0)

    # 生成分析报告
    analyzer = CodeAnalyzer(graph)
    report = analyzer.analyze(project_path=target_dir)
    analysis_data = report.to_dict()

    # 启动服务器
    serve(
        graph=graph,
        host=args.host,
        port=args.port,
        open_browser=not args.no_browser,
        analysis_report=analysis_data,
    )


def cmd_export(args):
    """
    export 子命令：导出图谱数据

    将代码目录分析结果导出为 JSON 文件。
    """
    from .graph import KnowledgeGraph

    target_dir = os.path.abspath(args.directory)
    if not os.path.isdir(target_dir):
        print(f"错误: 目录不存在 - {target_dir}", file=sys.stderr)
        sys.exit(1)

    output_path = os.path.abspath(args.output)
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    print(f"  正在分析目录: {target_dir}")

    graph = KnowledgeGraph()
    graph.build_from_directory(
        target_dir,
        max_files=args.max_files,
    )

    if graph.node_count == 0:
        print("  未找到可分析的代码文件。")
        sys.exit(0)

    # 导出 JSON
    graph.to_json_file(output_path)
    print(f"  图谱数据已导出: {output_path}")
    print(f"  节点数: {graph.node_count}")
    print(f"  边数: {graph.edge_count}")

    # 可选：同时导出分析报告
    if args.with_analysis:
        from .analyzer import CodeAnalyzer

        analyzer = CodeAnalyzer(graph)
        report = analyzer.analyze(project_path=target_dir)

        analysis_path = output_path.replace(".json", "_analysis.json")
        with open(analysis_path, "w", encoding="utf-8") as f:
            json.dump(report.to_dict(), f, indent=2, ensure_ascii=False)
        print(f"  分析报告已导出: {analysis_path}")


def cmd_ask(args):
    """
    ask 子命令：AI 问答

    基于图谱数据进行 AI 问答（需要 requests 库和 API 密钥）。
    """
    from .graph import KnowledgeGraph

    try:
        from .ai_query import AIQueryEngine
    except ImportError as e:
        print(f"错误: AI 问答模块加载失败 - {e}", file=sys.stderr)
        print("请安装 requests 库: pip install requests", file=sys.stderr)
        sys.exit(1)

    target_dir = os.path.abspath(args.directory)
    if not os.path.isdir(target_dir):
        print(f"错误: 目录不存在 - {target_dir}", file=sys.stderr)
        sys.exit(1)

    # 构建图谱
    print(f"  正在分析目录: {target_dir}")
    graph = KnowledgeGraph()
    graph.build_from_directory(
        target_dir,
        max_files=args.max_files,
    )

    if graph.node_count == 0:
        print("  未找到可分析的代码文件。")
        sys.exit(0)

    graph_data = graph.to_dict()

    # 初始化 AI 引擎
    try:
        engine = AIQueryEngine(
            provider=args.provider,
            api_key=args.api_key,
            model=args.model,
            base_url=args.base_url,
        )
    except ImportError:
        print("错误: AI 问答功能需要 requests 库", file=sys.stderr)
        print("请运行: pip install requests", file=sys.stderr)
        sys.exit(1)

    # 单次问答模式
    if args.question:
        answer = engine.ask(args.question, graph_data)
        print(f"\n  问题: {args.question}")
        print(f"  回答: {answer}\n")
    else:
        # 交互式问答模式
        engine.interactive_mode(graph_data)


def build_parser() -> argparse.ArgumentParser:
    """
    构建 CLI 参数解析器

    Returns:
        argparse.ArgumentParser 实例
    """
    parser = argparse.ArgumentParser(
        prog="codeinsight",
        description="CodeInsight-Graph: 轻量级代码知识图谱可视化交互引擎",
        epilog="示例:\n"
               "  codeinsight analyze ./my_project\n"
               "  codeinsight serve ./my_project --port 3000\n"
               "  codeinsight export ./my_project -o graph.json\n"
               "  codeinsight ask ./my_project -q '这个项目的架构是什么？'",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"CodeInsight-Graph v1.0.0",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        help="可用子命令",
    )

    # --- analyze 子命令 ---
    analyze_parser = subparsers.add_parser(
        "analyze",
        help="分析代码目录，生成图谱和分析报告",
    )
    analyze_parser.add_argument(
        "directory",
        help="要分析的代码目录路径",
    )
    analyze_parser.add_argument(
        "-o", "--output",
        help="导出图谱 JSON 文件路径",
        default=None,
    )
    analyze_parser.add_argument(
        "-a", "--analysis-output",
        help="导出分析报告 JSON 文件路径",
        default=None,
    )
    analyze_parser.add_argument(
        "--max-files",
        type=int,
        default=1000,
        help="最大解析文件数量 (默认: 1000)",
    )

    # --- serve 子命令 ---
    serve_parser = subparsers.add_parser(
        "serve",
        help="启动 Web 可视化服务器",
    )
    serve_parser.add_argument(
        "directory",
        help="要分析的代码目录路径",
    )
    serve_parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="监听地址 (默认: 127.0.0.1)",
    )
    serve_parser.add_argument(
        "-p", "--port",
        type=int,
        default=8080,
        help="监听端口 (默认: 8080)",
    )
    serve_parser.add_argument(
        "--no-browser",
        action="store_true",
        help="不自动打开浏览器",
    )
    serve_parser.add_argument(
        "--max-files",
        type=int,
        default=1000,
        help="最大解析文件数量 (默认: 1000)",
    )

    # --- export 子命令 ---
    export_parser = subparsers.add_parser(
        "export",
        help="导出图谱为 JSON 文件",
    )
    export_parser.add_argument(
        "directory",
        help="要分析的代码目录路径",
    )
    export_parser.add_argument(
        "-o", "--output",
        required=True,
        help="输出 JSON 文件路径",
    )
    export_parser.add_argument(
        "--with-analysis",
        action="store_true",
        help="同时导出分析报告",
    )
    export_parser.add_argument(
        "--max-files",
        type=int,
        default=1000,
        help="最大解析文件数量 (默认: 1000)",
    )

    # --- ask 子命令 ---
    ask_parser = subparsers.add_parser(
        "ask",
        help="AI 问答（需要 requests 库和 API 密钥）",
    )
    ask_parser.add_argument(
        "directory",
        help="要分析的代码目录路径",
    )
    ask_parser.add_argument(
        "-q", "--question",
        help="单次问答的问题（不指定则进入交互模式）",
        default=None,
    )
    ask_parser.add_argument(
        "--provider",
        choices=["openai", "claude"],
        default="openai",
        help="AI 提供商 (默认: openai)",
    )
    ask_parser.add_argument(
        "--api-key",
        help="API 密钥（也可通过环境变量设置）",
        default=None,
    )
    ask_parser.add_argument(
        "--model",
        help="模型名称",
        default=None,
    )
    ask_parser.add_argument(
        "--base-url",
        help="自定义 API 基础 URL",
        default=None,
    )
    ask_parser.add_argument(
        "--max-files",
        type=int,
        default=1000,
        help="最大解析文件数量 (默认: 1000)",
    )

    return parser


def main(argv: list = None):
    """
    CLI 主入口

    Args:
        argv: 命令行参数列表，None 表示使用 sys.argv
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        sys.exit(0)

    # 分发到子命令处理函数
    command_map = {
        "analyze": cmd_analyze,
        "serve": cmd_serve,
        "export": cmd_export,
        "ask": cmd_ask,
    }

    handler = command_map.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()

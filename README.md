<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/Dependencies-Zero-success.svg" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/D3.js-v7-orange.svg" alt="D3.js v7">
</p>

<h1 align="center">CodeInsight-Graph</h1>

<p align="center">
  <b>轻量级代码知识图谱可视化交互引擎</b><br>
  <i>Lightweight Code Knowledge Graph Visualization & Interactive Engine</i>
</p>

<p align="center">
  <a href="#简体中文">简体中文</a> &nbsp;|&nbsp;
  <a href="#繁體中文">繁體中文</a> &nbsp;|&nbsp;
  <a href="#english">English</a>
</p>

<p align="center">
  <img src="https://via.placeholder.com/800x450/0d1117/58a6ff?text=CodeInsight-Graph+%E6%88%AA%E5%9B%BE%E5%8D%A0%E4%BD%8D" alt="CodeInsight-Graph Screenshot" width="800">
</p>

---

<a id="简体中文"></a>

## 简体中文

### 🎉 项目介绍

**CodeInsight-Graph** 是一款轻量级的代码知识图谱可视化交互引擎。它能自动解析你的代码仓库，提取函数、类、模块之间的调用关系与依赖链路，构建出一张完整的代码知识图谱，并通过内置的 Web 可视化界面进行交互式探索。

无论你是想快速了解一个陌生项目的架构全貌，还是深入追踪某个函数的调用链路，CodeInsight-Graph 都能帮你一目了然。

> 💡 **核心理念**：零外部依赖、开箱即用、一行命令启动可视化。

---

### ✨ 核心特性

- 🌐 **多语言代码解析** — 支持 **Python、JavaScript、TypeScript、Go、Rust、Java** 六种主流编程语言，自动识别文件类型并提取代码结构
- 🕸️ **知识图谱构建** — 自动生成节点（函数/类/模块/接口/结构体等）和关系边（调用/依赖/继承/实现），构建完整的代码关系图谱
- 📊 **代码质量分析** — 内置**圈复杂度计算、热点函数识别、依赖深度分析、代码行数统计**，帮你快速定位代码中的复杂度和风险点
- 🖥️ **内置 Web 可视化** — 基于 **D3.js v7** 的力导向图，支持**节点搜索、画布缩放、自由拖拽、详情面板、类型筛选**，交互体验丝滑流畅
- 🤖 **AI 问答集成** — 可选接入 **OpenAI / Claude API**，基于图谱数据进行智能代码问答，让 AI 帮你解读项目架构
- ⌨️ **全功能 CLI 工具** — 提供 `analyze`、`serve`、`export`、`ask` 四个子命令，覆盖分析、可视化、导出、问答全流程
- 🪶 **零外部依赖** — 核心功能仅依赖 Python 标准库，**无需安装任何第三方包**即可运行
- 📦 **JSON 序列化** — 图谱数据可导出为标准 JSON 格式，方便与其他工具集成或二次开发

---

### 🚀 快速开始

#### 环境要求

- **Python 3.8** 或更高版本
- 现代浏览器（用于 Web 可视化）

#### 安装

```bash
# 克隆项目
git clone https://github.com/gitstq/CodeInsight-Graph.git
cd CodeInsight-Graph

# 以开发模式安装（注册 codeinsight 命令）
pip install -e .
```

> 📌 也可以不安装，直接使用 `python -m src.cli` 运行。

#### 启动

```bash
# 分析代码目录，输出分析报告
codeinsight analyze ./my_project

# 启动 Web 可视化服务器（自动打开浏览器）
codeinsight serve ./my_project --port 8080

# 导出图谱为 JSON 文件（可附带分析报告）
codeinsight export ./my_project -o graph.json --with-analysis

# AI 问答（需要配置 API 密钥）
codeinsight ask ./my_project -q "这个项目的架构是什么？"
```

也可以直接以模块方式运行：

```bash
python -m src.cli analyze ./my_project
python -m src.cli serve ./my_project --port 8080
python -m src.cli export ./my_project -o graph.json
python -m src.cli ask ./my_project -q "这个项目的架构是什么？"
```

---

### 📖 详细使用指南

#### 1. analyze — 代码分析

分析指定目录中的代码文件，输出结构化的分析报告摘要。

```bash
codeinsight analyze ./my_project

# 同时导出图谱 JSON 和分析报告
codeinsight analyze ./my_project -o graph.json -a report.json

# 限制最大解析文件数（默认 1000）
codeinsight analyze ./my_project --max-files 500
```

**输出示例：**

```
============================================================
  CodeInsight-Graph 代码分析报告
============================================================
  项目路径: /path/to/my_project
  文件数量: 42
  代码总行数: 3,856
  函数数量: 128
  类数量: 15
------------------------------------------------------------
  热点函数 (被调用最多):
    1. parse_file (被调用 12 次, 复杂度 3)
    2. build_graph (被调用 8 次, 复杂度 5)
    ...
============================================================
```

#### 2. serve — Web 可视化

启动内置 Web 服务器，在浏览器中进行交互式图谱探索。

```bash
# 基本用法（默认端口 8080，自动打开浏览器）
codeinsight serve ./my_project

# 自定义端口和监听地址
codeinsight serve ./my_project --host 0.0.0.0 --port 3000

# 不自动打开浏览器
codeinsight serve ./my_project --no-browser
```

**Web 界面功能：**

| 功能 | 说明 |
|------|------|
| 🔍 节点搜索 | 输入关键词实时搜索函数、类、模块 |
| 🔎 画布缩放 | 鼠标滚轮缩放，支持按钮控制 |
| ✋ 自由拖拽 | 拖拽节点调整布局 |
| 📋 详情面板 | 点击节点查看签名、文档、依赖关系 |
| 🏷️ 类型筛选 | 按模块/类/函数/接口等类型过滤显示 |

#### 3. export — 数据导出

将图谱数据导出为 JSON 文件，方便与其他工具集成。

```bash
# 仅导出图谱
codeinsight export ./my_project -o graph.json

# 同时导出分析报告
codeinsight export ./my_project -o graph.json --with-analysis
```

导出的 JSON 结构包含 `nodes`（节点列表）、`edges`（关系边列表）和 `statistics`（统计信息）。

#### 4. ask — AI 问答

基于图谱数据进行 AI 驱动的代码问答（可选功能，需要 `requests` 库和 API 密钥）。

```bash
# 单次问答
codeinsight ask ./my_project -q "这个项目的架构是什么？"

# 使用 Claude API
codeinsight ask ./my_project -q "哪些函数的复杂度最高？" --provider claude

# 交互式问答模式（不指定 -q 参数）
codeinsight ask ./my_project
```

**API 密钥配置方式：**

```bash
# 方式一：命令行参数
codeinsight ask ./my_project -q "..." --api-key sk-xxx

# 方式二：环境变量
export OPENAI_API_KEY="sk-xxx"        # OpenAI
export ANTHROPIC_API_KEY="sk-ant-xxx" # Claude
```

**自定义模型和 API 地址：**

```bash
# 使用自定义模型
codeinsight ask ./my_project -q "..." --model gpt-4

# 使用自定义 API 地址（兼容 OpenAI 格式的第三方服务）
codeinsight ask ./my_project -q "..." --base-url https://your-api.example.com/v1
```

#### 典型使用场景

**场景一：快速了解陌生项目**

```bash
# 一行命令启动可视化，直观了解项目结构
codeinsight serve ./open-source-project
```

**场景二：代码审查与重构**

```bash
# 导出分析报告，找出高复杂度函数
codeinsight analyze ./my_project -a report.json

# 在可视化界面中追踪调用链路
codeinsight serve ./my_project
```

**场景三：CI/CD 集成**

```bash
# 在 CI 中导出图谱数据，供后续分析使用
codeinsight export ./my_project -o graph.json --with-analysis
```

---

### 💡 设计思路与迭代规划

**设计哲学：**

- **轻量优先** — 核心功能零外部依赖，Python 标准库即可驱动全部能力
- **渐进增强** — AI 问答等高级功能作为可选模块，按需引入
- **可视化驱动** — 通过交互式图谱让代码结构"看得见"，降低理解成本

**未来规划：**

- [ ] 支持更多编程语言（C/C++、Ruby、PHP 等）
- [ ] 增加代码变更差异图谱（diff graph）
- [ ] 支持导入到 Neo4j / GraphDB 等图数据库
- [ ] 提供 VS Code 插件
- [ ] 增加代码度量趋势图（时间维度）
- [ ] 支持团队协作标注与评论

---

### 🤝 贡献指南

我们欢迎各种形式的贡献！无论是提交 Bug、提出功能建议，还是直接贡献代码。

**贡献流程：**

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature`
3. 提交更改：`git commit -m 'Add some feature'`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 Pull Request

**开发环境搭建：**

```bash
git clone https://github.com/gitstq/CodeInsight-Graph.git
cd CodeInsight-Graph
pip install -e .

# 运行测试
python -m pytest tests/
```

---

### 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源，可自由使用、修改和分发。

---

<a id="繁體中文"></a>

## 繁體中文

### 🎉 專案介紹

**CodeInsight-Graph** 是一款輕量級的程式碼知識圖譜視覺化互動引擎。它能自動解析你的程式碼倉庫，提取函式、類別、模組之間的呼叫關係與依賴鏈路，建構出完整的程式碼知識圖譜，並透過內建的 Web 視覺化介面進行互動式探索。

無論你是想快速了解一個陌生專案的架構全貌，還是深入追蹤某個函式的呼叫鏈路，CodeInsight-Graph 都能幫你一目了然。

> 💡 **核心理念**：零外部依賴、開箱即用、一行指令啟動視覺化。

---

### ✨ 核心特性

- 🌐 **多語言程式碼解析** — 支援 **Python、JavaScript、TypeScript、Go、Rust、Java** 六種主流程式語言，自動識別檔案類型並提取程式碼結構
- 🕸️ **知識圖譜建構** — 自動生成節點（函式/類別/模組/介面/結構體等）和關係邊（呼叫/依賴/繼承/實作），建構完整的程式碼關係圖譜
- 📊 **程式碼品質分析** — 內建**圈複雜度計算、熱點函式識別、依賴深度分析、程式碼行數統計**，幫你快速定位程式碼中的複雜度和風險點
- 🖥️ **內建 Web 視覺化** — 基於 **D3.js v7** 的力導向圖，支援**節點搜尋、畫布縮放、自由拖曳、詳情面板、類型篩選**，互動體驗絲滑流暢
- 🤖 **AI 問答整合** — 可選接入 **OpenAI / Claude API**，基於圖譜資料進行智慧程式碼問答，讓 AI 幫你解讀專案架構
- ⌨️ **全功能 CLI 工具** — 提供 `analyze`、`serve`、`export`、`ask` 四個子指令，涵蓋分析、視覺化、匯出、問答全流程
- 🪶 **零外部依賴** — 核心功能僅依賴 Python 標準庫，**無需安裝任何第三方套件**即可執行
- 📦 **JSON 序列化** — 圖譜資料可匯出為標準 JSON 格式，方便與其他工具整合或二次開發

---

### 🚀 快速開始

#### 環境需求

- **Python 3.8** 或更高版本
- 現代瀏覽器（用於 Web 視覺化）

#### 安裝

```bash
# 克隆專案
git clone https://github.com/gitstq/CodeInsight-Graph.git
cd CodeInsight-Graph

# 以開發模式安裝（註冊 codeinsight 指令）
pip install -e .
```

> 📌 也可以不安裝，直接使用 `python -m src.cli` 執行。

#### 啟動

```bash
# 分析程式碼目錄，輸出分析報告
codeinsight analyze ./my_project

# 啟動 Web 視覺化伺服器（自動開啟瀏覽器）
codeinsight serve ./my_project --port 8080

# 匯出圖譜為 JSON 檔案（可附帶分析報告）
codeinsight export ./my_project -o graph.json --with-analysis

# AI 問答（需要設定 API 金鑰）
codeinsight ask ./my_project -q "這個專案的架構是什麼？"
```

也可以直接以模組方式執行：

```bash
python -m src.cli analyze ./my_project
python -m src.cli serve ./my_project --port 8080
python -m src.cli export ./my_project -o graph.json
python -m src.cli ask ./my_project -q "這個專案的架構是什麼？"
```

---

### 📖 詳細使用指南

#### 1. analyze — 程式碼分析

分析指定目錄中的程式碼檔案，輸出結構化的分析報告摘要。

```bash
codeinsight analyze ./my_project

# 同時匯出圖譜 JSON 和分析報告
codeinsight analyze ./my_project -o graph.json -a report.json

# 限制最大解析檔案數（預設 1000）
codeinsight analyze ./my_project --max-files 500
```

**輸出範例：**

```
============================================================
  CodeInsight-Graph 程式碼分析報告
============================================================
  專案路徑: /path/to/my_project
  檔案數量: 42
  程式碼總行數: 3,856
  函式數量: 128
  類別數量: 15
------------------------------------------------------------
  熱點函式 (被呼叫最多):
    1. parse_file (被呼叫 12 次, 複雜度 3)
    2. build_graph (被呼叫 8 次, 複雜度 5)
    ...
============================================================
```

#### 2. serve — Web 視覺化

啟動內建 Web 伺服器，在瀏覽器中進行互動式圖譜探索。

```bash
# 基本用法（預設連接埠 8080，自動開啟瀏覽器）
codeinsight serve ./my_project

# 自訂連接埠和監聽位址
codeinsight serve ./my_project --host 0.0.0.0 --port 3000

# 不自動開啟瀏覽器
codeinsight serve ./my_project --no-browser
```

**Web 介面功能：**

| 功能 | 說明 |
|------|------|
| 🔍 節點搜尋 | 輸入關鍵字即時搜尋函式、類別、模組 |
| 🔎 畫布縮放 | 滑鼠滾輪縮放，支援按鈕控制 |
| ✋ 自由拖曳 | 拖曳節點調整佈局 |
| 📋 詳情面板 | 點擊節點查看簽章、文件、依賴關係 |
| 🏷️ 類型篩選 | 按模組/類別/函式/介面等類型過濾顯示 |

#### 3. export — 資料匯出

將圖譜資料匯出為 JSON 檔案，方便與其他工具整合。

```bash
# 僅匯出圖譜
codeinsight export ./my_project -o graph.json

# 同時匯出分析報告
codeinsight export ./my_project -o graph.json --with-analysis
```

匯出的 JSON 結構包含 `nodes`（節點列表）、`edges`（關係邊列表）和 `statistics`（統計資訊）。

#### 4. ask — AI 問答

基於圖譜資料進行 AI 驅動的程式碼問答（可選功能，需要 `requests` 函式庫和 API 金鑰）。

```bash
# 單次問答
codeinsight ask ./my_project -q "這個專案的架構是什麼？"

# 使用 Claude API
codeinsight ask ./my_project -q "哪些函式的複雜度最高？" --provider claude

# 互動式問答模式（不指定 -q 參數）
codeinsight ask ./my_project
```

**API 金鑰設定方式：**

```bash
# 方式一：指令列參數
codeinsight ask ./my_project -q "..." --api-key sk-xxx

# 方式二：環境變數
export OPENAI_API_KEY="sk-xxx"        # OpenAI
export ANTHROPIC_API_KEY="sk-ant-xxx" # Claude
```

**自訂模型和 API 位址：**

```bash
# 使用自訂模型
codeinsight ask ./my_project -q "..." --model gpt-4

# 使用自訂 API 位址（相容 OpenAI 格式的第三方服務）
codeinsight ask ./my_project -q "..." --base-url https://your-api.example.com/v1
```

#### 典型使用場景

**場景一：快速了解陌生專案**

```bash
# 一行指令啟動視覺化，直觀了解專案結構
codeinsight serve ./open-source-project
```

**場景二：程式碼審查與重構**

```bash
# 匯出分析報告，找出高複雜度函式
codeinsight analyze ./my_project -a report.json

# 在視覺化介面中追蹤呼叫鏈路
codeinsight serve ./my_project
```

**場景三：CI/CD 整合**

```bash
# 在 CI 中匯出圖譜資料，供後續分析使用
codeinsight export ./my_project -o graph.json --with-analysis
```

---

### 💡 設計思路與迭代規劃

**設計哲學：**

- **輕量優先** — 核心功能零外部依賴，Python 標準庫即可驅動全部能力
- **漸進增強** — AI 問答等進階功能作為可選模組，按需引入
- **視覺化驅動** — 透過互動式圖譜讓程式碼結構「看得見」，降低理解成本

**未來規劃：**

- [ ] 支援更多程式語言（C/C++、Ruby、PHP 等）
- [ ] 增加程式碼變更差異圖譜（diff graph）
- [ ] 支援匯入到 Neo4j / GraphDB 等圖資料庫
- [ ] 提供 VS Code 擴充套件
- [ ] 增加程式碼度量趨勢圖（時間維度）
- [ ] 支援團隊協作標註與評論

---

### 🤝 貢獻指南

我們歡迎各種形式的貢獻！無論是提交 Bug、提出功能建議，還是直接貢獻程式碼。

**貢獻流程：**

1. Fork 本倉庫
2. 建立特性分支：`git checkout -b feature/your-feature`
3. 提交變更：`git commit -m 'Add some feature'`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 Pull Request

**開發環境建置：**

```bash
git clone https://github.com/gitstq/CodeInsight-Graph.git
cd CodeInsight-Graph
pip install -e .

# 執行測試
python -m pytest tests/
```

---

### 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源，可自由使用、修改和分發。

---

<a id="english"></a>

## English

### 🎉 Introduction

**CodeInsight-Graph** is a lightweight code knowledge graph visualization and interactive engine. It automatically parses your codebase, extracts call relationships and dependency chains between functions, classes, and modules, builds a complete code knowledge graph, and provides an interactive exploration experience through its built-in Web visualization interface.

Whether you want to quickly grasp the architecture of an unfamiliar project or dive deep into the call chain of a specific function, CodeInsight-Graph gives you a clear picture at a glance.

> 💡 **Core Philosophy**: Zero external dependencies, ready to use out of the box, launch visualization with a single command.

---

### ✨ Key Features

- 🌐 **Multi-Language Parsing** — Supports **Python, JavaScript, TypeScript, Go, Rust, and Java**, with automatic file type detection and code structure extraction
- 🕸️ **Knowledge Graph Construction** — Automatically generates nodes (functions/classes/modules/interfaces/structs) and relationship edges (calls/dependencies/inheritance/implementation) to build a complete code relationship graph
- 📊 **Code Quality Analysis** — Built-in **cyclomatic complexity calculation, hot function detection, dependency depth analysis, and line-of-code statistics** to help you quickly identify complexity and risk areas
- 🖥️ **Built-in Web Visualization** — D3.js v7-powered force-directed graph with **node search, canvas zoom, free drag, detail panel, and type filtering** for a smooth interactive experience
- 🤖 **AI Q&A Integration** — Optional integration with **OpenAI / Claude API** for intelligent code Q&A based on graph data, letting AI help you interpret project architecture
- ⌨️ **Full-Featured CLI** — Four subcommands (`analyze`, `serve`, `export`, `ask`) covering the complete workflow of analysis, visualization, export, and Q&A
- 🪶 **Zero External Dependencies** — Core functionality relies solely on the Python standard library; **no third-party packages required**
- 📦 **JSON Serialization** — Graph data can be exported in standard JSON format for easy integration with other tools or custom development

---

### 🚀 Quick Start

#### Prerequisites

- **Python 3.8** or later
- A modern web browser (for Web visualization)

#### Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/CodeInsight-Graph.git
cd CodeInsight-Graph

# Install in development mode (registers the `codeinsight` command)
pip install -e .
```

> 📌 You can also skip installation and run directly with `python -m src.cli`.

#### Getting Started

```bash
# Analyze a code directory and output the analysis report
codeinsight analyze ./my_project

# Launch the Web visualization server (auto-opens browser)
codeinsight serve ./my_project --port 8080

# Export the graph as a JSON file (with optional analysis report)
codeinsight export ./my_project -o graph.json --with-analysis

# AI-powered Q&A (requires API key configuration)
codeinsight ask ./my_project -q "What is the architecture of this project?"
```

You can also run it as a Python module:

```bash
python -m src.cli analyze ./my_project
python -m src.cli serve ./my_project --port 8080
python -m src.cli export ./my_project -o graph.json
python -m src.cli ask ./my_project -q "What is the architecture of this project?"
```

---

### 📖 Detailed Usage Guide

#### 1. analyze — Code Analysis

Analyze code files in the specified directory and output a structured analysis report summary.

```bash
codeinsight analyze ./my_project

# Export graph JSON and analysis report simultaneously
codeinsight analyze ./my_project -o graph.json -a report.json

# Limit the maximum number of files to parse (default: 1000)
codeinsight analyze ./my_project --max-files 500
```

**Sample Output:**

```
============================================================
  CodeInsight-Graph Code Analysis Report
============================================================
  Project Path: /path/to/my_project
  Total Files: 42
  Total Lines of Code: 3,856
  Total Functions: 128
  Total Classes: 15
------------------------------------------------------------
  Hot Functions (most called):
    1. parse_file (called 12 times, complexity 3)
    2. build_graph (called 8 times, complexity 5)
    ...
============================================================
```

#### 2. serve — Web Visualization

Launch the built-in web server for interactive graph exploration in your browser.

```bash
# Basic usage (default port 8080, auto-opens browser)
codeinsight serve ./my_project

# Custom port and host
codeinsight serve ./my_project --host 0.0.0.0 --port 3000

# Do not auto-open browser
codeinsight serve ./my_project --no-browser
```

**Web Interface Features:**

| Feature | Description |
|---------|-------------|
| 🔍 Node Search | Real-time search for functions, classes, and modules by keyword |
| 🔎 Canvas Zoom | Mouse wheel zoom with button controls |
| ✋ Free Drag | Drag nodes to rearrange the layout |
| 📋 Detail Panel | Click a node to view its signature, docs, and dependencies |
| 🏷️ Type Filter | Filter display by module/class/function/interface type |

#### 3. export — Data Export

Export graph data as a JSON file for integration with other tools.

```bash
# Export graph only
codeinsight export ./my_project -o graph.json

# Export graph with analysis report
codeinsight export ./my_project -o graph.json --with-analysis
```

The exported JSON structure includes `nodes` (node list), `edges` (relationship edge list), and `statistics` (summary statistics).

#### 4. ask — AI Q&A

AI-powered code Q&A based on graph data (optional feature, requires the `requests` library and an API key).

```bash
# Single question
codeinsight ask ./my_project -q "What is the architecture of this project?"

# Use Claude API
codeinsight ask ./my_project -q "Which functions have the highest complexity?" --provider claude

# Interactive Q&A mode (omit the -q flag)
codeinsight ask ./my_project
```

**API Key Configuration:**

```bash
# Option 1: Command-line argument
codeinsight ask ./my_project -q "..." --api-key sk-xxx

# Option 2: Environment variables
export OPENAI_API_KEY="sk-xxx"        # OpenAI
export ANTHROPIC_API_KEY="sk-ant-xxx" # Claude
```

**Custom Model and API Endpoint:**

```bash
# Use a custom model
codeinsight ask ./my_project -q "..." --model gpt-4

# Use a custom API endpoint (OpenAI-compatible third-party services)
codeinsight ask ./my_project -q "..." --base-url https://your-api.example.com/v1
```

#### Common Use Cases

**Use Case 1: Quickly Understand an Unfamiliar Project**

```bash
# Launch visualization with a single command for an intuitive overview
codeinsight serve ./open-source-project
```

**Use Case 2: Code Review & Refactoring**

```bash
# Export the analysis report to identify high-complexity functions
codeinsight analyze ./my_project -a report.json

# Trace call chains in the visualization interface
codeinsight serve ./my_project
```

**Use Case 3: CI/CD Integration**

```bash
# Export graph data in CI pipelines for downstream analysis
codeinsight export ./my_project -o graph.json --with-analysis
```

---

### 💡 Design Philosophy & Roadmap

**Design Principles:**

- **Lightweight First** — Zero external dependencies for core functionality; the Python standard library powers everything
- **Progressive Enhancement** — Advanced features like AI Q&A are optional modules, enabled on demand
- **Visualization-Driven** — Interactive graphs make code structure "visible," reducing the cognitive overhead of understanding codebases

**Roadmap:**

- [ ] Support for more languages (C/C++, Ruby, PHP, etc.)
- [ ] Code change diff graph visualization
- [ ] Export to Neo4j / GraphDB and other graph databases
- [ ] VS Code extension
- [ ] Code metrics trend charts (time dimension)
- [ ] Team collaboration with annotations and comments

---

### 🤝 Contributing

We welcome contributions of all forms! Whether it's filing a bug report, suggesting a feature, or submitting code.

**How to Contribute:**

1. Fork this repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m 'Add some feature'`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request

**Development Setup:**

```bash
git clone https://github.com/gitstq/CodeInsight-Graph.git
cd CodeInsight-Graph
pip install -e .

# Run tests
python -m pytest tests/
```

---

### 📄 License

This project is licensed under the [MIT License](LICENSE). You are free to use, modify, and distribute it.

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq/CodeInsight-Graph">CodeInsight Team</a>
</p>

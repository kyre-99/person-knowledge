# Person-Knowledge 项目计划书

## 项目概述

基于 llm_wiki.md 的核心理念，构建一个 LLM 驱动的个人知识管理系统。

**核心思想**：让 Claude Code（通过 MCP tools）增量构建和维护持久化的 wiki，而不是每次查询都重新检索原始文档。知识会累积并持续更新。

**用户界面**：Obsidian 作为浏览和可视化界面。

## 架构设计

### 三层架构

```
wiki/                           ← Obsidian Vault（用户界面）
├── raw/                        # 原始资料层（不可变）
│   ├── articles/               # 网页文章（markdown）
│   ├── papers/                 # 论文（markdown）
│   ├── notes/                  # 个人笔记
│   ├── docs/                   # 技术文档
│   ├── images/                 # 图片（本地存储）
│   └── sources.json            # 资料元数据注册表
│
├── wiki/                       # Wiki层（Claude Code生成，Obsidian浏览）
│   ├── entities/               # 实体页面（人物、概念、组织、地点）
│   ├── topics/                 # 主题页面
│   ├── comparisons/            # 对比页面
│   ├── index.md                # 内容目录
│   └── log.md                  # 活动日志
│
└── .wiki/                      # 系统层（隐藏）
│   ├── config.json             # 用户配置
│   ├── schema.md               # Claude Code 指令规范
│   ├── cache/                  # SHA256缓存
│   ├── graph.json              # NetworkX 知识图谱
│   └── manifest.json           # Wiki统计信息
│
└── CLAUDE.md                   # Claude Code 配置
```

### Claude Code 模式

```
用户 ↔ Claude Code 对话 ↔ MCP tools ↔ 直接操作 wiki 文件
```

关键点：
- Claude Code 本身就是 LLM，不需要再调用外部 API
- 只需构建 MCP tools，让 Claude Code 有能力操作 wiki
- Claude Code 直接读取 raw/、分析内容、写入 wiki/
- 用户通过对话完成所有操作

## 来源处理

### 支持的来源类型

四种来源同等重要：
1. 网页文章
2. 论文（PDF）
3. 个人笔记
4. 技术文档

### 统一输出格式

所有来源最终都转换为统一格式存入 `raw/`：

```markdown
---
source_type: article | paper | note | docs
source_url: https://...
title: "..."
captured_at: 2026-04-08
tags: []
---

# 标题

内容...
```

### 网页抓取

- **工具**：Scrapling（自适应解析、处理网站结构变化）
- **辅助**：Obsidian Web Clipper（浏览器一键收集）

### PDF 解析

- **工具**：MinerU（专门针对学术论文优化）
- **策略**：保留原文 + 高质量提取公式、表格、图片

### 图片处理

- **策略**：全部下载到本地 `raw/images/`
- **原因**：URL 可能失效，本地图片让 LLM 可直接查看

## Wiki 页面结构

### 页面类型和命名

| 类型 | 目录 | 命名示例 |
|------|------|----------|
| 人物实体 | entities/ | `person--john-doe.md` |
| 概念实体 | entities/ | `concept--machine-learning.md` |
| 组织实体 | entities/ | `org--openai.md` |
| 主题 | topics/ | `topic--ai-research.md` |
| 对比 | comparisons/ | `comparison--ml-vs-dl.md` |

命名规则：用前缀区分类型，避免同名冲突。

### 页面内容格式

实体页面示例：

```markdown
---
type: entity
entity_type: person | concept | org | place
created: 2026-04-08
updated: 2026-04-08
sources: [src_001, src_002]
---

# John Doe

> Person · 2 sources · Updated 2026-04-08

## Summary

[LLM 生成的 2-3 句话摘要]

## Key Points

- [来自来源A的关键观点]
- [来自来源B的关键观点]

## Sources

- [[raw/articles/article-a]] - 关于什么
- [[raw/papers/paper-b]] - 另一个视角

## Related

- [[concept--machine-learning]] - 研究领域
- [[org--stanford]] - 所属机构

---
*See [[index]] for navigation*
```

关键设计：
- YAML frontmatter：供 Dataview 查询、便于程序解析
- Obsidian links (`[[...]]`)：形成交叉引用网络，Graph View 可可视化

### index.md 格式

```markdown
# Wiki Index

> Last updated: 2026-04-08 · 45 pages · 12 sources

## Entities

### People
- [[person--john-doe]] - AI researcher at Stanford

### Concepts
- [[concept--machine-learning]] - Core AI concept

## Topics
- [[topic--ai-research]] - 5 sources, 8 entities

## Sources
- [[raw/articles/article-a]] - 2026-04-08

---
*Auto-generated. Updated on every ingest.*
```

### log.md 格式

```markdown
# Wiki Log

## [2026-04-08] ingest | Article: AI Trends 2026

- Source: [[raw/articles/ai-trends-2026]]
- Created: [[concept--ai-trends]], [[person--alan-turing]]
- Updated: [[topic--ai-research]], [[index]]
- Added 5 cross-references

## [2026-04-05] lint | Health check

- Found: 2 orphan pages
- Recommendation: Create page for mentioned concept

---
*Append-only. Do not edit entries.*
```

统一前缀格式便于解析：`grep "^## \[" log.md | tail -5` 获取最近5条记录。

## 知识图谱

### Obsidian Graph View

- 自动显示所有 `[[link]]` 关系
- 可视化交叉引用网络
- 颜色分组、孤立节点一目了然

### NetworkX 图谱

存储位置：`.wiki/graph.json`

内容结构：
```json
{
  "nodes": [
    {"id": "person--john-doe", "type": "entity", "label": "John Doe", "sources": 2}
  ],
  "edges": [
    {"source": "person--john-doe", "target": "concept--machine-learning", "relation": "researches"}
  ]
}
```

图谱相关 MCP tools：
- `get_neighbors`：获取某节点的所有邻居
- `find_path`：查找两个节点间的路径
- `get_hub_nodes`：获取连接最多的节点
- `get_orphan_nodes`：获取孤立节点

## 缓存策略

基于 SHA256 的缓存，避免重复处理。

缓存结构（`.wiki/cache/`）：
```
.cache/
├── {sha256_hash}.json    # 提取结果缓存
```

缓存内容：
```json
{
  "source_path": "raw/articles/article-a.md",
  "source_hash": "abc123...",
  "extracted_at": "2026-04-08",
  "entities": ["John Doe", "Machine Learning"],
  "topics": ["AI Research"]
}
```

逻辑：
- 计算来源文件 SHA256
- hash 匹配 → 跳过处理
- hash 不匹配 → 重新处理，更新缓存

## Lint 健康检查

### 核心检查项（Phase 1）

| 检查项 | 说明 | 实现方式 |
|--------|------|----------|
| 孤立页面 | 无任何引用的页面 | graph.json 无入边节点 |
| 缺失页面 | 被引用但不存在 | 遍历所有 `[[link]]` 检查 |
| 断链 | 指向错误路径 | 检查链接路径有效性 |
| 空页面 | 只有 frontmatter | 检查页面内容 |

### 扩展检查项（Phase 2+）

- 过时信息标记
- 内容矛盾检测
- 缺失分类检查
- 冗余页面合并

## MCP Tools

### 基础工具（必需）

| 工具 | 功能 |
|------|------|
| `read_source` | 读取 raw/ 中的来源文件 |
| `read_page` | 读取 wiki/ 中的页面 |
| `write_page` | 创建/更新 wiki 页面 |
| `update_index` | 更新 index.md |
| `append_log` | 添加日志条目 |
| `list_sources` | 列出所有来源 |
| `list_pages` | 列出所有 wiki 页面 |

### 抓取工具（必需）

| 工具 | 功能 |
|------|------|
| `fetch_url` | 用 Scrapling 抓取网页 |
| `parse_pdf` | 用 MinerU 解析 PDF |

### 图谱工具（Phase 2）

| 工具 | 功能 |
|------|------|
| `get_neighbors` | 获取节点邻居 |
| `find_path` | 查找路径 |
| `get_hub_nodes` | 获取核心节点 |
| `get_orphan_nodes` | 获取孤立节点 |

## 技术栈

| 功能 | 工具 |
|------|------|
| 语言 | Python |
| 包管理 | uv |
| MCP Server | mcp (官方 Python SDK) |
| 网页抓取 | scrapling |
| PDF 解析 | mineru |
| 知识图谱 | networkx |
| CLI | click 或 typer |
| 缓存 | SHA256 + JSON |
| 存储 | 文件系统 + 可选 SQLite |

## 项目结构

```
person-knowledge/
├── pyproject.toml               # uv 配置
├── README.md
├── PLAN.md                      # 本计划书
│
├── person_knowledge/            # Python 包
│   ├── __init__.py
│   ├── cli.py                   # CLI 命令
│   ├── mcp_server.py            # MCP 服务器
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── storage.py           # 文件/图谱存储
│   │   ├── cache.py             # SHA256 缓存
│   │   └── obsidian.py          # Obsidian 格式处理
│   │
│   ├── fetch/
│   │   ├── __init__.py
│   │   ├── web.py               # Scrapling 网页抓取
│   │   └── pdf.py               # MinerU PDF 解析
│   │
│   ├── wiki/
│   │   ├── __init__.py
│   │   ├── page.py              # 页面生成/更新
│   │   ├── index.py             # index.md 管理
│   │   ├── log.py               # log.md 管理
│   │   └── graph.py             # NetworkX 图谱
│   │
│   ├── lint/
│   │   ├── __init__.py
│   │   └── validator.py         # 健康检查
│   │
│   ├── mcp/
│   │   ├── __init__.py
│   │   └── tools.py             # MCP 工具定义
│   │
│   └── templates/               # 页面模板
│       ├── entity.md.j2
│       ├── topic.md.j2
│       └── comparison.md.j2
│
└── tests/                       # 测试
    ├── __init__.py
    ├── test_fetch.py
    ├── test_wiki.py
    └── test_mcp.py
```

## 开发阶段

### Phase 1: CLI 基础

目标：建立基础结构，验证核心流程

| 功能 | CLI 命令 |
|------|----------|
| 初始化 | `wiki init --path ./mywiki` |
| 状态查看 | `wiki status` |
| 列出来源 | `wiki sources list` |
| 列出页面 | `wiki pages list` |
| 查看页面 | `wiki page show <name>` |
| 网页抓取 | `wiki fetch <url>` |
| PDF 解析 | `wiki parse-pdf <file>` |
| 添加来源 | `wiki add <file-or-url>` |

暂不实现：
- 自动实体提取（需要 Claude Code + MCP）
- 自动页面生成（需要 Claude Code + MCP）
- Lint 检查
- 图谱查询

### Phase 2: MCP + 自动提取

目标：集成 Claude Code，实现自动化

| 功能 | 说明 |
|------|------|
| MCP Server | 实现所有 MCP tools |
| CLAUDE.md | 配置 Claude Code 集成 |
| 自动提取 | Claude Code 读取来源、提取实体、生成页面 |

### Phase 3: Lint + 图谱查询

目标：完善维护和查询能力

| 功能 | 说明 |
|------|------|
| Lint 检查 | 健康检查 + 问题修复建议 |
| 图谱查询 | NetworkX 查询工具 |
| 高级搜索 | BM25 + 可选向量搜索 |

## 初始化命令详情

`wiki init --path ./mywiki` 创建的内容：

```
mywiki/
├── raw/
│   ├── articles/
│   ├── papers/
│   ├── notes/
│   ├── docs/
│   ├── images/
│   └── sources.json            # {"sources": []}
│
├── wiki/
│   ├── entities/
│   ├── topics/
│   ├── comparisons/
│   ├── index.md                # 初始模板
│   └── log.md                  # 初始模板
│
└── .wiki/
│   ├── config.json             # 默认配置
│   ├── schema.md               # Claude 指令模板
│   ├── cache/
│   ├── graph.json              # {"nodes": [], "edges": []}
│   └── manifest.json           # {"pages": 0, "sources": 0}
│
└── CLAUDE.md                   # Claude Code 配置
```

CLAUDE.md 内容：
```markdown
# Personal Knowledge Wiki

This wiki is maintained by Claude Code via MCP tools.

## Structure
- `raw/` - Immutable source documents
- `wiki/` - LLM-generated pages
- `.wiki/` - System configuration

## MCP Tools
Use `wiki_*` tools to operate on this wiki.

## Workflow
1. Ingest source → wiki pages created/updated
2. Query wiki → Claude reads pages and answers
3. Lint → Health check and fix issues
```

## Obsidian 配置建议

打开 wiki 目录作为 vault 后：

**Files & Links 设置**：
- Attachment folder path: `raw/images/`
- 新笔记默认位置: `wiki/` 根目录

**Hotkey 绑定**：
- "Download attachments for current file" → `Ctrl+Shift+D`

**推荐插件**：
- Web Clipper：浏览器一键收集
- Dataview：查询 frontmatter
- Marp：markdown 转 slides

## 参考项目

| 项目 | 可复用内容 |
|------|------------|
| graphify | SHA256 缓存、MCP server 模式、NetworkX 图谱、安全验证 |
| Scrapling | 网页抓取、自适应解析、HTML-to-markdown |
| deepxiv_sdk | CLI 模式、MCP tools 定义、配置管理 |

## 验证方法

Phase 1 验证：
```bash
# 初始化
wiki init --path ./test-wiki

# 抓取网页
wiki fetch https://example.com/article --output ./test-wiki/raw/articles/

# 解析 PDF
wiki parse-pdf ./paper.pdf --output ./test-wiki/raw/papers/

# 查看状态
wiki status --path ./test-wiki
```

Phase 2 验证：
```bash
# 启动 MCP server
wiki serve --path ./test-wiki

# 在 Claude Code 中对话
# "添加 https://example.com/article 到 wiki"
# 观察 Obsidian 中页面实时更新
```

---

*计划制定日期：2026-04-08*
*计划版本：v1.0*
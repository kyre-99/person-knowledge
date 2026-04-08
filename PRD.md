# PRD: Person-Knowledge 个人知识管理系统

## Problem Statement

知识工作者（研究者、开发者、学习者）在日常工作中会积累大量分散的知识资料：网页文章、学术论文、个人笔记、技术文档等。这些资料目前的管理方式存在以下问题：

1. **知识不累积**：使用 RAG 或文件上传方式时，每次查询都需要 LLM 重新检索和分析原始文档，知识无法沉淀，每次都是从零开始。

2. **维护负担重**：人工维护 wiki 或知识库需要大量时间做"书本工作"——更新交叉引用、保持摘要最新、标记矛盾信息、维护一致性。随着资料增多，维护成本增长快于价值增长，最终导致知识库被放弃。

3. **缺乏结构化**：原始资料散落在各处，没有统一的组织结构，难以发现资料之间的关联、发现知识缺口、追踪主题演变。

4. **检索效率低**：当资料量较大时，简单的关键词搜索或文件夹浏览效率低下，难以快速找到相关信息或发现跨资料的深层联系。

用户需要一个能自动构建和维护持久化知识库的系统，让知识随着资料增加不断累积和深化，而不是每次都重新发现。

## Solution

构建一个 LLM 驱动的个人知识管理系统，核心思想是：**让 Claude Code 通过 MCP tools 增量构建和维护持久化的 wiki**。

系统特点：

1. **知识累积**：每个来源被处理一次，实体、概念、关系被提取并持久化存储在 wiki 页面中。后续查询直接使用已有的结构化知识，而不是重新分析原始文档。

2. **自动维护**：Claude Code 作为 wiki 的维护者，自动更新交叉引用、标记矛盾、维护一致性。维护成本接近零。

3. **三层架构**：
   - **raw/（来源层）**：用户收集的原始资料，不可变
   - **wiki/（知识层）**：Claude Code 生成的结构化页面，使用 Obsidian link 格式
   - **.wiki/（系统层）**：配置、缓存、图谱

4. **Obsidian 集成**：用户用 Obsidian 打开 wiki 目录作为 vault，通过 Graph View 可视化知识网络，实时查看 Claude Code 的更新。

5. **MCP 集成**：通过 MCP tools 让 Claude Code 直接操作 wiki 文件，用户通过对话完成所有操作（添加资料、查询知识、健康检查）。

## User Stories

### 来源管理

1. As a knowledge worker, I want to initialize a new wiki directory with proper structure, so that I can start building my knowledge base from scratch.

2. As a knowledge worker, I want to fetch a web article by URL and save it to my raw sources, so that I can collect interesting articles I find online.

3. As a knowledge worker, I want to parse a PDF paper and convert it to markdown, so that academic papers become part of my searchable knowledge base.

4. As a knowledge worker, I want to add my personal notes to the wiki, so that my own thoughts and ideas integrate with external sources.

5. As a knowledge worker, I want to add technical documentation to the wiki, so that API docs and project documentation are organized alongside other knowledge.

6. As a knowledge worker, I want all images in sources to be downloaded locally, so that they remain accessible even when original URLs become invalid.

7. As a knowledge worker, I want sources to have consistent metadata format (YAML frontmatter), so that all sources are uniformly organized regardless of their original format.

8. As a knowledge worker, I want to list all sources I have collected, so that I can see what knowledge is available.

9. As a knowledge worker, I want to view details of a specific source, so that I can review its content and metadata.

10. As a knowledge worker, I want to use Obsidian Web Clipper to quickly collect web content, so that I can add sources without leaving my browser.

### Wiki 页面管理

11. As a knowledge worker, I want entity pages to be automatically created for people mentioned in sources, so that I can track who I've learned about.

12. As a knowledge worker, I want entity pages to be automatically created for concepts mentioned in sources, so that key ideas have dedicated pages with accumulated knowledge.

13. As a knowledge worker, I want entity pages to be automatically created for organizations mentioned in sources, so that I can track companies, institutions, and teams.

14. As a knowledge worker, I want topic pages to aggregate related entities and sources, so that I can see everything about a theme in one place.

15. As a knowledge worker, I want comparison pages to be generated when I ask comparative questions, so that differences and similarities are documented.

16. As a knowledge worker, I want wiki pages to use Obsidian link format (`[[page-name]]`), so that I can navigate in Obsidian and see the Graph View.

17. As a knowledge worker, I want each wiki page to have YAML frontmatter with metadata, so that Dataview plugin can query and display dynamic lists.

18. As a knowledge worker, I want entity pages to list all sources that mention that entity, so that I can trace back to original materials.

19. As a knowledge worker, I want entity pages to list related entities, so that I can discover connections and follow knowledge trails.

20. As a knowledge worker, I want page summaries to be concise (2-3 sentences), so that I can quickly understand what a page covers before diving deep.

21. As a knowledge worker, I want wiki pages to be updated when new sources mention existing entities, so that knowledge stays current as I add more materials.

22. As a knowledge worker, I want to list all wiki pages, so that I can browse the knowledge base structure.

23. As a knowledge worker, I want to view full content of any wiki page, so that I can read the accumulated knowledge about a topic.

### 知识图谱

24. As a knowledge worker, I want Obsidian Graph View to show all wiki connections, so that I can visually explore my knowledge network.

25. As a knowledge worker, I want the system to maintain a NetworkX knowledge graph, so that advanced graph queries are possible.

26. As a knowledge worker, I want to find all neighbors of an entity in the graph, so that I can see everything directly connected to a concept.

27. As a knowledge worker, I want to find the path between two concepts, so that I can understand how ideas relate through intermediate entities.

28. As a knowledge worker, I want to identify hub nodes (most connected entities), so that I can find core concepts in my knowledge base.

29. As a knowledge worker, I want to identify orphan nodes (isolated pages), so that I can find knowledge that needs more connections.

### 查询与回答

30. As a knowledge worker, I want to ask natural language questions about my knowledge base, so that I can get synthesized answers from accumulated knowledge.

31. As a knowledge worker, I want Claude Code to read relevant wiki pages when answering questions, so that answers are based on structured knowledge not raw sources.

32. As a knowledge worker, I want valuable query answers to be saved as new wiki pages, so that good analyses don't disappear into chat history.

33. As a knowledge worker, I want the index.md file to help navigate to relevant pages, so that queries start from an organized overview.

34. As a knowledge worker, I want to search wiki pages by keywords, so that I can quickly find relevant content.

### 健康检查 (Lint)

35. As a knowledge worker, I want to detect orphan pages that have no incoming links, so that I can connect isolated knowledge.

36. As a knowledge worker, I want to detect missing pages that are referenced but don't exist, so that I can fill knowledge gaps.

37. As a knowledge worker, I want to detect broken links that point to invalid paths, so that navigation works correctly.

38. As a knowledge worker, I want to detect empty pages with no content, so that all pages have useful knowledge.

39. As a knowledge worker, I want to run health checks periodically, so that my wiki stays well-maintained over time.

40. As a knowledge worker, I want lint to suggest fixes for detected issues, so that I can quickly resolve problems.

### Claude Code 集成

41. As a knowledge worker, I want to use MCP tools from Claude Code, so that I can operate the wiki through conversation.

42. As a knowledge worker, I want Claude Code to ingest new sources when I ask, so that adding knowledge is as simple as saying "add this URL".

43. As a knowledge worker, I want Claude Code to update wiki pages after ingesting sources, so that knowledge is immediately structured and connected.

44. As a knowledge worker, I want Claude Code to update index.md after changes, so that the catalog stays current.

45. As a knowledge worker, I want Claude Code to append to log.md for every action, so that I have a history of wiki evolution.

46. As a knowledge worker, I want to see wiki changes in Obsidian immediately after Claude Code updates, so that I can browse the results in real-time.

47. As a knowledge worker, I want CLAUDE.md to provide instructions for Claude Code, so that it knows how to maintain my wiki correctly.

### 缓存与性能

48. As a knowledge worker, I want sources to be cached by SHA256 hash, so that unchanged sources don't get reprocessed.

49. As a knowledge worker, I want extraction results to be cached, so that entity extraction doesn't repeat for the same content.

50. As a knowledge worker, I want to see cache status, so that I know whether processing was skipped or done fresh.

### CLI 使用

51. As a knowledge worker, I want a CLI to initialize and manage my wiki, so that I can use the system without Claude Code for batch operations.

52. As a knowledge worker, I want CLI commands to check wiki status, so that I can see statistics and health at a glance.

53. As a knowledge worker, I want CLI commands to fetch URLs and parse PDFs, so that I can prepare sources before Claude Code processes them.

54. As a knowledge worker, I want CLI commands to list and view content, so that I can explore the wiki from terminal.

55. As a knowledge worker, I want CLI commands to run lint checks, so that I can verify wiki health programmatically.

## Implementation Decisions

### 架构决策

1. **三层架构**：采用 raw/（来源层）、wiki/（知识层）、.wiki/（系统层）分离设计，确保来源不可变、知识可更新、系统配置独立。

2. **Claude Code 模式**：不调用外部 LLM API，Claude Code 本身作为 LLM，通过 MCP tools 直接操作 wiki 文件。

3. **Obsidian 作为界面**：wiki 目录直接作为 Obsidian vault，使用 Obsidian link 格式 (`[[page-name]]`)，支持 Graph View 可视化。

### 来源处理决策

4. **统一格式**：所有来源转换为 Markdown + YAML frontmatter，包括 source_type、source_url、title、captured_at、tags。

5. **四种来源同等重要**：网页文章、论文、个人笔记、技术文档，每种都有专门的处理流程。

6. **网页抓取工具**：使用 Scrapling 作为默认抓取工具，支持自适应解析、处理网站结构变化。

7. **PDF 解析工具**：使用 MinerU 解析学术论文，保留原文，高质量提取公式、表格、图片。

8. **图片本地化**：所有图片下载到 `raw/images/`，确保长期可访问，支持 LLM 直接查看。

### Wiki 页面决策

9. **页面类型**：entities/（人物、概念、组织）、topics/（主题聚合）、comparisons/（对比分析）。

10. **命名规则**：使用前缀区分类型，如 `person--john-doe.md`、`concept--machine-learning.md`，避免同名冲突。

11. **页面格式**：YAML frontmatter（type、entity_type、created、updated、sources）+ 固定内容结构（Summary、Key Points、Sources、Related）。

12. **index.md**：内容导向的目录，按类型分组，一行一链接，顶部显示统计信息。

13. **log.md**：时间导向的日志，统一前缀格式 `## [YYYY-MM-DD] action | title`，便于 grep 解析。

### 知识图谱决策

14. **双重图谱**：Obsidian Graph View（可视化）+ NetworkX graph.json（程序查询）。

15. **图谱内容**：nodes（id、type、label、sources）+ edges（source、target、relation）。

16. **图谱工具**：get_neighbors、find_path、get_hub_nodes、get_orphan_nodes。

### 缓存决策

17. **SHA256 缓存**：基于文件内容 hash，避免重复处理。

18. **缓存内容**：source_path、source_hash、extracted_at、entities、topics。

### MCP Tools 决策

19. **基础工具**：read_source、read_page、write_page、update_index、append_log、list_sources、list_pages。

20. **抓取工具**：fetch_url（Scrapling）、parse_pdf（MinerU）。

21. **图谱工具**：get_neighbors、find_path、get_hub_nodes、get_orphan_nodes。

### Lint 决策

22. **核心检查**：孤立页面、缺失页面、断链、空页面。

23. **实现方式**：graph.json 分析、遍历所有 `[[link]]`、检查页面内容。

### 技术栈决策

24. **语言**：Python

25. **包管理**：uv

26. **MCP SDK**：官方 mcp Python SDK

27. **网页抓取**：scrapling

28. **PDF 解析**：mineru

29. **知识图谱**：networkx

30. **CLI**：click 或 typer

31. **缓存**：SHA256 + JSON 文件

### 开发阶段决策

32. **Phase 1**：CLI 基础（init、抓取、解析、基础命令），不包含自动提取。

33. **Phase 2**：MCP Server + 自动提取（Claude Code 集成）。

34. **Phase 3**：Lint + 图谱查询 + 高级搜索。

## Testing Decisions

### 测试原则

1. **只测试外部行为**：测试模块的公开接口和输出，不测试内部实现细节。

2. **独立测试**：每个测试不依赖其他测试的状态，测试之间可任意顺序执行。

3. **可重复**：测试结果稳定，相同输入产生相同输出。

4. **边界覆盖**：测试正常情况、边界情况、错误情况。

### 需测试模块

| 模块 | 测试类型 | 重点 |
|------|----------|------|
| `core/storage.py` | 单元测试 | 目录创建、文件读写、路径验证 |
| `core/cache.py` | 单元测试 | SHA256 计算、缓存读写、hash匹配逻辑 |
| `core/obsidian.py` | 单元测试 | link 格式生成、link 解析、页面模板渲染 |
| `fetch/web.py` | 单元+集成测试 | URL验证、抓取成功/失败、markdown转换 |
| `fetch/pdf.py` | 单元+集成测试 | PDF解析、内容提取、错误处理 |
| `wiki/page.py` | 单元测试 | 页面创建、frontmatter解析、页面更新 |
| `wiki/index.py` | 单元测试 | index生成、分类分组、统计计算 |
| `wiki/log.py` | 单元测试 | 日志条目格式、追加操作 |
| `wiki/graph.py` | 单元测试 | 图构建、节点添加、边添加、查询函数 |
| `lint/validator.py` | 单元测试 | 孤立检测、缺失检测、断链检测、空页面检测 |
| `mcp/tools.py` | 集成测试 | 工具调用、输入验证、输出格式 |

### 测试参考

参考项目中类似测试：

- **graphify/tests/**：图谱构建测试、缓存测试、MCP server 测试模式
- **Scrapling/tests/**：网页抓取测试、解析测试
- **deepxiv_sdk/tests/**：CLI 测试、API client 测试

### 测试文件结构

```
tests/
├── __init__.py
├── conftest.py              # 共享 fixtures（wiki_dir、mock_scrapling）
├── test_core_storage.py    # storage 模块测试
├── test_core_cache.py      # cache 模块测试
├── test_core_obsidian.py   # obsidian 格式测试
├── test_fetch_web.py       # 网页抓取测试
├── test_fetch_pdf.py       # PDF 解析测试
├── test_wiki_page.py       # 页面管理测试
├── test_wiki_index.py      # index 测试
├── test_wiki_log.py        # log 测试
├── test_wiki_graph.py      # 图谱测试
├── test_lint_validator.py  # lint 测试
├── test_mcp_tools.py       # MCP 工具测试
└── test_cli.py             # CLI 集成测试
```

## Out of Scope

以下内容不在本 PRD 范围内：

1. **向量搜索**：Phase 3 可选，BM25+向量混合搜索不在 Phase 1/2 范围。

2. **内容矛盾检测**：Phase 2+ 扩展功能，不在核心范围。

3. **过时信息标记**：Phase 2+ 扩展功能。

4. **冗余页面合并**：Phase 2+ 扩展功能。

5. **多用户协作**：当前为个人知识管理，不涉及多用户权限、协作编辑。

6. **云端同步**：当前为本地文件系统，不涉及云端存储、同步。

7. **移动端支持**：当前为 CLI + Obsidian 桌面，不涉及移动应用。

8. **实时通知**：不涉及 wiki 更新的实时推送通知。

9. **API Server**：不提供 REST API，只通过 MCP tools 操作。

10. **浏览器扩展**：依赖 Obsidian Web Clipper，不自研浏览器扩展。

11. **视频/音频处理**：不支持视频、音频文件的处理和转录。

12. **邮件/聊天导入**：不支持邮件、聊天记录的批量导入。

## Further Notes

### 与 Obsidian 配合使用

用户应：
1. 用 Obsidian 打开 wiki 目录作为 vault
2. 配置 Attachment folder path 为 `raw/images/`
3. 绑定 "Download attachments" 快捷键
4. 安装 Dataview 插件用于动态查询
5. 使用 Graph View 查看知识网络

### 与 Claude Code 配合使用

用户应：
1. 在 wiki 根目录放置 CLAUDE.md
2. 配置 MCP server 连接
3. 通过对话操作 wiki："添加这个URL"、"查询X和Y的关系"、"检查wiki健康"

### 参考项目

- **graphify**：SHA256 缓存实现、MCP server 模式、NetworkX 图谱操作
- **Scrapling**：网页抓取、自适应解析、HTML-to-markdown
- **deepxiv_sdk**：CLI 模式、MCP tools 定义、配置管理

### 验证方法

Phase 1 CLI 验证：
```bash
wiki init --path ./test-wiki
wiki fetch https://example.com/article --output ./test-wiki/raw/articles/
wiki status --path ./test-wiki
```

Phase 2 MCP 验证：
```bash
wiki serve --path ./test-wiki
# 在 Claude Code 中对话，观察 Obsidian 实时更新
```
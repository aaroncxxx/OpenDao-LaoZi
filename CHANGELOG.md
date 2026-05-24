# 版本日志

## v1.1.0 (2026-05-24)

### 修复

- **`scripts/laozi_agent.py` 模型配置与文档不一致** — 原代码实际使用 OpenAI 模型（`text-embedding-3-large` + `gpt-4o`），但 SKILL.md 描述的是"全免费方案"。现明确分为两个入口，各自文档独立
- **`requirements.txt` 缺失依赖** — 补充 `langchain-openai>=0.3.0`（OpenAI 版所需），并标注各依赖归属哪个版本
- **`app.py` 的 `compare_versions` filter 过于严格** — 原代码同时按 `type` + `version` + `chapter` 三个字段 filter，容易查不到结果。现改为只 filter `type` + `version`，与 `scripts/laozi_agent.py` 保持一致
- **`compare_versions` 两处实现不一致** — 版本名称和 filter 条件统一

### 新增

- `scripts/__init__.py` — 确保 `from scripts.laozi_agent import ...` 正常工作
- `README.md` — 项目说明文档
- `CHANGELOG.md` — 版本日志（本文件）

### 改进

- SKILL.md 重写，增加"两套方案"对比表，两个入口的启动命令和配置项分开说明
- requirements.txt 加入注释，标注哪些依赖属于哪个版本

## v1.0.0 (2026-05-22)

### 初始发布

- 基于 LangChain + Chroma 的 RAG 问答系统
- 以老子身份回答《道德经》和道家思想问题
- 支持多版本原文对比（帛书甲本、王弼本等）
- 思想主题导航（道论、德论、无为而治等）
- Gradio Web 界面 + 命令行交互
- 全免费方案：BGE-base-zh embedding + Qwen2.5-72B LLM

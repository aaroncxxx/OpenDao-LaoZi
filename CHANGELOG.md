# Changelog

## [0.2.0] - 2026-05-24

### 重大变更

- **切换为全免费方案，无需任何 API Key**
- Embedding: OpenAI text-embedding-3-large → **BAAI/bge-base-zh-v1.5**（本地加载，中文优化）
- LLM: GPT-4o → **Qwen/Qwen2.5-72B-Instruct**（HuggingFace 免费推理 API）
- 移除 `langchain-openai` 依赖，新增 `sentence-transformers` + `huggingface_hub`

### 新增

- **Gradio Web 界面** (`app.py`)
  - 💬 问道老子：聊天问答界面，支持示例问题
  - 📖 版本对比：按章节号对比帛书甲本与王弼本原文
  - 🧭 主题导航：道论、德论、无为而治等8个主题
- **`requirements.txt`** — 完整依赖清单
- 首次启动自动构建向量库（无需手动操作）
- GitLab Spaces 一键部署

### 知识库

- 帛书甲本 81 章 ✅
- 王弼本 81 章 ✅

### 发布平台

- GitLab Spaces ✅
- ClawHub ✅
- HuggingFace (hf-mirror.com) ✅

## [0.1.0] - 2026-05-24

### 新增

- 初始版本发布
- 核心问答功能 `laozi_skill()`
- 多版本对比 `compare_versions()`
- 思想主题导航 `get_topics()` / `get_topic_content()`
- 对话记忆 + MMR 检索
- 知识库源文档：帛书甲本 + 王弼本各 81 章

### 待完成

- [ ] 帛书乙本入库
- [ ] 郭店楚简本入库
- [ ] 傅奕本、河上公注本入库
- [ ] 《黄帝四经》全文入库
- [ ] 《老子古今》研究内容入库
- [ ] 幻觉检测与修正机制
- [ ] 流式输出优化

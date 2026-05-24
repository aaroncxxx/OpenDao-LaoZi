# 老子智能体 SKILL

基于 LangChain + Chroma 向量数据库的 RAG 问答系统，以春秋时期思想家老子（李耳）的身份回答关于《道德经》和道家思想的问题。

**全免费方案 · 无需 API Key · 启动即跑**

## 功能

- **💬 问道老子** — 以老子身份回答，引用《道德经》原文，返回来源
- **📖 版本对比** — 对比同一章节的多版本原文（帛书甲本、王弼本等）
- **🧭 主题导航** — 按思想主题检索（道论、德论、无为而治等）
- **对话记忆** — 支持多轮对话，保持上下文

## 技术栈

| 组件 | 选型 | 说明 |
|------|------|------|
| Embedding | BAAI/bge-base-zh-v1.5 | 中文优化，本地加载，免费 |
| LLM | Qwen/Qwen2.5-72B-Instruct | HuggingFace 免费推理 API |
| 向量库 | Chroma | 轻量级，嵌入式 |
| 框架 | LangChain | RAG 管线 |
| 前端 | Gradio | Web 聊天界面 |

**无需任何 API Key，启动即用。**

## 快速开始

### 本地运行

```bash
pip install -r requirements.txt
python app.py
```

浏览器打开 `http://localhost:7860`

### GitLab Spaces

直接部署，自动启动。首次运行会自动构建向量库（约2-3分钟）。

### 安装为 OpenClaw Skill

```bash
clawhub install laozi-agent
```

## 目录结构

```
.
├── app.py                          # Gradio Web 入口
├── requirements.txt                # Python 依赖
├── SKILL.md                        # OpenClaw skill 主文档
├── README.md                       # 本文件
├── CHANGELOG.md                    # 版本说明
├── laozi-agent/
│   ├── laozi_source_docs/          # 知识库源文档
│   │   ├── 帛书甲本/               # 马王堆帛书甲本 81 章
│   │   └── 王弼本/                 # 王弼传世本 81 章
│   ├── scripts/
│   │   ├── laozi_agent.py          # 核心代码
│   │   ├── setup_knowledge_base.py # 向量库构建
│   │   └── build_kb.py             # 原始文本拆分
│   └── references/
│       └── knowledge_base_booklist.md
└── CHANGELOG.md
```

## 环境变量（可选）

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `LAOZI_EMBEDDING_MODEL` | `BAAI/bge-base-zh-v1.5` | Embedding 模型 |
| `LAOZI_LLM_MODEL` | `Qwen/Qwen2.5-72B-Instruct` | LLM 模型 |
| `LAOZI_TEMPERATURE` | `0.3` | 温度参数 |
| `LAOZI_PERSIST_DIR` | `./laozi_knowledge_base` | 向量库目录 |
| `HF_TOKEN` | (空) | HuggingFace Token（可选，提高速率） |

## 知识库

### 已入库

- **帛书甲本** — 马王堆汉墓帛书甲本，约公元前 180 年，81 章全文
- **王弼本** — 三国魏王弼注本，流传最广的传世本，81 章全文

### 待补充

- 帛书乙本、郭店楚简本、傅奕本、河上公注本
- 《黄帝四经》、《老子古今》

将 `.txt` 文件放入 `laozi-agent/laozi_source_docs/` 后重启即可自动更新。

## 发布平台

| 平台 | 地址 |
|------|------|
| GitLab Spaces | https://gitlab.scnet.cn:9002/space/aaroncxxx/opendao |
| ClawHub | `clawhub install laozi-agent` |
| HuggingFace | https://hf-mirror.com/datasets/aaroncxxx/OpenDao-LaoZiAgent |

## License

MIT License。《道德经》原文为公共领域古籍。

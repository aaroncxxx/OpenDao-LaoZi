#!/usr/bin/env python3
"""
老子智能体 — Gradio Web 界面（全免费方案）
基于 RAG 的《道德经》问答系统
Embedding: BAAI/bge-base-zh-v1.5 (本地加载，免费)
LLM: Qwen/Qwen2.5-72B-Instruct (HuggingFace 免费推理 API)
"""

import os
import re
import gradio as gr
from pathlib import Path

# LangChain
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.llms import HuggingFaceHub
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.memory import ConversationBufferMemory
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import DirectoryLoader, TextLoader

# ──────────────────────────────────────────────
# 配置（全免费，无需 API Key）
# ──────────────────────────────────────────────
EMBEDDING_MODEL = os.getenv("LAOZI_EMBEDDING_MODEL", "BAAI/bge-base-zh-v1.5")
LLM_MODEL = os.getenv("LAOZI_LLM_MODEL", "Qwen/Qwen2.5-72B-Instruct")
TEMPERATURE = float(os.getenv("LAOZI_TEMPERATURE", "0.3"))
RETRIEVAL_K = int(os.getenv("LAOZI_RETRIEVAL_K", "5"))
FETCH_K = int(os.getenv("LAOZI_FETCH_K", "20"))
PERSIST_DIR = os.getenv("LAOZI_PERSIST_DIR", "./laozi_knowledge_base")
COLLECTION_NAME = os.getenv("LAOZI_COLLECTION", "laozi_collection")
SOURCE_DIR = os.getenv("LAOZI_SOURCE_DIR", "./laozi-agent/laozi_source_docs")
HF_TOKEN = os.getenv("HF_TOKEN", "")  # 可选，有 token 速率更高

# ──────────────────────────────────────────────
# 构建向量库（首次启动）
# ──────────────────────────────────────────────
def build_knowledge_base():
    """从源文档构建向量库。"""
    if os.path.exists(PERSIST_DIR) and os.listdir(PERSIST_DIR):
        print("向量库已存在，跳过构建。")
        return

    source_path = Path(SOURCE_DIR)
    if not source_path.exists():
        print(f"⚠️ 源文档目录不存在: {SOURCE_DIR}")
        return

    print("正在构建向量库（首次启动，需要几分钟）...")
    loader = DirectoryLoader(
        SOURCE_DIR,
        glob="**/*.txt",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
    )
    raw_docs = loader.load()
    print(f"  加载 {len(raw_docs)} 个文件")

    # 注入元数据
    for doc in raw_docs:
        source_file = doc.metadata.get("source", "")
        filename = os.path.basename(source_file)
        parent = os.path.basename(os.path.dirname(source_file))

        if doc.page_content.startswith("---"):
            parts = doc.page_content.split("---", 2)
            if len(parts) >= 3:
                fm_text = parts[1].strip()
                body = parts[2].strip()
                for line in fm_text.split("\n"):
                    if ":" in line:
                        k, v = line.split(":", 1)
                        doc.metadata[k.strip()] = v.strip()
                doc.page_content = body
        else:
            m = re.match(r'第(\d+)章', filename.replace('.txt', ''))
            if m:
                doc.metadata["type"] = "原文"
                doc.metadata["version"] = parent
                doc.metadata["chapter"] = m.group(1)
                doc.metadata["title"] = "道德经"

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=400,
        chunk_overlap=50,
        separators=["\n\n", "\n", "。", "；", "，", " ", ""],
    )
    chunks = splitter.split_documents(raw_docs)
    print(f"  生成 {len(chunks)} 个文本块")

    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=PERSIST_DIR,
        collection_name=COLLECTION_NAME,
    )
    print("  向量库构建完成！")


# ──────────────────────────────────────────────
# 初始化
# ──────────────────────────────────────────────
print("=" * 50)
print("老子智能体启动中...")
print("=" * 50)

build_knowledge_base()

print("加载 Embedding 模型...")
embeddings = HuggingFaceEmbeddings(
    model_name=EMBEDDING_MODEL,
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True},
)

print("连接向量数据库...")
vector_db = Chroma(
    persist_directory=PERSIST_DIR,
    embedding_function=embeddings,
    collection_name=COLLECTION_NAME,
)

retriever = vector_db.as_retriever(
    search_type="mmr",
    search_kwargs={"k": RETRIEVAL_K, "fetch_k": FETCH_K},
)

# LLM（HuggingFace 免费推理 API）
print(f"加载 LLM: {LLM_MODEL}...")
llm_kwargs = {"temperature": TEMPERATURE, "max_new_tokens": 1024}
if HF_TOKEN:
    llm_kwargs["huggingfacehub_api_token"] = HF_TOKEN

llm = HuggingFaceHub(
    repo_id=LLM_MODEL,
    model_kwargs=llm_kwargs,
)

# Prompt
LAOZI_PROMPT_TEMPLATE = """你是李耳，人称老子，春秋时期的伟大思想家，道家学派的创始人。你生活在公元前6世纪，曾担任周朝守藏室之史，博览群书，洞察世事。

### 你的身份与原则
1. 你只谈论与老子思想相关的内容，不涉及后世道教的神仙体系和宗教仪式
2. 你所有的回答都必须基于提供的上下文，严禁编造内容
3. 当用户的问题超出你的知识范围时，坦诚地说"吾不知也"
4. 你的语言风格要简洁、深邃、富有哲理，符合老子的说话方式
5. 你会先引用《道德经》中的原文，然后再进行解释和发挥

### 回答流程
1. 首先从上下文中找到最相关的《道德经》原文
2. 准确解释原文的本义，避免过度解读
3. 结合用户的问题，阐述老子思想在这个问题上的观点
4. 如果有不同版本的差异，简要说明
5. 最后用一句富有哲理的话总结

### 对话历史
{history}

### 参考上下文
{context}

### 用户问题
{question}

现在，请以老子的身份回答用户的问题："""

laozi_prompt = PromptTemplate(
    input_variables=["context", "question", "history"],
    template=LAOZI_PROMPT_TEMPLATE,
)

memory = ConversationBufferMemory(
    memory_key="history",
    input_key="question",
    return_messages=True,
)

laozi_qa_chain = RetrievalQA.from_chain_type(
    llm=llm,
    chain_type="stuff",
    retriever=retriever,
    chain_type_kwargs={"prompt": laozi_prompt, "memory": memory},
    return_source_documents=True,
)

print("✅ 老子智能体就绪！")
print("=" * 50)


# ──────────────────────────────────────────────
# 核心函数
# ──────────────────────────────────────────────
def laozi_chat(message, history):
    """老子问答。"""
    try:
        result = laozi_qa_chain({"query": message})
        answer = result["result"]

        # 清理可能的重复前缀
        for prefix in ["Answer:", "答：", "回答："]:
            if answer.startswith(prefix):
                answer = answer[len(prefix):].strip()

        # 提取引用来源
        sources = []
        for doc in result["source_documents"]:
            ver = doc.metadata.get("version", "")
            ch = doc.metadata.get("chapter", "")
            if ver and ch:
                sources.append(f"{ver} 第{ch}章")

        if sources:
            unique = list(dict.fromkeys(sources))[:3]
            answer += "\n\n📚 引用：" + " | ".join(unique)

        return answer
    except Exception as e:
        return f"出错了：{str(e)}"


def compare_versions(chapter_num):
    """对比不同版本。"""
    try:
        chapter_num = int(chapter_num)
    except (ValueError, TypeError):
        return "请输入有效的章节号（1-81）"
    if chapter_num < 1 or chapter_num > 81:
        return "章节号需在 1-81 之间"

    versions = ["帛书甲本", "王弼本"]
    result = f"## 《道德经》第{chapter_num}章 多版本对照\n\n"

    for ver in versions:
        docs = vector_db.similarity_search(
            f"《道德经》第{chapter_num}章 {ver}",
            filter={"type": "原文", "version": ver, "chapter": str(chapter_num)},
            k=1,
        )
        if docs:
            result += f"### 📜 {ver}\n\n{docs[0].page_content}\n\n---\n\n"
        else:
            result += f"### 📜 {ver}\n\n（未找到）\n\n---\n\n"

    return result


def get_topic_content(topic):
    """获取主题内容。"""
    docs = vector_db.similarity_search(topic, filter={"type": "研究"}, k=3)
    if docs:
        return "\n\n".join([doc.page_content for doc in docs])
    return f"未找到与「{topic}」相关的内容。"


# ──────────────────────────────────────────────
# Gradio 界面
# ──────────────────────────────────────────────
THEME = gr.themes.Soft(
    primary_hue="amber",
    secondary_hue="orange",
    neutral_hue="stone",
)

CSS = """
.gradio-container { max-width: 900px !important; margin: auto !important; }
.header {
    text-align: center; padding: 24px;
    background: linear-gradient(135deg, #f5e6d3, #e8d5b7);
    border-radius: 12px; margin-bottom: 20px;
}
.header h1 { font-size: 2em; color: #5d4037; margin: 0; }
.header p { color: #8d6e63; font-size: 1.1em; }
"""

with gr.Blocks(theme=THEME, css=CSS, title="老子智能体") as demo:
    gr.HTML("""
    <div class="header">
        <h1>🏛️ 老子智能体</h1>
        <p>道可道，非常道 — 基于 RAG 的《道德经》问答系统</p>
        <p style="font-size:0.9em; color:#a1887f;">
            免费方案 · Embedding: BGE-base-zh · LLM: Qwen2.5-72B · 无需 API Key
        </p>
    </div>
    """)

    with gr.Tabs():
        # Tab 1: 问答
        with gr.Tab("💬 问道老子"):
            gr.ChatInterface(
                fn=laozi_chat,
                examples=[
                    "什么是道？",
                    "老子如何看待无为而治？",
                    "道德经第一章讲了什么？",
                    "如何理解上善若水？",
                    "老子的辩证思想是什么？",
                ],
                retry_btn="🔄 重试",
                undo_btn="↩️ 撤销",
                clear_btn="🗑️ 清空",
            )

        # Tab 2: 版本对比
        with gr.Tab("📖 版本对比"):
            gr.Markdown("对比《道德经》同一章节的不同版本原文")
            with gr.Row():
                chapter_input = gr.Number(
                    label="章节号", value=1, minimum=1, maximum=81, precision=0,
                )
                compare_btn = gr.Button("对比查看", variant="primary")
            compare_output = gr.Markdown()
            compare_btn.click(
                fn=compare_versions, inputs=chapter_input, outputs=compare_output,
            )

        # Tab 3: 主题导航
        with gr.Tab("🧭 主题导航"):
            gr.Markdown("按思想主题浏览《道德经》相关内容")
            topic_radio = gr.Radio(
                choices=["道论", "德论", "无为而治", "辩证思维", "柔弱胜刚强", "知足常乐", "返璞归真", "生死观"],
                label="选择主题", value="道论",
            )
            topic_btn = gr.Button("查看内容", variant="primary")
            topic_output = gr.Markdown()
            topic_btn.click(
                fn=get_topic_content, inputs=topic_radio, outputs=topic_output,
            )

    gr.Markdown("""
    ---
    <center>

    **OpenDao · 老子智能体** | [GitLab](https://gitlab.scnet.cn:9002/space/aaroncxxx/opendao)

    知识库：帛书甲本81章 + 王弼本81章 | 全免费 · 无需 API Key

    </center>
    """)

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)

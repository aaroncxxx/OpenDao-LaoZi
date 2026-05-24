#!/usr/bin/env python3
"""
老子智能体 — Gradio Web 界面
基于 RAG 的《道德经》问答系统
"""

import os
import re
import gradio as gr
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.memory import ConversationBufferMemory
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from pathlib import Path

# ──────────────────────────────────────────────
# 配置
# ──────────────────────────────────────────────
EMBEDDING_MODEL = os.getenv("LAOZI_EMBEDDING_MODEL", "text-embedding-3-large")
LLM_MODEL = os.getenv("LAOZI_LLM_MODEL", "gpt-4o")
TEMPERATURE = float(os.getenv("LAOZI_TEMPERATURE", "0.1"))
RETRIEVAL_K = int(os.getenv("LAOZI_RETRIEVAL_K", "5"))
FETCH_K = int(os.getenv("LAOZI_FETCH_K", "20"))
PERSIST_DIR = os.getenv("LAOZI_PERSIST_DIR", "./laozi_knowledge_base")
COLLECTION_NAME = os.getenv("LAOZI_COLLECTION", "laozi_collection")
SOURCE_DIR = os.getenv("LAOZI_SOURCE_DIR", "./laozi-agent/laozi_source_docs")

# ──────────────────────────────────────────────
# 中文数字映射
# ──────────────────────────────────────────────
CN_NUM_MAP = {
    '一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10,
    '十一':11,'十二':12,'十三':13,'十四':14,'十五':15,'十六':16,'十七':17,'十八':18,'十九':19,'二十':20,
    '二十一':21,'二十二':22,'二十三':23,'二十四':24,'二十五':25,'二十六':26,'二十七':27,'二十八':28,'二十九':29,'三十':30,
    '三十一':31,'三十二':32,'三十三':33,'三十四':34,'三十五':35,'三十六':36,'三十七':37,'三十八':38,'三十九':39,'四十':40,
    '四十一':41,'四十二':42,'四十三':43,'四十四':44,'四十五':45,'四十六':46,'四十七':47,'四十八':48,'四十九':49,'五十':50,
    '五十一':51,'五十二':52,'五十三':53,'五十四':54,'五十五':55,'五十六':56,'五十七':57,'五十八':58,'五十九':59,'六十':60,
    '六十一':61,'六十二':62,'六十三':63,'六十四':64,'六十五':65,'六十六':66,'六十七':67,'六十八':68,'六十九':69,'七十':70,
    '七十一':71,'七十二':72,'七十三':73,'七十四':74,'七十五':75,'七十六':76,'七十七':77,'七十八':78,'七十九':79,'八十':80,
    '八十一':81,
}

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
        print(f"源文档目录不存在: {SOURCE_DIR}")
        return

    print(f"正在构建向量库...")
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

        # 从 frontmatter 解析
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
            # 从目录名推断
            m = re.match(r'第(\d+)章', filename.replace('.txt',''))
            if m:
                doc.metadata["type"] = "原文"
                doc.metadata["version"] = parent
                doc.metadata["chapter"] = m.group(1)
                doc.metadata["title"] = "道德经"

    # 分块
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=400,
        chunk_overlap=50,
        separators=["\n\n", "\n", "。", "；", "，", " ", ""],
    )
    chunks = splitter.split_documents(raw_docs)
    print(f"  生成 {len(chunks)} 个文本块")

    # 构建向量库
    embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL)
    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=PERSIST_DIR,
        collection_name=COLLECTION_NAME,
    )
    print(f"  向量库构建完成: {PERSIST_DIR}")


# ──────────────────────────────────────────────
# 初始化
# ──────────────────────────────────────────────
build_knowledge_base()

embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL)
vector_db = Chroma(
    persist_directory=PERSIST_DIR,
    embedding_function=embeddings,
    collection_name=COLLECTION_NAME,
)

retriever = vector_db.as_retriever(
    search_type="mmr",
    search_kwargs={"k": RETRIEVAL_K, "fetch_k": FETCH_K},
)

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
    llm=ChatOpenAI(model=LLM_MODEL, temperature=TEMPERATURE),
    chain_type="stuff",
    retriever=retriever,
    chain_type_kwargs={"prompt": laozi_prompt, "memory": memory},
    return_source_documents=True,
)


# ──────────────────────────────────────────────
# 核心函数
# ──────────────────────────────────────────────
def laozi_chat(message, history):
    """老子问答。"""
    try:
        result = laozi_qa_chain({"query": message})
        answer = result["result"]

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
        return f"出错了：{str(e)}\n\n请检查 OPENAI_API_KEY 是否已设置。"


def compare_versions(chapter_num):
    """对比不同版本。"""
    try:
        chapter_num = int(chapter_num)
    except (ValueError, TypeError):
        return "请输入有效的章节号（1-81）"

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
    docs = vector_db.similarity_search(
        topic,
        filter={"type": "研究"},
        k=3,
    )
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
.gradio-container {
    max-width: 900px !important;
    margin: auto !important;
}
.header {
    text-align: center;
    padding: 20px;
    background: linear-gradient(135deg, #f5e6d3, #e8d5b7);
    border-radius: 12px;
    margin-bottom: 20px;
}
.header h1 {
    font-size: 2em;
    color: #5d4037;
    margin: 0;
}
.header p {
    color: #8d6e63;
    font-size: 1.1em;
}
"""

with gr.Blocks(theme=THEME, css=CSS, title="老子智能体") as demo:
    gr.HTML("""
    <div class="header">
        <h1>🏛️ 老子智能体</h1>
        <p>道可道，非常道 — 基于 RAG 的《道德经》问答系统</p>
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
                    label="章节号",
                    value=1,
                    minimum=1,
                    maximum=81,
                    precision=0,
                )
                compare_btn = gr.Button("对比查看", variant="primary")
            compare_output = gr.Markdown()
            compare_btn.click(
                fn=compare_versions,
                inputs=chapter_input,
                outputs=compare_output,
            )

        # Tab 3: 主题导航
        with gr.Tab("🧭 主题导航"):
            gr.Markdown("按思想主题浏览《道德经》相关内容")
            topic_radio = gr.Radio(
                choices=["道论", "德论", "无为而治", "辩证思维", "柔弱胜刚强", "知足常乐", "返璞归真", "生死观"],
                label="选择主题",
                value="道论",
            )
            topic_btn = gr.Button("查看内容", variant="primary")
            topic_output = gr.Markdown()
            topic_btn.click(
                fn=get_topic_content,
                inputs=topic_radio,
                outputs=topic_output,
            )

    gr.Markdown("""
    ---
    <center>

    **OpenDao · 老子智能体** | [GitLab](https://gitlab.scnet.cn:9002/space/aaroncxxx/opendao) | [ClawHub](https://clawhub.ai/skills/laozi-agent)

    知识库：帛书甲本81章 + 王弼本81章 | Powered by LangChain + Chroma + GPT-4o

    </center>
    """)

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)

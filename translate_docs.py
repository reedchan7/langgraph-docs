#!/usr/bin/env python3
"""
LangGraph 官方文档爬取 + 中文翻译脚本
使用 claude CLI (claude-runner) 翻译
"""

import os
import re
import time
import json
import requests
import subprocess
import tempfile
from pathlib import Path

# 配置
BASE_URL = "https://docs.langchain.com"
OUTPUT_DIR = Path(__file__).parent
PROGRESS_FILE = OUTPUT_DIR / ".progress.json"

# LangGraph Python 文档页面列表（完整）
PAGES = [
    # 核心文档
    ("LangGraph 概览", "oss/python/langgraph/overview"),
    ("快速开始", "oss/python/langgraph/quickstart"),
    ("安装 LangGraph", "oss/python/langgraph/install"),
    ("用 LangGraph 的思维方式", "oss/python/langgraph/thinking-in-langgraph"),
    ("工作流与 Agent", "oss/python/langgraph/workflows-agents"),
    
    # API 概览
    ("Graph API 概览", "oss/python/langgraph/graph-api"),
    ("Functional API 概览", "oss/python/langgraph/functional-api"),
    ("选择 Graph API 还是 Functional API", "oss/python/langgraph/choosing-apis"),
    
    # 核心特性
    ("持久化 (Persistence)", "oss/python/langgraph/persistence"),
    ("持久执行 (Durable Execution)", "oss/python/langgraph/durable-execution"),
    ("中断 (Interrupts) / Human-in-the-Loop", "oss/python/langgraph/interrupts"),
    ("内存 (Memory)", "oss/python/langgraph/add-memory"),
    ("流式输出 (Streaming)", "oss/python/langgraph/streaming"),
    ("LangGraph 运行时 (Runtime / Pregel)", "oss/python/langgraph/pregel"),
    
    # 使用指南
    ("使用 Graph API", "oss/python/langgraph/use-graph-api"),
    ("使用 Functional API", "oss/python/langgraph/use-functional-api"),
    ("使用子图 (Subgraphs)", "oss/python/langgraph/use-subgraphs"),
    ("时间旅行 (Time Travel)", "oss/python/langgraph/use-time-travel"),
    
    # 进阶与生产
    ("应用结构 (Application Structure)", "oss/python/langgraph/application-structure"),
    ("本地服务器 (Local Server)", "oss/python/langgraph/local-server"),
    ("LangSmith Studio", "oss/python/langgraph/studio"),
    ("可观测性 (Observability)", "oss/python/langgraph/observability"),
    ("部署 (Deploy)", "oss/python/langgraph/deploy"),
    ("测试 (Test)", "oss/python/langgraph/test"),
    ("Agent Chat UI", "oss/python/langgraph/ui"),
    
    # 实战案例
    ("构建 RAG Agent", "oss/python/langgraph/agentic-rag"),
    ("构建 SQL Agent", "oss/python/langgraph/sql-agent"),
    ("案例研究 (Case Studies)", "oss/python/langgraph/case-studies"),
    
    # 概念
    ("产品框架对比", "oss/python/concepts/products"),
    ("上下文概览 (Context)", "oss/python/concepts/context"),
    ("内存概览 (Memory Concepts)", "oss/python/concepts/memory"),
    
    # 其他
    ("迁移指南 v1", "oss/python/migrate/langgraph-v1"),
    ("v1 新特性", "oss/python/releases/langgraph-v1"),
    ("Python SDK 参考", "oss/python/reference/langgraph-python"),
    ("更新日志 (Changelog)", "oss/python/langgraph/changelog-py"),
]

TRANSLATION_SYSTEM = """你是专业的技术文档翻译专家，专注于 AI/LLM 框架的中文翻译。

翻译规则：
1. 保留所有代码块（``` ``` 内容原样不翻译）
2. 保留 Markdown 格式（标题、列表、链接等）
3. 技术术语用「中文 (English)」格式，如：状态图 (StateGraph)
4. 所有链接 URL 保持不变
5. 翻译自然流畅，符合中文技术文档风格

术语表：
- StateGraph → 状态图 (StateGraph)
- Node → 节点 (Node)  
- Edge → 边 (Edge)
- State → 状态 (State)
- Checkpoint → 检查点 (Checkpoint)
- Thread → 线程 (Thread)
- Interrupt → 中断 (Interrupt)
- Human-in-the-loop → 人工介入 (Human-in-the-loop)
- Streaming → 流式输出 (Streaming)
- Reducer → 归约器 (Reducer)
- Agent → 智能体 (Agent)
- Subgraph → 子图 (Subgraph)
- Durable execution → 持久执行 (Durable Execution)
- Persistence → 持久化 (Persistence)
- Functional API → 函数式 API (Functional API)
- Graph API → 图 API (Graph API)

直接输出翻译结果，不加任何前缀或说明。"""


def load_progress():
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE) as f:
            return json.load(f)
    return {}


def save_progress(progress):
    with open(PROGRESS_FILE, "w") as f:
        json.dump(progress, f, indent=2, ensure_ascii=False)


def fetch_page(path):
    """从 docs.langchain.com 抓取 Markdown 格式页面"""
    url = f"{BASE_URL}/{path}.md"
    try:
        resp = requests.get(url, timeout=30)
        if resp.status_code == 200:
            return resp.text
        print(f"  ⚠️  HTTP {resp.status_code} for {url}")
        return None
    except Exception as e:
        print(f"  ❌ Fetch error: {e}")
        return None


def translate_with_claude(content, title):
    """使用 claude CLI (claude-runner) 翻译内容"""
    import stat
    
    # 写入临时文件（world-readable，claude-runner 可以访问）
    with tempfile.NamedTemporaryFile(mode='w', suffix='.md', prefix='langgraph_', 
                                     dir='/tmp', delete=False, encoding='utf-8') as f:
        f.write(content)
        tmp_path = f.name
    
    # 设置 world-readable 权限
    os.chmod(tmp_path, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)
    
    try:
        prompt = f"""请翻译以下 LangGraph 文档页面「{title}」到中文。

{TRANSLATION_SYSTEM}

文件路径：{tmp_path}
请读取该文件并翻译其全部内容。直接输出翻译后的 Markdown，不要有任何其他说明。"""
        
        result = subprocess.run(
            ['su', '-', 'claude-runner', '-c',
             f'claude --model claude-haiku-4-5 --dangerously-skip-permissions -p {json.dumps(prompt)}'],
            capture_output=True, text=True, timeout=300
        )
        
        if result.returncode == 0 and result.stdout.strip():
            translated = result.stdout.strip()
            # 去掉可能的 claude CLI 前缀（如模型信息行）
            lines = translated.split('\n')
            # 跳过开头可能的非内容行
            start_idx = 0
            for i, line in enumerate(lines):
                if line.startswith('#') or line.startswith('>') or line.startswith('<!--'):
                    start_idx = i
                    break
            if start_idx > 0:
                translated = '\n'.join(lines[start_idx:])
            return translated
        else:
            print(f"  ❌ claude error (rc={result.returncode}): {result.stderr[:300]}")
            return None
    except subprocess.TimeoutExpired:
        print(f"  ❌ Translation timeout for {title}")
        return None
    except Exception as e:
        print(f"  ❌ Translation error: {e}")
        return None
    finally:
        try:
            os.unlink(tmp_path)
        except:
            pass


def translate_in_chunks(content, title):
    """大文档分块翻译（每块 ~20K chars）"""
    sections = re.split(r'\n(?=## )', content)
    chunks = []
    current_chunk = ""
    
    for section in sections:
        if len(current_chunk) + len(section) > 20000 and current_chunk:
            chunks.append(current_chunk)
            current_chunk = section
        else:
            current_chunk += ("\n" if current_chunk else "") + section
    if current_chunk:
        chunks.append(current_chunk)
    
    translated_parts = []
    for i, chunk in enumerate(chunks):
        print(f"    📄 翻译第 {i+1}/{len(chunks)} 块...")
        translated = translate_with_claude(chunk, f"{title} (part {i+1})")
        if translated:
            translated_parts.append(translated)
        else:
            translated_parts.append(chunk)  # 保留原文
        time.sleep(3)  # 避免 rate limit
    
    return "\n\n---\n\n".join(translated_parts)


def translate_content(content, title):
    """翻译内容，自动分块"""
    if len(content) > 25000:
        return translate_in_chunks(content, title)
    return translate_with_claude(content, title)


def get_output_path(path):
    """根据 URL path 生成输出文件路径"""
    parts = path.split("/")
    
    if "langgraph" in parts:
        idx = parts.index("langgraph")
        subpath = "/".join(parts[idx:])
    elif "concepts" in parts:
        subpath = "concepts/" + parts[-1]
    elif "migrate" in parts:
        subpath = "migrate/" + parts[-1]
    elif "releases" in parts:
        subpath = "releases/" + parts[-1]
    elif "reference" in parts:
        subpath = "reference/" + parts[-1]
    else:
        subpath = parts[-1]
    
    return OUTPUT_DIR / (subpath + ".md")


def add_translation_header(content, title, source_url):
    """在翻译文档开头添加元信息"""
    header = f"""<!--
  LangGraph 官方文档 · 中文翻译版
  标题：{title}
  原文：{source_url}
  翻译时间：{time.strftime('%Y-%m-%d')}
  说明：代码块保留英文原文，技术术语格式为「中文 (English)」
-->

"""
    return header + content


def main():
    print("=" * 60)
    print("  LangGraph 文档爬取 + 中文翻译 (claude-haiku)")
    print(f"  共 {len(PAGES)} 个页面")
    print("=" * 60)
    
    progress = load_progress()
    success_count = 0
    fail_count = 0
    
    for i, (title, path) in enumerate(PAGES, 1):
        print(f"\n[{i:02d}/{len(PAGES)}] 📥 {title}")
        print(f"       → {path}")
        
        # 检查是否已翻译
        if path in progress and progress[path] == "done":
            print("  ✅ 已翻译，跳过")
            success_count += 1
            continue
        
        # 确保目录存在
        output_path = get_output_path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 1. 抓取原文
        print("  📡 抓取中...")
        content = fetch_page(path)
        if not content:
            print(f"  ❌ 抓取失败，跳过")
            fail_count += 1
            continue
        
        print(f"  ✅ 抓取成功 ({len(content):,} chars)")
        
        # 2. 翻译
        print("  🔄 翻译中...")
        translated = translate_content(content, title)
        if not translated:
            print("  ⚠️ 翻译失败，保存原文")
            translated = content
            progress[path] = "failed"
        else:
            print(f"  ✅ 翻译完成 ({len(translated):,} chars)")
            progress[path] = "done"
        
        # 3. 保存
        source_url = f"{BASE_URL}/{path}"
        final_content = add_translation_header(translated, title, source_url)
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(final_content)
        
        print(f"  💾 已保存: {output_path.relative_to(OUTPUT_DIR)}")
        save_progress(progress)
        success_count += 1
        
        # 避免过于频繁的请求
        time.sleep(2)
    
    print("\n" + "=" * 60)
    print(f"  完成！成功: {success_count}，失败: {fail_count}")
    print("=" * 60)
    
    # 生成索引
    generate_index()


def generate_index():
    """生成 INDEX.md 索引文件"""
    print("\n📋 生成索引...")
    
    categories = {
        "🚀 入门": [
            ("LangGraph 概览", "langgraph/overview"),
            ("快速开始", "langgraph/quickstart"),
            ("安装 LangGraph", "langgraph/install"),
            ("用 LangGraph 的思维方式", "langgraph/thinking-in-langgraph"),
            ("工作流与 Agent", "langgraph/workflows-agents"),
        ],
        "🔧 API 设计": [
            ("Graph API 概览", "langgraph/graph-api"),
            ("Functional API 概览", "langgraph/functional-api"),
            ("选择 API 风格", "langgraph/choosing-apis"),
            ("使用 Graph API（教程）", "langgraph/use-graph-api"),
            ("使用 Functional API（教程）", "langgraph/use-functional-api"),
        ],
        "⚡ 核心特性": [
            ("持久化 (Persistence)", "langgraph/persistence"),
            ("持久执行 (Durable Execution)", "langgraph/durable-execution"),
            ("中断与人工介入 (Interrupts)", "langgraph/interrupts"),
            ("内存 (Memory)", "langgraph/add-memory"),
            ("流式输出 (Streaming)", "langgraph/streaming"),
            ("LangGraph 运行时 (Pregel)", "langgraph/pregel"),
        ],
        "📐 进阶用法": [
            ("子图 (Subgraphs)", "langgraph/use-subgraphs"),
            ("时间旅行 (Time Travel)", "langgraph/use-time-travel"),
            ("应用结构", "langgraph/application-structure"),
        ],
        "🏭 部署与生产": [
            ("本地服务器", "langgraph/local-server"),
            ("LangSmith Studio", "langgraph/studio"),
            ("可观测性 (Observability)", "langgraph/observability"),
            ("部署 (Deploy)", "langgraph/deploy"),
            ("测试 (Test)", "langgraph/test"),
            ("Agent Chat UI", "langgraph/ui"),
        ],
        "💡 实战案例": [
            ("构建 RAG Agent", "langgraph/agentic-rag"),
            ("构建 SQL Agent", "langgraph/sql-agent"),
            ("案例研究", "langgraph/case-studies"),
        ],
        "📖 概念与背景": [
            ("产品框架对比（LangGraph vs LangChain）", "concepts/products"),
            ("上下文概览", "concepts/context"),
            ("内存概览", "concepts/memory"),
        ],
        "📚 参考与更新": [
            ("迁移指南 v1", "migrate/langgraph-v1"),
            ("v1 新特性", "releases/langgraph-v1"),
            ("Python SDK 参考", "reference/langgraph-python"),
            ("更新日志", "langgraph/changelog-py"),
        ],
    }
    
    progress = load_progress()
    
    index_lines = [
        "# LangGraph 官方文档 · 中文版",
        "",
        f"> **原文**：[docs.langchain.com/oss/python/langgraph](https://docs.langchain.com/oss/python/langgraph/overview)  ",
        f"> **翻译时间**：{time.strftime('%Y-%m-%d')}  ",
        f"> **说明**：术语格式「中文 (English)」· 代码块保留英文原文",
        "",
        "---",
        "",
    ]
    
    for category, pages in categories.items():
        index_lines.append(f"## {category}")
        index_lines.append("")
        for page_title, page_path in pages:
            file_path = page_path + ".md"
            full_path = OUTPUT_DIR / file_path
            url_key = "oss/python/" + page_path
            
            if full_path.exists():
                p_status = progress.get(url_key, "")
                if p_status == "done":
                    status = "✅"
                elif p_status == "failed":
                    status = "⚠️"
                else:
                    status = "✅"
            else:
                status = "⏳"
            
            index_lines.append(f"- {status} [{page_title}]({file_path})")
        index_lines.append("")
    
    index_lines += [
        "---",
        "",
        "## 💬 如何查看文档",
        "",
        "直接告诉 Alice 你想看哪篇，例如：",
        "- 「查看 LangGraph 快速开始」",
        "- 「给我看持久化文档」",
        "- 「打开 streaming 的内容」",
        "",
        "Alice 会发送对应文档的完整内容。",
        "",
        "---",
        "",
        f"*共 {sum(len(p) for p in categories.values())} 篇文档*",
    ]
    
    index_content = "\n".join(index_lines)
    index_path = OUTPUT_DIR / "INDEX.md"
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(index_content)
    
    print(f"  ✅ 索引已保存: {index_path}")
    print(f"\n  📋 查看索引：{index_path}")


if __name__ == "__main__":
    main()

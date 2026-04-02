#!/usr/bin/env python3
"""
素材搜索与整理脚本。

用法：
  python3 search_material.py --topic "AI眼镜技术突破" [--rounds 5]
  python3 search_material.py --url "https://example.com/article"
  python3 search_material.py --file "素材.md"

功能：
  - 模式A（--topic）：用 Tavily API 多轮搜索，收集中英文素材
  - 模式B（--file）：读取本地文件提取内容
  - 模式C（--url）：提取网页内容
  - 混合模式：可同时指定多个参数

输出：article_material.json
"""
import argparse
import json
import os
import sys
import urllib.request
import urllib.parse
import ssl
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
PROJECT_ROOT = os.getcwd()

PROFILE_PATHS = [
    os.path.join(PROJECT_ROOT, "secret_youge_claude", "profile.json"),
    os.path.expanduser("~/secret_youge_claude/profile.json"),
]


def load_api_keys():
    tavily_key = None
    brave_key = None
    for p in PROFILE_PATHS:
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            tavily_key = tavily_key or data.get("tavily_api_key", "")
            brave_key = brave_key or data.get("brave_search_api_key", "")
    tavily_key = tavily_key or os.environ.get("TAVILY_API_KEY", "")
    brave_key = brave_key or os.environ.get("BRAVE_SEARCH_API_KEY", "")
    return tavily_key or None, brave_key or None


def load_api_key():
    keys = load_api_keys()
    return keys[0]


MAX_RETRIES = 3
RETRY_DELAY = 2


def _http_request(url, payload=None, headers=None, timeout=30):
    ctx = ssl.create_default_context()
    if payload:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers or {"Content-Type": "application/json"})
    else:
        req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def tavily_search(api_key, query, max_results=10, topic="general", days=None):
    url = "https://api.tavily.com/search"
    payload = {
        "api_key": api_key,
        "query": query,
        "max_results": max_results,
        "topic": topic,
        "include_answer": True,
        "include_raw_content": False,
    }
    if days:
        payload["days"] = days

    for attempt in range(MAX_RETRIES):
        try:
            return _http_request(url, payload)
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                wait = RETRY_DELAY * (attempt + 1)
                print(f"  [RETRY {attempt+1}/{MAX_RETRIES}] Tavily search for '{query}': {e}, wait {wait}s")
                time.sleep(wait)
            else:
                print(f"  [WARN] Tavily search failed after {MAX_RETRIES} retries for '{query}': {e}")
    return {"results": []}


def brave_search(api_key, query, max_results=10):
    url = f"https://api.search.brave.com/res/v1/web/search?q={urllib.parse.quote(query)}&count={max_results}"
    headers = {"Accept": "application/json", "X-Subscription-Token": api_key}
    for attempt in range(MAX_RETRIES):
        try:
            result = _http_request(url, headers=headers)
            results = []
            for item in result.get("web", {}).get("results", []):
                results.append({
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "content": item.get("description", ""),
                    "score": 0.7,
                })
            return {"results": results}
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY * (attempt + 1))
            else:
                print(f"  [WARN] Brave search failed for '{query}': {e}")
    return {"results": []}


def tavily_extract(api_key, urls):
    url = "https://api.tavily.com/extract"
    payload = {"api_key": api_key, "urls": urls if isinstance(urls, list) else [urls]}
    for attempt in range(MAX_RETRIES):
        try:
            return _http_request(url, payload)
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY * (attempt + 1))
            else:
                print(f"  [WARN] Tavily extract failed after {MAX_RETRIES} retries: {e}")
    return {"results": []}


def read_local_file(filepath):
    if not os.path.exists(filepath):
        print(f"  [ERROR] File not found: {filepath}")
        return ""
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def search_topic(api_key, topic, rounds=5, brave_key=None):
    from datetime import datetime
    year = datetime.now().year

    search_queries = [
        f"{topic}",
        f"{topic} 最新进展 {year}",
        f"{topic} 技术原理 深度分析",
        f"{topic} 行业分析 市场规模",
        f"{topic} 案例 应用场景",
    ]
    en_queries = [
        f"{topic} latest news {year}",
        f"{topic} technology deep dive",
        f"{topic} market analysis",
    ]

    all_results = []
    seen_urls = set()

    def _add_results(resp):
        for r in resp.get("results", []):
            url = r.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_results.append({
                    "title": r.get("title", ""),
                    "url": url,
                    "content": r.get("content", ""),
                    "score": r.get("score", 0),
                })

    actual_rounds = min(rounds, len(search_queries))
    for i, q in enumerate(search_queries[:actual_rounds]):
        print(f"  搜索 [{i+1}/{actual_rounds}]: {q}")
        resp = tavily_search(api_key, q, max_results=10)
        _add_results(resp)

        if not resp.get("results") and brave_key:
            print(f"  [FALLBACK] Tavily 无结果，切换 Brave Search...")
            resp = brave_search(brave_key, q, max_results=10)
            _add_results(resp)

        time.sleep(0.5)

    for q in en_queries[:2]:
        print(f"  搜索 [EN]: {q}")
        resp = tavily_search(api_key, q, max_results=5)
        _add_results(resp)
        time.sleep(0.5)

    if brave_key and len(all_results) < 10:
        print(f"\n  ⚡ Brave 补充搜索（当前仅 {len(all_results)} 条）...")
        for q in [f"{topic}", f"{topic} {year}"]:
            resp = brave_search(brave_key, q, max_results=10)
            _add_results(resp)
            time.sleep(0.3)

    all_results.sort(key=lambda x: x.get("score", 0), reverse=True)
    return all_results


def extract_urls(api_key, urls):
    results = []
    for url in urls:
        print(f"  提取内容: {url}")
        resp = tavily_extract(api_key, url)
        for r in resp.get("results", []):
            results.append({
                "title": r.get("title", url),
                "url": url,
                "content": r.get("raw_content", r.get("content", "")),
                "score": 1.0,
            })
    return results


def main():
    parser = argparse.ArgumentParser(description="公众号文章素材搜索与整理")
    parser.add_argument("--topic", type=str, help="文章主题/标题（模式A）")
    parser.add_argument("--url", type=str, nargs="+", help="参考网址（模式C），可多个")
    parser.add_argument("--file", type=str, nargs="+", help="素材文件路径（模式B），可多个")
    parser.add_argument("--rounds", type=int, default=5, help="搜索轮数（默认5）")
    parser.add_argument("--output", type=str, default="article_material.json", help="输出文件路径")
    args = parser.parse_args()

    if not args.topic and not args.url and not args.file:
        parser.error("至少需要指定 --topic, --url 或 --file 中的一个")

    api_key, brave_key = load_api_keys()
    if not api_key and (args.topic or args.url):
        if brave_key:
            print("[WARN] 未找到 Tavily API Key，将仅使用 Brave Search。")
        else:
            print("[ERROR] 未找到 Tavily API Key。请配置 secret_youge_claude/profile.json 或设置 TAVILY_API_KEY 环境变量。")
            sys.exit(1)

    material = {
        "topic": args.topic or "待定",
        "target_audience": "科技爱好者、互联网从业者、投资人",
        "search_results": [],
        "file_contents": [],
        "url_contents": [],
        "key_points": [],
        "data_facts": [],
        "stories_cases": [],
        "sources": [],
        "images_collected": [],
    }

    if args.topic:
        print(f"\n🔍 开始搜索主题: {args.topic}")
        results = search_topic(api_key, args.topic, args.rounds, brave_key=brave_key)
        material["search_results"] = results
        print(f"  收集到 {len(results)} 条搜索结果")

        top_urls = [r["url"] for r in results[:5] if r.get("url")]
        if top_urls:
            print(f"\n📄 提取 Top {len(top_urls)} 篇文章全文...")
            extracted = extract_urls(api_key, top_urls)
            for e in extracted:
                material["sources"].append({
                    "title": e.get("title", ""),
                    "url": e.get("url", ""),
                    "key_content": e.get("content", "")[:2000],
                })

    if args.file:
        for fp in args.file:
            print(f"\n📁 读取本地文件: {fp}")
            content = read_local_file(fp)
            if content:
                material["file_contents"].append({
                    "path": fp,
                    "content": content[:10000],
                })
                print(f"  读取 {len(content)} 字符")

    if args.url:
        print(f"\n🌐 提取网页内容...")
        extracted = extract_urls(api_key, args.url)
        for e in extracted:
            material["url_contents"].append({
                "title": e.get("title", ""),
                "url": e.get("url", ""),
                "content": e.get("content", "")[:5000],
            })

    out_path = os.path.join(PROJECT_ROOT, args.output)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(material, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 素材已保存到: {out_path}")
    total_sources = len(material["search_results"]) + len(material["file_contents"]) + len(material["url_contents"])
    print(f"   总素材量: {total_sources} 条")
    print(f"   详细来源: {len(material.get('sources', []))} 篇全文提取")


if __name__ == "__main__":
    main()

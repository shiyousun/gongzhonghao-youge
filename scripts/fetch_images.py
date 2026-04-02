#!/usr/bin/env python3
"""
网络图片搜索、下载与验证脚本。

用法：
  python3 fetch_images.py --queries "AI眼镜产品图" "AR技术架构" --output article_images/
  python3 fetch_images.py --urls "https://example.com/img.jpg" --output article_images/

功能：
  - 通过 Tavily 搜索获取相关图片
  - 从指定URL列表下载图片
  - 自动验证图片文件有效性（排除HTML/403页面）
  - 生成 manifest.json 图片清单
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.request
import urllib.parse
import ssl
import time
import hashlib

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.getcwd()

PROFILE_PATHS = [
    os.path.join(PROJECT_ROOT, "secret_youge_claude", "profile.json"),
    os.path.expanduser("~/secret_youge_claude/profile.json"),
]


def load_api_key():
    for p in PROFILE_PATHS:
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data.get("tavily_api_key", "")
    return os.environ.get("TAVILY_API_KEY", "")


def tavily_search_images(api_key, query, max_results=5):
    url = "https://api.tavily.com/search"
    payload = {
        "api_key": api_key,
        "query": query + " 高清图片",
        "max_results": max_results,
        "include_images": True,
        "include_answer": False,
    }
    data = json.dumps(payload).encode("utf-8")
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
            result = json.loads(resp.read().decode("utf-8"))
        return result.get("images", [])
    except Exception as e:
        print(f"  [WARN] Image search failed for '{query}': {e}")
        return []


MAX_RETRIES = 3
MAX_IMAGE_SIZE_KB = 2048


def download_image(img_url, output_dir, filename, retries=MAX_RETRIES):
    filepath = os.path.join(output_dir, filename)
    for attempt in range(retries):
        try:
            result = subprocess.run(
                ["curl", "-sL", "-o", filepath, "-m", "20",
                 "-H", "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                 img_url],
                capture_output=True, text=True, timeout=25
            )
            if result.returncode == 0 and os.path.exists(filepath) and os.path.getsize(filepath) > 500:
                return filepath
        except Exception:
            pass
        if attempt < retries - 1:
            import time as t
            t.sleep(1 * (attempt + 1))
    return None


def compress_image(filepath, max_kb=MAX_IMAGE_SIZE_KB):
    try:
        size_kb = os.path.getsize(filepath) / 1024
        if size_kb <= max_kb:
            return filepath
        result = subprocess.run(["which", "sips"], capture_output=True, text=True)
        if result.returncode != 0:
            return filepath
        subprocess.run(
            ["sips", "-Z", "1200", filepath, "--out", filepath],
            capture_output=True, text=True, timeout=10
        )
        new_size_kb = os.path.getsize(filepath) / 1024
        if new_size_kb < size_kb:
            print(f"  📐 压缩: {size_kb:.0f}KB → {new_size_kb:.0f}KB")
        return filepath
    except Exception:
        return filepath


def extract_og_image(page_url):
    try:
        result = subprocess.run(
            ["curl", "-sL", "-m", "10",
             "-H", "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
             page_url],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode != 0:
            return None
        html = result.stdout
        import re
        og_match = re.search(r'<meta\s+(?:property|name)=["\']og:image["\']\s+content=["\']([^"\']+)["\']', html, re.I)
        if not og_match:
            og_match = re.search(r'content=["\']([^"\']+)["\']\s+(?:property|name)=["\']og:image["\']', html, re.I)
        if og_match:
            return og_match.group(1)
        return None
    except Exception:
        return None


def verify_image(filepath):
    if not os.path.exists(filepath):
        return False
    size = os.path.getsize(filepath)
    if size < 1000:
        return False
    try:
        result = subprocess.run(["file", filepath], capture_output=True, text=True, timeout=5)
        output = result.stdout.lower()
        valid_types = ["jpeg", "jpg", "png", "gif", "webp", "image", "bitmap"]
        if any(t in output for t in valid_types):
            return True
        return False
    except Exception:
        return False


def _verify_and_fix_ext(filepath):
    try:
        result = subprocess.run(["file", "--mime-type", filepath], capture_output=True, text=True, timeout=5)
        mime = result.stdout.strip().split(":")[-1].strip()
        ext_map = {
            "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp",
            "image/gif": "gif", "image/bmp": "bmp",
        }
        return ext_map.get(mime)
    except Exception:
        return None


def cleanup_invalid(filepath):
    if os.path.exists(filepath):
        os.remove(filepath)
        print(f"  [CLEAN] 删除无效文件: {filepath}")


def main():
    parser = argparse.ArgumentParser(description="公众号文章图片搜索与下载")
    parser.add_argument("--queries", type=str, nargs="+", help="图片搜索关键词列表")
    parser.add_argument("--urls", type=str, nargs="+", help="直接下载的图片URL列表")
    parser.add_argument("--page-urls", type=str, nargs="+", help="从网页提取 og:image 的URL列表")
    parser.add_argument("--descs", type=str, nargs="+", help="对应图片描述（与urls/queries一一对应）")
    parser.add_argument("--output", type=str, default="article_images", help="输出目录")
    parser.add_argument("--compress", action="store_true", default=True, help="自动压缩大图（默认开启）")
    parser.add_argument("--max-kb", type=int, default=MAX_IMAGE_SIZE_KB, help="图片大小上限KB（默认2048）")
    args = parser.parse_args()

    if not args.queries and not args.urls and not args.page_urls:
        parser.error("至少需要指定 --queries, --urls 或 --page-urls")

    output_dir = os.path.join(PROJECT_ROOT, args.output)
    os.makedirs(output_dir, exist_ok=True)

    manifest = []
    img_count = 0
    descs = args.descs or []

    def _detect_ext(url):
        url_lower = url.lower()
        if ".png" in url_lower:
            return "png"
        elif ".webp" in url_lower:
            return "webp"
        elif ".gif" in url_lower:
            return "gif"
        return "jpg"

    def _process_download(img_url, desc, source_type="web"):
        nonlocal img_count
        img_count += 1
        ext = _detect_ext(img_url)
        filename = f"img_{img_count:02d}.{ext}"
        print(f"  [{img_count}] 下载: {img_url[:80]}...")
        filepath = download_image(img_url, output_dir, filename)
        if filepath and verify_image(filepath):
            if args.compress:
                compress_image(filepath, args.max_kb)
            actual_ext = _verify_and_fix_ext(filepath)
            if actual_ext and actual_ext != ext:
                new_filename = f"img_{img_count:02d}.{actual_ext}"
                new_path = os.path.join(output_dir, new_filename)
                os.rename(filepath, new_path)
                filepath = new_path
                filename = new_filename
            print(f"  ✅ 有效图片: {filename} ({os.path.getsize(filepath)} bytes)")
            manifest.append({
                "id": img_count,
                "type": source_type,
                "desc": desc,
                "local": os.path.join(args.output, filename),
                "source_url": img_url,
                "insert_after": "",
            })
            return True
        else:
            if filepath:
                cleanup_invalid(filepath)
            print(f"  ❌ 无效图片，已跳过")
            return False

    if args.page_urls:
        print(f"\n🔗 从 {len(args.page_urls)} 个网页提取 og:image...")
        for pi, page_url in enumerate(args.page_urls):
            print(f"  提取 og:image: {page_url[:80]}...")
            og_img = extract_og_image(page_url)
            if og_img:
                desc = descs[pi] if pi < len(descs) else f"来源: {page_url[:40]}"
                _process_download(og_img, desc, source_type="og_image")
            else:
                print(f"  ⚠️ 未找到 og:image")

    if args.urls:
        print(f"\n📥 下载 {len(args.urls)} 张指定图片...")
        for i, img_url in enumerate(args.urls):
            desc = descs[i] if i < len(descs) else f"图片{img_count + 1}"
            _process_download(img_url, desc)

    if args.queries:
        api_key = load_api_key()
        if not api_key:
            print("[WARN] 未找到 Tavily API Key，跳过图片搜索")
        else:
            for qi, query in enumerate(args.queries):
                print(f"\n🔍 搜索图片: {query}")
                images = tavily_search_images(api_key, query, max_results=3)

                if not images:
                    print(f"  未找到相关图片")
                    continue

                for img_url in images[:2]:
                    if isinstance(img_url, dict):
                        img_url = img_url.get("url", "")
                    if not img_url:
                        continue
                    desc = descs[qi] if qi < len(descs) else query
                    _process_download(img_url, desc, source_type="search")

                time.sleep(0.5)

    manifest_path = os.path.join(output_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 图片准备完成: {len(manifest)} 张有效图片")
    print(f"   目录: {output_dir}")
    print(f"   清单: {manifest_path}")


if __name__ == "__main__":
    main()

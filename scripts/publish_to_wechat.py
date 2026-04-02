#!/usr/bin/env python3
"""
微信公众号 API 推送草稿箱

使用微信 MP API：
  1. 获取 access_token（AppID + AppSecret）
  2. 上传文章内图片（media/uploadimg）→ 替换本地路径为微信 URL
  3. 创建草稿（draft/add）→ 文章出现在草稿箱

凭据从 ~/Documents/work_new/AI_study/md_total/secret-youge.md 读取。

教训（lesson-youge.md #11-13）：
  - 中文编码：必须 json.dumps(ensure_ascii=False).encode("utf-8")
  - IP 白名单：从微信报错提取真实出口 IP
  - 标题限 64 字节：自动截断 + 省略号

Usage:
  python3 publish_to_wechat.py --html article.html --title "文章标题"
  python3 publish_to_wechat.py --html article.html --title "文章标题" --author "友哥"
"""

import argparse
import json
import os
import re
import sys
import base64
import requests
from pathlib import Path

_SECRET_FILE = os.path.expanduser(
    "~/Documents/work_new/AI_study/md_total/secret-youge.md"
)

MP_API_BASE = "https://api.weixin.qq.com/cgi-bin"


def _load_mp_credentials():
    """Load AppID and AppSecret from secret-youge.md."""
    if not os.path.exists(_SECRET_FILE):
        print(f"⚠ 缺少配置文件: {_SECRET_FILE}")
        return None, None
    text = open(_SECRET_FILE, "r", encoding="utf-8").read()
    appid_m = re.search(r"AppID:\s*`([^`]+)`", text)
    secret_m = re.search(r"AppSecret:\s*`([^`]+)`", text)
    if not appid_m or not secret_m:
        print("⚠ secret-youge.md 中未找到微信公众号 AppID/AppSecret")
        return None, None
    return appid_m.group(1), secret_m.group(1)


def get_access_token(appid, appsecret):
    """Get access_token from WeChat MP API."""
    url = f"{MP_API_BASE}/token?grant_type=client_credential&appid={appid}&secret={appsecret}"
    resp = requests.get(url, timeout=10)
    data = resp.json()
    if "access_token" in data:
        print(f"  ✓ access_token 获取成功（有效期 {data.get('expires_in', '?')}s）")
        return data["access_token"]
    print(f"  ✗ access_token 获取失败: {data}")
    if data.get("errcode") == 40164:
        ip_match = re.search(r"ip\s+([\d.]+)", str(data))
        if ip_match:
            print(f"  → 需要将 IP {ip_match.group(1)} 加入公众号 IP 白名单")
    return None


def upload_image(access_token, image_path):
    """Upload image to WeChat MP and return the media URL."""
    url = f"{MP_API_BASE}/media/uploadimg?access_token={access_token}"
    abs_path = os.path.abspath(image_path)
    if not os.path.exists(abs_path):
        print(f"    ⚠ 图片不存在: {abs_path}")
        return None

    ext = os.path.splitext(abs_path)[1].lower()
    mime_types = {
        ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".gif": "image/gif", ".bmp": "image/bmp",
    }
    mime = mime_types.get(ext, "image/png")

    with open(abs_path, "rb") as f:
        files = {"media": (os.path.basename(abs_path), f, mime)}
        resp = requests.post(url, files=files, timeout=30)
    data = resp.json()
    if "url" in data:
        print(f"    ✓ 上传成功: {os.path.basename(abs_path)} → {data['url'][:60]}...")
        return data["url"]
    print(f"    ✗ 上传失败: {data}")
    return None


def replace_local_images(html_content, access_token, html_dir):
    """Find local image references in HTML and upload them to WeChat, replacing URLs."""
    img_pattern = re.compile(r'(<img[^>]+src=["\'])([^"\']+)(["\'][^>]*>)', re.IGNORECASE)
    replaced = 0

    def _replace_img(match):
        nonlocal replaced
        prefix, src, suffix = match.group(1), match.group(2), match.group(3)

        if src.startswith(("http://", "https://", "data:")):
            return match.group(0)

        if src.startswith("file://"):
            local_path = src.replace("file://", "")
        else:
            local_path = os.path.join(html_dir, src)

        if not os.path.exists(local_path):
            print(f"    ℹ 跳过不存在的图片: {src}")
            return match.group(0)

        wx_url = upload_image(access_token, local_path)
        if wx_url:
            replaced += 1
            return f"{prefix}{wx_url}{suffix}"
        return match.group(0)

    new_html = img_pattern.sub(_replace_img, html_content)
    print(f"  共替换 {replaced} 张本地图片为微信 URL")
    return new_html


def truncate_title(title, max_bytes=64):
    """Truncate title to fit WeChat's 64-byte limit."""
    encoded = title.encode("utf-8")
    if len(encoded) <= max_bytes:
        return title
    ellipsis = "…"
    ellipsis_bytes = len(ellipsis.encode("utf-8"))
    target = max_bytes - ellipsis_bytes
    truncated = title
    while len(truncated.encode("utf-8")) > target:
        truncated = truncated[:-1]
    return truncated + ellipsis


def upload_thumb(access_token, image_path):
    """Upload cover image as permanent material, return media_id for thumb."""
    url = f"{MP_API_BASE}/material/add_material?access_token={access_token}&type=image"
    abs_path = os.path.abspath(image_path)
    if not os.path.exists(abs_path):
        print(f"    ⚠ 封面图不存在: {abs_path}")
        return None
    with open(abs_path, "rb") as f:
        files = {"media": (os.path.basename(abs_path), f, "image/png")}
        resp = requests.post(url, files=files, timeout=30)
    data = resp.json()
    if "media_id" in data:
        print(f"    ✓ 封面上传成功: media_id={data['media_id'][:20]}...")
        return data["media_id"]
    print(f"    ✗ 封面上传失败: {data}")
    return None


def create_draft(access_token, title, html_content, thumb_media_id="", author="友哥", digest=""):
    """Create a draft article in WeChat MP."""
    url = f"{MP_API_BASE}/draft/add?access_token={access_token}"

    safe_title = truncate_title(title)
    if safe_title != title:
        print(f"  ℹ 标题已截断: {title} → {safe_title}")

    article = {
        "title": safe_title,
        "author": author,
        "content": html_content,
        "content_source_url": "",
        "thumb_media_id": thumb_media_id,
        "need_open_comment": 0,
        "only_fans_can_comment": 0,
    }
    if digest:
        article["digest"] = digest

    data = {"articles": [article]}

    # 教训 #11: 必须手动 json.dumps(ensure_ascii=False) 避免中文变 \uXXXX
    payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json; charset=utf-8"}

    resp = requests.post(url, data=payload, headers=headers, timeout=30)
    result = resp.json()

    if "media_id" in result:
        print(f"  ✅ 草稿创建成功！media_id: {result['media_id']}")
        return result["media_id"]
    print(f"  ✗ 草稿创建失败: {result}")
    return None


def publish_html_to_draft(html_path, title, author="友哥", digest="", cover_image=None):
    """Complete flow: read HTML → upload cover → upload images → create draft."""
    print(f"\n{'='*50}")
    print(f"  微信公众号 API 推送草稿箱")
    print(f"  文章: {os.path.basename(html_path)}")
    print(f"  标题: {title}")
    print(f"{'='*50}\n")

    # 1. Load credentials
    print("[1/5] 加载微信 API 凭据...")
    appid, appsecret = _load_mp_credentials()
    if not appid:
        return None

    # 2. Get access_token
    print("[2/5] 获取 access_token...")
    token = get_access_token(appid, appsecret)
    if not token:
        return None

    # 3. Upload cover image
    thumb_media_id = ""
    if cover_image and os.path.exists(cover_image):
        print("[3/5] 上传封面图...")
        thumb_media_id = upload_thumb(token, cover_image) or ""
    else:
        print("[3/5] 无封面图，跳过...")

    # 4. Read HTML and upload in-content images
    print("[4/5] 处理文章内图片...")
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()

    html_dir = os.path.dirname(os.path.abspath(html_path))
    html_content = replace_local_images(html_content, token, html_dir)

    # 5. Create draft
    print("[5/5] 创建草稿...")
    media_id = create_draft(token, title, html_content, thumb_media_id, author, digest)

    if media_id:
        print(f"\n{'='*50}")
        print(f"  ✅ 文章已推送到公众号草稿箱！")
        print(f"  请登录 mp.weixin.qq.com 查看并发布")
        print(f"{'='*50}\n")
    return media_id


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="微信公众号 API 推送草稿箱")
    ap.add_argument("--html", required=True, help="公众号 HTML 文件路径")
    ap.add_argument("--title", required=True, help="文章标题")
    ap.add_argument("--author", default="友哥", help="作者名")
    ap.add_argument("--digest", default="", help="文章摘要")
    ap.add_argument("--cover", default=None, help="封面图路径")
    args = ap.parse_args()

    if not os.path.exists(args.html):
        print(f"⚠ HTML 文件不存在: {args.html}")
        sys.exit(1)

    result = publish_html_to_draft(args.html, args.title, args.author, args.digest, args.cover)
    sys.exit(0 if result else 1)

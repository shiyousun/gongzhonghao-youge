#!/usr/bin/env python3
"""
将 Markdown 文章转换为可直接粘贴到微信公众号编辑器的 HTML。

用法：
  python3 gen_article_html.py [--input article_draft.md] [--images article_images/manifest.json]

输出：{topic}_{date}_wechat.html
"""
import argparse
import json
import math
import os
import re
import sys
from datetime import datetime
from html import escape

PROJECT_ROOT = os.getcwd()

THEME_BASIC = {
    "primary": "#667eea",
    "primary_dark": "#764ba2",
    "primary_light": "#eef0ff",
    "text": "#3f3f3f",
    "text_dark": "#1a1a1a",
    "text_light": "#666",
    "text_muted": "#999",
    "bg_light": "#f8f9fa",
    "bg_card": "#f5f7fa",
    "border": "#e8e8e8",
    "accent": "#e8590c",
    "gold": "#f59e0b",
    "font_family": "-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif",
    "header_label": "深 度 好 文",
    "lead_icon": "💡",
    "lead_label": "友哥说：",
    "cta_title": "还行就点赞, 有用就喜欢, 利他就分享 😜",
    "cta_subtitle": "转发给你觉得最需要\"被科普\"的朋友",
    "footer_line": "本文由友哥 & AI 创造 · 感恩观看",
    "bold_bg": "#eef0ff",
}

THEME_HUMOR = {
    "primary": "#ff6b35",
    "primary_dark": "#e55a2b",
    "primary_light": "#fff8e1",
    "text": "#3f3f3f",
    "text_dark": "#1a1a1a",
    "text_light": "#666",
    "text_muted": "#999",
    "bg_light": "#fffaf0",
    "bg_card": "#fff8e1",
    "border": "#ffe0a0",
    "accent": "#ff6b35",
    "gold": "#f7c948",
    "font_family": "-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif",
    "header_label": "🎪 友 哥 の 吐 槽",
    "lead_icon": "🎤",
    "lead_label": "友哥嘴替：",
    "cta_title": "还行就点赞, 有用就喜欢, 利他就分享 😜",
    "cta_subtitle": "转发给你觉得最需要\"被科普\"的朋友",
    "footer_line": "本文由友哥 & AI 创造 · 感恩观看",
    "bold_bg": "#fff8e1",
}

THEME_HEAVY = {
    "primary": "#8b0000",
    "primary_dark": "#5c0000",
    "primary_light": "#f5f5f5",
    "text": "#3a3a3a",
    "text_dark": "#1a1a1a",
    "text_light": "#666",
    "text_muted": "#aaa",
    "bg_light": "#fafafa",
    "bg_card": "#f5f5f5",
    "border": "#e0e0e0",
    "accent": "#8b0000",
    "gold": "#666",
    "font_family": "-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif",
    "header_label": "",
    "lead_icon": "",
    "lead_label": "友哥的话",
    "cta_title": "",
    "cta_subtitle": "如果这篇文章让你想到了什么人，请转给他。",
    "footer_line": "友哥 · 写于某个睡不着的夜晚",
    "bold_bg": "#f5f5f5",
    "line_height": "2.0",
    "para_margin": "24px",
}

THEME = THEME_BASIC

STYLE_MODES = {"basic": THEME_BASIC, "humor": THEME_HUMOR, "heavy": THEME_HEAVY}


def set_theme(style="basic"):
    global THEME
    THEME = STYLE_MODES.get(style, THEME_BASIC)


def get_style_body():
    lh = THEME.get("line_height", "1.85")
    return (
        f"margin:0;padding:0;background:#f0f2f5;font-family:{THEME['font_family']};"
        f"color:{THEME['text']};font-size:16px;line-height:{lh};"
    )


STYLE_CONTAINER = "max-width:677px;margin:0 auto;background:#fff;overflow:hidden;"


def count_chinese_chars(text):
    clean = re.sub(r'[#*`\[\]()!{}<>]', '', text)
    clean = re.sub(r'https?://\S+', '', clean)
    clean = re.sub(r'\{\{.*?\}\}', '', clean)
    return len(clean.replace('\n', '').replace(' ', ''))


def parse_markdown(md_text):
    lines = md_text.strip().split("\n")
    blocks = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("# ") and not stripped.startswith("## "):
            blocks.append({"type": "title", "content": stripped[2:].strip()})
            i += 1
            continue
        if stripped.startswith("## "):
            blocks.append({"type": "h2", "content": stripped[3:].strip()})
            i += 1
            continue
        if stripped.startswith("### "):
            blocks.append({"type": "h3", "content": stripped[4:].strip()})
            i += 1
            continue
        if stripped.startswith("> "):
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                quote_lines.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append({"type": "blockquote", "content": "\n".join(quote_lines)})
            continue
        img_match = re.match(r'!\[([^\]]*)\]\(([^)]+)\)', stripped)
        if img_match:
            blocks.append({"type": "image", "desc": img_match.group(1), "src": img_match.group(2)})
            i += 1
            continue
        img_marker = re.match(r'\{\{IMAGE:(\d+)\}\}', stripped)
        if img_marker:
            blocks.append({"type": "image_ref", "id": int(img_marker.group(1))})
            i += 1
            continue
        # Table: detect | col | col | pattern
        if re.match(r'^\|.+\|$', stripped):
            table_rows = []
            while i < len(lines) and re.match(r'^\|.+\|$', lines[i].strip()):
                row = lines[i].strip()
                cells = [c.strip() for c in row.strip('|').split('|')]
                table_rows.append(cells)
                i += 1
            header = table_rows[0] if table_rows else []
            body = []
            for ri, row in enumerate(table_rows[1:]):
                if ri == 0 and all(re.match(r'^[-:]+$', c) for c in row):
                    continue
                body.append(row)
            blocks.append({"type": "table", "header": header, "rows": body})
            continue

        # Callout boxes: :::tip / :::warning / :::note / :::info
        callout_match = re.match(r'^:::(tip|warning|note|info)\s*(.*)', stripped)
        if callout_match:
            ctype = callout_match.group(1)
            ctitle = callout_match.group(2).strip()
            callout_lines = []
            i += 1
            while i < len(lines) and lines[i].strip() != ':::':
                callout_lines.append(lines[i].strip())
                i += 1
            if i < len(lines):
                i += 1
            blocks.append({"type": "callout", "callout_type": ctype,
                          "title": ctitle, "content": "\n".join(callout_lines)})
            continue

        # Footnote definition: [^1]: content
        footnote_match = re.match(r'^\[\^(\w+)\]:\s*(.+)', stripped)
        if footnote_match:
            fn_id = footnote_match.group(1)
            fn_text = footnote_match.group(2)
            blocks.append({"type": "footnote_def", "id": fn_id, "content": fn_text})
            i += 1
            continue

        if stripped in ("---", "***", "___"):
            blocks.append({"type": "hr"})
            i += 1
            continue
        if re.match(r'^[-·•]\s', stripped):
            list_items = []
            while i < len(lines) and re.match(r'^[-·•]\s', lines[i].strip()):
                list_items.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append({"type": "ul", "items": list_items})
            continue
        if re.match(r'^\d+[.、]\s', stripped):
            list_items = []
            while i < len(lines) and re.match(r'^\d+[.、]\s', lines[i].strip()):
                list_items.append(re.sub(r'^\d+[.、]\s', '', lines[i].strip()))
                i += 1
            blocks.append({"type": "ol", "items": list_items})
            continue
        if stripped == "{{DATA_CARD}}":
            card_lines = []
            i += 1
            while i < len(lines) and lines[i].strip() != "{{/DATA_CARD}}":
                card_lines.append(lines[i].strip())
                i += 1
            i += 1
            blocks.append({"type": "data_card", "content": "\n".join(card_lines)})
            continue
        if stripped == "{{LEAD}}":
            lead_lines = []
            i += 1
            while i < len(lines) and lines[i].strip() != "{{/LEAD}}":
                lead_lines.append(lines[i].strip())
                i += 1
            i += 1
            blocks.append({"type": "lead", "content": "\n".join(lead_lines)})
            continue
        blocks.append({"type": "paragraph", "content": stripped})
        i += 1
    return blocks


def inline_format(text):
    text = escape(text)
    text = re.sub(
        r'\*\*(.+?)\*\*',
        rf'<strong style="color:{THEME["text_dark"]};font-weight:bold;">\1</strong>',
        text
    )
    text = re.sub(
        r'`([^`]+)`',
        rf'<code style="background:#f0f0f0;padding:2px 6px;border-radius:3px;font-size:14px;color:{THEME["accent"]};">\1</code>',
        text
    )
    text = re.sub(
        r'\[([^\]^\[]+)\]\(([^)]+)\)',
        rf'<a href="\2" style="color:{THEME["primary"]};text-decoration:none;" target="_blank">\1</a>',
        text
    )
    text = re.sub(
        r'\[\^(\w+)\]',
        rf'<sup style="color:{THEME["primary"]};font-size:12px;cursor:pointer;">[\1]</sup>',
        text
    )
    return text


def is_bold_paragraph(text):
    stripped = text.strip()
    return stripped.startswith("**") and stripped.endswith("**") and stripped.count("**") == 2


def render_block(block, images_map=None):
    btype = block["type"]

    if btype == "title":
        return ""

    if btype == "lead":
        content = "<br/>".join(inline_format(l) for l in block["content"].split("\n") if l.strip())
        lead_icon = THEME.get("lead_icon", "💡")
        lead_label = THEME.get("lead_label", "友哥说：")
        return (
            f'<section style="margin:24px 16px;padding:20px;background:{THEME["primary_light"]};'
            f'border-left:4px solid {THEME["primary"]};border-radius:0 8px 8px 0;">'
            f'<section style="font-size:15px;font-weight:bold;color:{THEME["primary"]};margin-bottom:10px;">'
            f'{lead_icon} {lead_label}</section>'
            f'<section style="font-size:15px;color:{THEME["text_light"]};line-height:1.9;">'
            f'{content}</section>'
            f'</section>'
        )

    if btype == "h2":
        is_heavy = THEME is THEME_HEAVY
        if is_heavy:
            return (
                f'<section style="margin:40px 16px 20px;">'
                f'<section style="font-size:20px;font-weight:bold;color:{THEME["text_dark"]};'
                f'letter-spacing:1px;line-height:1.5;">'
                f'{inline_format(block["content"])}</section>'
                f'<section style="margin-top:8px;width:24px;height:2px;background:{THEME["primary"]};"></section>'
                f'</section>'
            )
        return (
            f'<section style="margin:36px 16px 20px;">'
            f'<section style="display:inline-block;background:linear-gradient(135deg,{THEME["primary"]} 0%,{THEME["primary_dark"]} 100%);'
            f'color:#fff;font-size:13px;padding:3px 12px;border-radius:4px 4px 0 0;font-weight:bold;">'
            f'CHAPTER</section>'
            f'<section style="padding:12px 0 12px;border-bottom:2px solid {THEME["primary"]};">'
            f'<section style="font-size:20px;font-weight:bold;color:{THEME["text_dark"]};letter-spacing:1px;">'
            f'{inline_format(block["content"])}'
            f'</section></section></section>'
        )

    if btype == "h3":
        return (
            f'<section style="margin:26px 16px 14px;">'
            f'<section style="font-size:17px;font-weight:bold;color:{THEME["text_dark"]};'
            f'padding-left:12px;border-left:3px solid {THEME["primary"]};">'
            f'{inline_format(block["content"])}'
            f'</section></section>'
        )

    if btype == "paragraph":
        content = block["content"]
        if is_bold_paragraph(content):
            inner = content.strip("*").strip()
            bold_bg = THEME.get("bold_bg", THEME["primary_light"])
            return (
                f'<section style="margin:4px 16px 20px;">'
                f'<p style="font-size:16px;color:{THEME["text_dark"]};line-height:1.85;'
                f'margin:0;padding:12px 16px;font-weight:bold;'
                f'background:{bold_bg};border-radius:6px;border-left:3px solid {THEME["primary"]};">'
                f'{inline_format(inner)}</p></section>'
            )
        para_margin = THEME.get("para_margin", "20px")
        lh = THEME.get("line_height", "1.85")
        return (
            f'<section style="margin:0 16px;">'
            f'<p style="font-size:16px;color:{THEME["text"]};line-height:{lh};margin:0 0 {para_margin} 0;">'
            f'{inline_format(content)}</p></section>'
        )

    if btype == "blockquote":
        lines = block["content"].split("\n")
        source_text = ""
        if len(lines) > 1 and lines[-1].strip().startswith("——"):
            source_text = (
                f'<p style="font-size:13px;color:{THEME["text_muted"]};margin:10px 0 0;text-align:right;">'
                f'{escape(lines[-1])}</p>'
            )
            main_lines = lines[:-1]
        else:
            main_lines = lines
        main_text = "<br/>".join(inline_format(l) for l in main_lines)
        return (
            f'<blockquote style="margin:18px 16px;padding:16px 20px;background:#fafafa;'
            f'border-left:4px solid {THEME["primary"]};border-radius:0 6px 6px 0;">'
            f'<p style="font-size:15px;color:{THEME["text_light"]};line-height:1.85;margin:0;font-style:italic;">'
            f'{main_text}</p>{source_text}</blockquote>'
        )

    if btype == "image":
        src = block["src"]
        if src and not src.startswith(("http://", "https://", "file://", "data:")):
            abs_path = os.path.join(PROJECT_ROOT, src)
            if os.path.exists(abs_path):
                src = f"file://{abs_path}"
        desc = block.get("desc", "")
        short_desc = desc.split("——")[0].strip() if "——" in desc else desc
        if len(short_desc) > 50:
            short_desc = short_desc[:50] + "..."
        caption = (
            f'<section style="font-size:13px;color:{THEME["text_muted"]};margin-top:10px;'
            f'line-height:1.5;">▲ {escape(short_desc)}</section>'
            if short_desc else ""
        )
        return (
            f'<section style="margin:24px 16px;text-align:center;">'
            f'<img src="{escape(src)}" style="max-width:100%;height:auto;border-radius:10px;'
            f'box-shadow:0 4px 16px rgba(0,0,0,0.1);" />'
            f'{caption}</section>'
        )

    if btype == "image_ref":
        img_id = block["id"]
        if images_map and img_id in images_map:
            img = images_map[img_id]
            src = img.get("local", "")
            if src and not src.startswith(("http://", "https://", "file://")):
                src = os.path.join(PROJECT_ROOT, src)
                src = f"file://{src}"
            desc = img.get("desc", "")
            caption = (
                f'<section style="font-size:13px;color:{THEME["text_muted"]};margin-top:10px;'
                f'line-height:1.5;">▲ {escape(desc)}</section>'
                if desc else ""
            )
            return (
                f'<section style="margin:24px 16px;text-align:center;">'
                f'<img src="{escape(src)}" style="max-width:100%;height:auto;border-radius:10px;'
                f'box-shadow:0 4px 16px rgba(0,0,0,0.1);" />'
                f'{caption}</section>'
            )
        return f'<!-- IMAGE REF {img_id} NOT FOUND -->'

    if btype == "data_card":
        lines = block["content"].split("\n")
        title_line = lines[0] if lines else "核心数据"
        data_items = [l for l in lines[1:] if l.strip()]
        data_html = ""
        for item in data_items:
            nums = re.findall(r'[\d,.]+[+%万亿]*', item)
            if nums:
                big_num = nums[0]
                rest = item.replace(big_num, '', 1).strip().lstrip('，,、：:· ')
                data_html += (
                    f'<section style="display:flex;align-items:baseline;margin-bottom:10px;">'
                    f'<section style="font-size:22px;font-weight:bold;color:{THEME["primary"]};min-width:120px;font-family:Consolas,monospace;">'
                    f'{escape(big_num)}</section>'
                    f'<section style="font-size:14px;color:{THEME["text"]};flex:1;">'
                    f'{inline_format(rest)}</section>'
                    f'</section>'
                )
            else:
                data_html += (
                    f'<section style="font-size:15px;color:{THEME["text"]};margin-bottom:8px;padding-left:8px;'
                    f'border-left:2px solid {THEME["primary"]};">'
                    f'{inline_format(item)}</section>'
                )
        return (
            f'<section style="margin:24px 16px;padding:20px;'
            f'background:linear-gradient(135deg,#f8f9ff 0%,#eef0ff 100%);'
            f'border-radius:12px;border:1px solid #e0e4ff;">'
            f'<section style="font-size:16px;font-weight:bold;color:{THEME["text_dark"]};'
            f'margin-bottom:16px;padding-bottom:10px;border-bottom:1px solid #e0e4ff;">'
            f'📊 {inline_format(title_line)}</section>'
            f'{data_html}</section>'
        )

    if btype == "ul":
        items = "".join(
            f'<li style="font-size:16px;color:{THEME["text"]};line-height:1.85;margin-bottom:8px;">'
            f'{inline_format(item)}</li>'
            for item in block["items"]
        )
        return f'<section style="margin:0 16px;"><ul style="padding-left:20px;margin:0 0 20px 0;">{items}</ul></section>'

    if btype == "ol":
        items = "".join(
            f'<li style="font-size:16px;color:{THEME["text"]};line-height:1.85;margin-bottom:8px;">'
            f'{inline_format(item)}</li>'
            for item in block["items"]
        )
        return f'<section style="margin:0 16px;"><ol style="padding-left:20px;margin:0 0 20px 0;">{items}</ol></section>'

    if btype == "table":
        header = block.get("header", [])
        rows = block.get("rows", [])
        th_cells = "".join(
            f'<th style="padding:10px 14px;font-size:14px;font-weight:bold;color:#fff;'
            f'background:linear-gradient(135deg,{THEME["primary"]},{THEME["primary_dark"]});'
            f'border:1px solid {THEME["border"]};text-align:left;">{inline_format(c)}</th>'
            for c in header
        )
        body_html = ""
        for ri, row in enumerate(rows):
            bg = "#fff" if ri % 2 == 0 else THEME["bg_light"]
            td_cells = "".join(
                f'<td style="padding:10px 14px;font-size:14px;color:{THEME["text"]};'
                f'border:1px solid {THEME["border"]};background:{bg};">{inline_format(c)}</td>'
                for c in row
            )
            body_html += f'<tr>{td_cells}</tr>'
        return (
            f'<section style="margin:20px 16px;overflow-x:auto;">'
            f'<table style="width:100%;border-collapse:collapse;border-radius:8px;overflow:hidden;'
            f'box-shadow:0 2px 8px rgba(0,0,0,0.06);">'
            f'<thead><tr>{th_cells}</tr></thead>'
            f'<tbody>{body_html}</tbody>'
            f'</table></section>'
        )

    if btype == "callout":
        ctype = block.get("callout_type", "note")
        callout_config = {
            "tip": {"icon": "💡", "label": "提示", "color": "#22c55e", "bg": "#f0fdf4"},
            "warning": {"icon": "⚠️", "label": "注意", "color": "#f59e0b", "bg": "#fffbeb"},
            "note": {"icon": "📝", "label": "备注", "color": THEME["primary"], "bg": THEME["primary_light"]},
            "info": {"icon": "ℹ️", "label": "信息", "color": "#3b82f6", "bg": "#eff6ff"},
        }
        cfg = callout_config.get(ctype, callout_config["note"])
        title = block.get("title") or cfg["label"]
        content_lines = block["content"].split("\n")
        content_html = "<br/>".join(inline_format(l) for l in content_lines if l.strip())
        return (
            f'<section style="margin:20px 16px;padding:16px 18px;background:{cfg["bg"]};'
            f'border-left:4px solid {cfg["color"]};border-radius:0 8px 8px 0;">'
            f'<section style="font-size:14px;font-weight:bold;color:{cfg["color"]};margin-bottom:8px;">'
            f'{cfg["icon"]} {escape(title)}</section>'
            f'<section style="font-size:15px;color:{THEME["text"]};line-height:1.85;">'
            f'{content_html}</section>'
            f'</section>'
        )

    if btype == "footnote_def":
        fn_id = block["id"]
        content = block["content"]
        return (
            f'<section style="margin:4px 16px;padding:6px 0;font-size:13px;color:{THEME["text_muted"]};'
            f'line-height:1.6;border-bottom:1px solid {THEME["border"]};">'
            f'<sup style="color:{THEME["primary"]};font-weight:bold;">[{escape(fn_id)}]</sup> '
            f'{inline_format(content)}</section>'
        )

    if btype == "hr":
        return (
            f'<section style="margin:28px 16px;">'
            f'<section style="border:none;height:1px;'
            f'background:linear-gradient(to right,transparent,{THEME["border"]},{THEME["primary"]},{THEME["border"]},transparent);"></section>'
            f'</section>'
        )

    return ""


def build_html(blocks, images_map=None, md_text=""):
    today_str = datetime.now().strftime("%Y-%m-%d")

    title_block = next((b for b in blocks if b["type"] == "title"), None)
    title_text = title_block["content"] if title_block else "文章标题"

    char_count = count_chinese_chars(md_text)
    read_minutes = max(3, math.ceil(char_count / 400))
    h2_count = sum(1 for b in blocks if b["type"] == "h2")
    img_count = sum(1 for b in blocks if b["type"] in ("image", "image_ref"))

    # --- Header ---
    header_label = THEME.get("header_label", "深 度 好 文")
    style_key = "heavy" if THEME is THEME_HEAVY else ("humor" if THEME is THEME_HUMOR else "basic")

    if style_key == "heavy":
        header_html = (
            f'<section style="text-align:center;padding:50px 24px 36px;'
            f'background:linear-gradient(180deg,#1a1a1a 0%,#2c2c2c 100%);">'
            f'<section style="font-size:26px;font-weight:bold;color:#e8e8e8;letter-spacing:2px;'
            f'line-height:1.6;margin:0 auto;max-width:580px;">'
            f'{escape(title_text)}</section>'
            f'<section style="margin-top:20px;font-size:13px;color:rgba(255,255,255,0.35);letter-spacing:1px;">'
            f'友哥 · {char_count}字 · {read_minutes}分钟</section>'
            f'</section>'
        )
    else:
        if style_key == "humor":
            third_badge = "☕ 建议配奶茶"
            header_gradient = f"linear-gradient(135deg,{THEME['primary']} 0%,{THEME.get('gold', THEME['primary_dark'])} 100%)"
        else:
            third_badge = f"📊 {img_count} 张配图"
            header_gradient = f"linear-gradient(135deg,{THEME['primary']} 0%,{THEME['primary_dark']} 100%)"
        header_html = (
            f'<section style="text-align:center;padding:40px 24px 30px;background:{header_gradient};">'
            f'<section style="font-size:13px;color:rgba(255,255,255,0.7);letter-spacing:3px;margin-bottom:14px;">'
            f'{header_label}</section>'
            f'<section style="font-size:24px;font-weight:bold;color:#fff;letter-spacing:1px;line-height:1.5;'
            f'margin:0 auto;max-width:600px;">'
            f'{escape(title_text)}</section>'
            f'<section style="margin-top:18px;display:flex;justify-content:center;gap:16px;flex-wrap:wrap;">'
            f'<section style="font-size:12px;color:rgba(255,255,255,0.8);background:rgba(255,255,255,0.2);'
            f'padding:4px 12px;border-radius:20px;">📝 {char_count} 字</section>'
            f'<section style="font-size:12px;color:rgba(255,255,255,0.8);background:rgba(255,255,255,0.2);'
            f'padding:4px 12px;border-radius:20px;">⏱ {read_minutes} 分钟</section>'
            f'<section style="font-size:12px;color:rgba(255,255,255,0.8);background:rgba(255,255,255,0.2);'
            f'padding:4px 12px;border-radius:20px;">{third_badge}</section>'
            f'</section>'
            f'<section style="font-size:12px;color:rgba(255,255,255,0.55);margin-top:14px;">'
            f'友哥 & AI 创造 · {today_str}</section>'
            f'</section>'
        )

    # --- Author bar ---
    author_html = (
        f'<section style="margin:0 16px;padding:14px 0;display:flex;align-items:center;'
        f'border-bottom:1px solid {THEME["border"]};">'
        f'<section style="width:40px;height:40px;border-radius:50%;'
        f'background:linear-gradient(135deg,{THEME["primary"]},{THEME["primary_dark"]});'
        f'display:flex;align-items:center;justify-content:center;'
        f'font-size:18px;color:#fff;font-weight:bold;flex-shrink:0;">友</section>'
        f'<section style="margin-left:12px;flex:1;">'
        f'<section style="font-size:15px;font-weight:bold;color:{THEME["text_dark"]};">友哥 & AI 创造</section>'
        f'<section style="font-size:12px;color:{THEME["text_muted"]};margin-top:2px;">科技深度 · 洞察未来</section>'
        f'</section>'
        f'<section style="font-size:12px;color:#fff;background:{THEME["primary"]};padding:5px 14px;'
        f'border-radius:20px;cursor:pointer;">关注</section>'
        f'</section>'
    )

    # --- TOC (Table of Contents) ---
    h2_blocks = [(i, b) for i, b in enumerate(blocks) if b["type"] == "h2"]
    toc_html = ""
    if len(h2_blocks) >= 3:
        toc_items = "".join(
            f'<section style="font-size:14px;color:{THEME["text"]};padding:6px 0;line-height:1.6;">'
            f'<span style="color:{THEME["primary"]};font-weight:bold;margin-right:8px;">▸</span>'
            f'{inline_format(b["content"])}</section>'
            for _, b in h2_blocks
        )
        toc_html = (
            f'<section style="margin:20px 16px;padding:18px 20px;background:{THEME["bg_light"]};'
            f'border-radius:10px;border:1px solid {THEME["border"]};">'
            f'<section style="font-size:14px;font-weight:bold;color:{THEME["primary"]};margin-bottom:10px;">'
            f'📖 目录</section>'
            f'{toc_items}</section>'
        )

    # --- Footnotes section ---
    footnotes = [b for b in blocks if b["type"] == "footnote_def"]
    footnotes_html = ""
    if footnotes:
        fn_items = "\n".join(render_block(b, images_map) for b in footnotes)
        footnotes_html = (
            f'<section style="margin:30px 16px 0;">'
            f'<section style="font-size:15px;font-weight:bold;color:{THEME["text_dark"]};margin-bottom:12px;'
            f'padding-bottom:8px;border-bottom:1px solid {THEME["border"]};">'
            f'📚 参考文献</section>'
            f'{fn_items}</section>'
        )

    content_blocks = [b for b in blocks if b["type"] != "footnote_def"]
    content_html = "\n".join(render_block(b, images_map) for b in content_blocks)

    # --- End CTA ---
    cta_title = THEME.get("cta_title", "觉得有收获？")
    cta_subtitle = THEME.get("cta_subtitle", "点个「在看」让更多人看到<br/>点个「分享」转给需要的朋友")

    if style_key == "heavy":
        end_cta_html = (
            f'<section style="margin:40px 16px 20px;text-align:center;">'
            f'<section style="font-size:14px;color:#bbb;line-height:1.8;letter-spacing:1px;">'
            f'{cta_subtitle}</section>'
            f'</section>'
        )
    else:
        # 浅黄/米色背景 + 橙色顶线，与参考图一致
        cta_bg = "#fef9e7"
        btn_like_bg = "#e8590c"      # 点赞：橙红色
        btn_love_bg = "#c0392b"      # 喜欢：红色
        end_cta_html = (
            f'<section style="margin:36px 16px 0;">'
            f'<section style="height:2px;background:linear-gradient(to right,transparent,{THEME["accent"]},transparent);"></section>'
            f'</section>'
            f'<section style="margin:24px 16px;padding:24px 20px;text-align:center;'
            f'background:{cta_bg};border-radius:12px;">'
            f'<section style="font-size:18px;font-weight:bold;color:{THEME["text_dark"]};margin-bottom:8px;">'
            f'{cta_title}</section>'
            f'<section style="font-size:14px;color:{THEME["text_light"]};line-height:1.8;margin-bottom:20px;">'
            f'{cta_subtitle}</section>'
            f'<section style="display:inline-flex;gap:12px;flex-wrap:wrap;justify-content:center;">'
            f'<section style="font-size:14px;color:#fff;background:{btn_like_bg};'
            f'padding:10px 20px;border-radius:24px;">👍 点赞</section>'
            f'<section style="font-size:14px;color:#fff;background:{btn_love_bg};'
            f'padding:10px 20px;border-radius:24px;">❤️ 喜欢</section>'
            f'<section style="font-size:14px;color:{THEME["primary"]};background:#fff;'
            f'padding:10px 20px;border-radius:24px;border:1px solid {THEME["primary"]};">↗ 分享</section>'
            f'</section>'
            f'</section>'
        )

    # --- Footer ---
    footer_line = THEME.get("footer_line", "本文由友哥 & AI 创造 · 感恩观看")
    footer_html = (
        f'<section style="background:#fafafa;padding:18px 16px;text-align:center;'
        f'border-top:1px solid {THEME["border"]};margin-top:24px;">'
        f'<section style="font-size:12px;color:{THEME["text_muted"]};line-height:1.8;">'
        f'{footer_line}<br/>'
        f'转载请注明出处 · 欢迎关注获取更多好文'
        f'</section></section>'
    )

    return f"""\
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{escape(title_text)}</title>
</head>
<body style="{get_style_body()}">
<section style="{STYLE_CONTAINER}">
{header_html}
{author_html}
{toc_html}
{content_html}
{footnotes_html}
{end_cta_html}
{footer_html}
</section>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Markdown 转微信公众号 HTML")
    parser.add_argument("--input", type=str, default="article_draft.md", help="Markdown 文件路径")
    parser.add_argument("--images", type=str, default="article_images/manifest.json", help="图片清单路径")
    parser.add_argument("--output", type=str, default="", help="输出 HTML 路径（自动生成）")
    parser.add_argument("--style", type=str, default="basic", choices=["basic", "humor", "heavy"],
                        help="风格模式：basic（基础版）/ humor（幽默版）/ heavy（沉重版）")
    parser.add_argument("--local-images", action="store_true", help="使用本地 file:// 路径引用图片")
    args = parser.parse_args()

    set_theme(args.style)
    style_labels = {"humor": "🎪 使用幽默版主题", "heavy": "🖤 使用沉重版主题"}
    if args.style in style_labels:
        print(style_labels[args.style])

    md_path = os.path.join(PROJECT_ROOT, args.input)
    if not os.path.exists(md_path):
        print(f"[ERROR] Markdown 文件不存在: {md_path}")
        sys.exit(1)

    with open(md_path, "r", encoding="utf-8") as f:
        md_text = f.read()

    images_map = {}
    img_manifest = os.path.join(PROJECT_ROOT, args.images)
    if os.path.exists(img_manifest):
        with open(img_manifest, "r", encoding="utf-8") as f:
            manifest = json.load(f)
        for img in manifest:
            images_map[img["id"]] = img
        print(f"📸 加载 {len(images_map)} 张图片")

    blocks = parse_markdown(md_text)
    print(f"📝 解析得到 {len(blocks)} 个内容块")

    char_count = count_chinese_chars(md_text)
    read_minutes = max(3, math.ceil(char_count / 400))
    img_count = sum(1 for b in blocks if b["type"] in ("image", "image_ref"))
    print(f"📊 文章统计: {char_count} 字 · {read_minutes} 分钟 · {img_count} 张图")

    html = build_html(blocks, images_map, md_text)

    if args.output:
        out_path = os.path.join(PROJECT_ROOT, args.output)
    else:
        today = datetime.now().strftime("%Y%m%d")
        title_block = next((b for b in blocks if b["type"] == "title"), None)
        name = title_block["content"][:20] if title_block else "article"
        name = re.sub(r'[^\w\u4e00-\u9fff]', '_', name).strip('_')
        out_path = os.path.join(PROJECT_ROOT, f"{name}_{today}_wechat.html")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"\n✅ 公众号 HTML 已生成: {out_path}")
    print(f"   使用方法: 在浏览器中打开 → Cmd+A 全选 → Cmd+C 复制 → 粘贴到微信公众号编辑器")


if __name__ == "__main__":
    main()

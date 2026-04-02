#!/usr/bin/env python3
"""
HTML+CSS 信息图生成器 + Playwright 高清截图。

支持6种信息图类型，中文完美渲染，风格精准可控。

用法：
  python3 gen_infographic.py --type comparison --data data.json --output article_images/info_01.png
  python3 gen_infographic.py --type timeline --data data.json --output article_images/info_02.png

支持的图表类型：
  comparison  — 左右对比图（A vs B）
  timeline    — 时间线/里程碑图
  hub         — 中心辐射能力图谱
  datapanel   — 关键数据面板（大数字+说明）
  flowchart   — 流程图（步骤箭头）
  matrix      — 矩阵/象限图

数据格式见各 build_*() 函数的 docstring。
"""
import argparse
import json
import os
import sys
import tempfile
from html import escape

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("[ERROR] playwright 未安装。请运行: pip install playwright && playwright install chromium")
    sys.exit(1)

PROJECT_ROOT = os.getcwd()

THEME = {
    "primary": "#667eea",
    "primary_dark": "#764ba2",
    "primary_light": "#eef0ff",
    "white": "#ffffff",
    "text_dark": "#1a1a1a",
    "text": "#3f3f3f",
    "text_light": "#666",
    "text_muted": "#999",
    "bg": "#f8f9ff",
    "border": "#e0e4ff",
    "green": "#22c55e",
    "red": "#ef4444",
    "gold": "#f59e0b",
    "font": "'PingFang SC','Hiragino Sans GB','Microsoft YaHei','Noto Sans CJK SC',sans-serif",
}

BASE_STYLE = f"""
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  font-family: {THEME['font']};
  background: {THEME['bg']};
  color: {THEME['text']};
  -webkit-font-smoothing: antialiased;
}}
.card {{
  width: 677px;
  padding: 32px;
  background: {THEME['white']};
  border-radius: 16px;
  box-shadow: 0 4px 24px rgba(102,126,234,0.1);
  border: 1px solid {THEME['border']};
}}
.title {{
  font-size: 22px;
  font-weight: 800;
  color: {THEME['text_dark']};
  text-align: center;
  margin-bottom: 24px;
  letter-spacing: 1px;
}}
.subtitle {{
  font-size: 13px;
  color: {THEME['text_muted']};
  text-align: center;
  margin-top: -16px;
  margin-bottom: 24px;
}}
.badge {{
  display: inline-block;
  font-size: 11px;
  padding: 3px 10px;
  border-radius: 20px;
  font-weight: 600;
}}
"""


def build_comparison(data):
    """
    左右对比图。
    data: {
      "title": "标题",
      "subtitle": "副标题（可选）",
      "left": {"label": "左侧标签", "color": "#ccc", "items": ["项目1","项目2",...]},
      "right": {"label": "右侧标签", "color": "#667eea", "items": ["项目1","项目2",...]}
    }
    """
    left = data["left"]
    right = data["right"]
    lcolor = left.get("color", "#94a3b8")
    rcolor = right.get("color", THEME["primary"])

    left_items = "".join(
        f'<div style="font-size:15px;color:{THEME["text"]};padding:10px 0;border-bottom:1px solid #f0f0f0;">'
        f'<span style="color:{lcolor};margin-right:8px;">●</span>{escape(item)}</div>'
        for item in left["items"]
    )
    right_items = "".join(
        f'<div style="font-size:15px;color:{THEME["white"]};padding:10px 0;border-bottom:1px solid rgba(255,255,255,0.15);">'
        f'<span style="margin-right:8px;">●</span>{escape(item)}</div>'
        for item in right["items"]
    )

    subtitle = f'<div class="subtitle">{escape(data.get("subtitle",""))}</div>' if data.get("subtitle") else ""

    return f"""
    <div class="card">
      <div class="title">{escape(data["title"])}</div>
      {subtitle}
      <div style="display:flex;gap:16px;align-items:stretch;">
        <div style="flex:1;background:#f8f9fa;border-radius:12px;padding:20px;border:1px solid #e8e8e8;">
          <div style="font-size:18px;font-weight:700;color:{lcolor};margin-bottom:4px;text-align:center;">
            {escape(left["label"])}
          </div>
          <div style="font-size:12px;color:{THEME['text_muted']};text-align:center;margin-bottom:16px;">
            {escape(left.get("sublabel",""))}
          </div>
          {left_items}
        </div>
        <div style="display:flex;align-items:center;flex-shrink:0;">
          <div style="width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,{THEME['primary']},{THEME['primary_dark']});
                      display:flex;align-items:center;justify-content:center;
                      font-size:16px;font-weight:900;color:white;box-shadow:0 4px 16px rgba(102,126,234,0.3);">VS</div>
        </div>
        <div style="flex:1;background:linear-gradient(135deg,{rcolor},{THEME['primary_dark']});border-radius:12px;padding:20px;">
          <div style="font-size:18px;font-weight:700;color:white;margin-bottom:4px;text-align:center;">
            {escape(right["label"])}
          </div>
          <div style="font-size:12px;color:rgba(255,255,255,0.7);text-align:center;margin-bottom:16px;">
            {escape(right.get("sublabel",""))}
          </div>
          {right_items}
        </div>
      </div>
    </div>
    """


def build_timeline(data):
    """
    时间线图。
    data: {
      "title": "标题",
      "subtitle": "副标题（可选）",
      "nodes": [
        {"year": "2024", "label": "大模型质变", "desc": "Claude 4 / GPT-5", "color": "#667eea"},
        ...
      ],
      "conclusion": "结论文字（可选）"
    }
    """
    nodes = data["nodes"]
    node_width = max(140, 580 // len(nodes))

    default_icons = ['🧠', '🔗', '💰', '🚀', '⚡', '🎯', '🔄', '📈']
    nodes_html = ""
    for i, node in enumerate(nodes):
        color = node.get("color", THEME["primary"])
        icon = node.get("icon", default_icons[i % len(default_icons)])
        nodes_html += f"""
        <div style="flex:1;text-align:center;position:relative;">
          <div style="width:56px;height:56px;border-radius:50%;background:linear-gradient(135deg,{color},{color}dd);
                      margin:0 auto 12px;display:flex;align-items:center;justify-content:center;
                      box-shadow:0 4px 16px {color}40;position:relative;z-index:2;">
            <span style="font-size:22px;color:white;">{icon}</span>
          </div>
          <div style="font-size:20px;font-weight:800;color:{color};margin-bottom:4px;">
            {escape(node["year"])}
          </div>
          <div style="font-size:15px;font-weight:700;color:{THEME['text_dark']};margin-bottom:6px;">
            {escape(node["label"])}
          </div>
          <div style="font-size:12px;color:{THEME['text_light']};line-height:1.6;">
            {escape(node.get("desc",""))}
          </div>
        </div>
        """

    arrows_html = ""
    for i in range(len(nodes) - 1):
        left_pct = (i + 1) * 100 // len(nodes)
        arrows_html += f"""
        <div style="position:absolute;top:28px;left:{left_pct - 3}%;width:6%;height:2px;background:{THEME['border']};z-index:1;">
          <div style="position:absolute;right:-6px;top:-4px;width:0;height:0;
                      border-left:8px solid {THEME['border']};border-top:5px solid transparent;border-bottom:5px solid transparent;"></div>
        </div>
        """

    conclusion = ""
    if data.get("conclusion"):
        conclusion = f"""
        <div style="margin-top:20px;padding:12px 20px;background:linear-gradient(135deg,{THEME['primary']},{THEME['primary_dark']});
                    border-radius:8px;text-align:center;">
          <span style="font-size:16px;font-weight:700;color:white;letter-spacing:2px;">
            {escape(data["conclusion"])}
          </span>
        </div>
        """

    subtitle = f'<div class="subtitle">{escape(data.get("subtitle",""))}</div>' if data.get("subtitle") else ""

    return f"""
    <div class="card">
      <div class="title">{escape(data["title"])}</div>
      {subtitle}
      <div style="display:flex;gap:8px;position:relative;padding:0 8px;">
        {nodes_html}
        {arrows_html}
      </div>
      {conclusion}
    </div>
    """


def build_hub(data):
    """
    中心辐射图。
    data: {
      "title": "标题",
      "center": {"label": "AI Agent", "icon": "🤖"},
      "spokes": [
        {"icon": "📧", "label": "邮件处理"},
        ...
      ],
      "footnote": "底部注释（可选）"
    }
    """
    center = data["center"]
    spokes = data["spokes"]

    import math
    spoke_count = len(spokes)
    radius = 140
    cx, cy = 306, 180

    spokes_html = ""
    lines_svg = ""
    for i, spoke in enumerate(spokes):
        angle = (2 * math.pi * i / spoke_count) - math.pi / 2
        x = cx + radius * math.cos(angle)
        y = cy + radius * math.sin(angle)

        lines_svg += f'<line x1="{cx}" y1="{cy}" x2="{x}" y2="{y}" stroke="{THEME["border"]}" stroke-width="2" stroke-dasharray="4,4"/>'

        spokes_html += f"""
        <div style="position:absolute;left:{x-44}px;top:{y-44}px;width:88px;text-align:center;">
          <div style="width:52px;height:52px;border-radius:50%;background:white;border:2px solid {THEME['border']};
                      margin:0 auto 6px;display:flex;align-items:center;justify-content:center;font-size:24px;
                      box-shadow:0 2px 12px rgba(0,0,0,0.06);">
            {spoke.get("icon","●")}
          </div>
          <div style="font-size:12px;font-weight:600;color:{THEME['text_dark']};">{escape(spoke["label"])}</div>
        </div>
        """

    footnote = ""
    if data.get("footnote"):
        footnote = f"""
        <div style="margin-top:100px;text-align:center;font-size:13px;color:{THEME['text_light']};
                    padding:10px 16px;background:{THEME['bg']};border-radius:8px;">
          {escape(data["footnote"])}
        </div>
        """

    return f"""
    <div class="card" style="padding-bottom:24px;">
      <div class="title">{escape(data["title"])}</div>
      <div style="position:relative;width:613px;height:360px;margin:0 auto;">
        <svg width="613" height="360" style="position:absolute;top:0;left:0;">
          {lines_svg}
        </svg>
        <div style="position:absolute;left:{cx-48}px;top:{cy-48}px;width:96px;height:96px;border-radius:50%;
                    background:linear-gradient(135deg,{THEME['primary']},{THEME['primary_dark']});
                    display:flex;flex-direction:column;align-items:center;justify-content:center;
                    box-shadow:0 8px 32px rgba(102,126,234,0.35);z-index:5;">
          <span style="font-size:28px;">{center.get("icon","🤖")}</span>
          <span style="font-size:12px;color:white;font-weight:700;margin-top:2px;">{escape(center["label"])}</span>
        </div>
        {spokes_html}
      </div>
      {footnote}
    </div>
    """


def build_datapanel(data):
    """
    数据面板。
    data: {
      "title": "标题",
      "metrics": [
        {"value": "1157", "unit": "条", "label": "消息总数", "color": "#667eea"},
        {"value": "22万", "unit": "字", "label": "对话字数"},
        ...
      ]
    }
    """
    metrics = data["metrics"]
    cols = min(3, len(metrics))

    metrics_html = ""
    for m in metrics:
        color = m.get("color", THEME["primary"])
        metrics_html += f"""
        <div style="flex:1;min-width:160px;text-align:center;padding:20px 12px;
                    background:{THEME['bg']};border-radius:12px;border:1px solid {THEME['border']};">
          <div style="font-size:36px;font-weight:900;color:{color};font-family:Consolas,'SF Mono',monospace;
                      line-height:1.1;">
            {escape(m["value"])}<span style="font-size:16px;font-weight:600;">{escape(m.get("unit",""))}</span>
          </div>
          <div style="font-size:13px;color:{THEME['text_light']};margin-top:8px;font-weight:500;">
            {escape(m["label"])}
          </div>
        </div>
        """

    return f"""
    <div class="card">
      <div class="title">{escape(data["title"])}</div>
      <div style="display:flex;flex-wrap:wrap;gap:12px;">
        {metrics_html}
      </div>
    </div>
    """


def build_flowchart(data):
    """
    流程图。
    data: {
      "title": "标题",
      "steps": [
        {"label": "步骤1", "desc": "描述", "icon": "1️⃣"},
        ...
      ]
    }
    """
    steps = data["steps"]
    steps_html = ""
    for i, step in enumerate(steps):
        color = THEME["primary"]
        steps_html += f"""
        <div style="display:flex;align-items:center;gap:12px;">
          <div style="flex:1;display:flex;align-items:center;gap:12px;padding:16px;background:{THEME['bg']};
                      border-radius:10px;border:1px solid {THEME['border']};">
            <div style="width:44px;height:44px;border-radius:10px;background:linear-gradient(135deg,{color},{THEME['primary_dark']});
                        display:flex;align-items:center;justify-content:center;font-size:20px;flex-shrink:0;">
              {step.get("icon", f'<span style="color:white;font-weight:800;font-size:16px;">{i+1}</span>')}
            </div>
            <div>
              <div style="font-size:15px;font-weight:700;color:{THEME['text_dark']};">{escape(step["label"])}</div>
              <div style="font-size:12px;color:{THEME['text_light']};margin-top:2px;">{escape(step.get("desc",""))}</div>
            </div>
          </div>
        </div>
        """
        if i < len(steps) - 1:
            steps_html += f"""
            <div style="text-align:center;padding:4px 0;">
              <span style="font-size:20px;color:{THEME['border']};">▼</span>
            </div>
            """

    return f"""
    <div class="card">
      <div class="title">{escape(data["title"])}</div>
      <div style="display:flex;flex-direction:column;gap:0;">
        {steps_html}
      </div>
    </div>
    """


def build_matrix(data):
    """
    矩阵/象限图。
    data: {
      "title": "标题",
      "x_label": "X轴标签", "y_label": "Y轴标签",
      "quadrants": [
        {"position": "tl|tr|bl|br", "label": "象限名", "items": ["项目1","项目2"], "color": "#667eea"}
      ]
    }
    """
    quads = {q["position"]: q for q in data["quadrants"]}

    def hex_to_rgba(hex_color, alpha=0.08):
        hex_color = hex_color.lstrip('#')
        if len(hex_color) == 3:
            hex_color = ''.join(c * 2 for c in hex_color)
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        return f"rgba({r},{g},{b},{alpha})"

    def quad_html(pos, default_label=""):
        q = quads.get(pos, {"label": default_label, "items": [], "color": THEME["text_muted"]})
        color = q.get("color", THEME["primary"])
        items = "".join(f'<div style="font-size:12px;color:{THEME["text"]};padding:2px 0;">• {escape(it)}</div>' for it in q.get("items", []))
        bg = hex_to_rgba(color, 0.08)
        return f"""
        <div style="flex:1;padding:16px;background:{bg};border-radius:8px;min-height:100px;">
          <div style="font-size:14px;font-weight:700;color:{color};margin-bottom:8px;">{escape(q["label"])}</div>
          {items}
        </div>
        """

    return f"""
    <div class="card">
      <div class="title">{escape(data["title"])}</div>
      <div style="position:relative;">
        <div style="text-align:center;font-size:12px;color:{THEME['text_muted']};margin-bottom:8px;">
          ↑ {escape(data.get("y_label",""))}
        </div>
        <div style="display:flex;gap:8px;margin-bottom:8px;">
          {quad_html("tl")}
          {quad_html("tr")}
        </div>
        <div style="display:flex;gap:8px;">
          {quad_html("bl")}
          {quad_html("br")}
        </div>
        <div style="text-align:center;font-size:12px;color:{THEME['text_muted']};margin-top:8px;">
          {escape(data.get("x_label",""))} →
        </div>
      </div>
    </div>
    """


def build_pyramid(data):
    """
    金字塔/层级图。
    data: {
      "title": "标题",
      "layers": [
        {"label": "顶层", "desc": "描述", "color": "#667eea"},
        {"label": "中间层", "desc": "描述"},
        {"label": "底层", "desc": "描述"}
      ]
    }
    从上到下，宽度递增。layers[0] 是塔尖。
    """
    layers = data["layers"]
    n = len(layers)
    layers_html = ""
    for i, layer in enumerate(layers):
        color = layer.get("color", THEME["primary"])
        width_pct = 40 + (60 * i // max(n - 1, 1))
        opacity = 1.0 - (i * 0.15)
        layers_html += f"""
        <div style="width:{width_pct}%;margin:0 auto;padding:14px 20px;
                    background:linear-gradient(135deg,{color},{color}cc);
                    border-radius:8px;text-align:center;opacity:{opacity};
                    margin-bottom:{4 if i < n - 1 else 0}px;">
          <div style="font-size:15px;font-weight:700;color:white;">{escape(layer["label"])}</div>
          <div style="font-size:12px;color:rgba(255,255,255,0.85);margin-top:2px;">
            {escape(layer.get("desc", ""))}</div>
        </div>
        """

    return f"""
    <div class="card">
      <div class="title">{escape(data["title"])}</div>
      <div style="display:flex;flex-direction:column;">
        {layers_html}
      </div>
    </div>
    """


def build_percentage(data):
    """
    百分比/进度条图。
    data: {
      "title": "标题",
      "bars": [
        {"label": "GPT-4", "value": 92, "unit": "%", "color": "#667eea"},
        {"label": "Claude 4", "value": 95, "unit": "%"},
        {"label": "Gemini 2", "value": 88, "unit": "%"}
      ],
      "footnote": "注释（可选）"
    }
    """
    bars = data["bars"]
    max_val = max(b.get("value", 0) for b in bars) if bars else 100
    bars_html = ""
    for bar in bars:
        color = bar.get("color", THEME["primary"])
        val = bar.get("value", 0)
        pct = min(100, val * 100 // max_val) if max_val else 0
        unit = bar.get("unit", "%")
        bars_html += f"""
        <div style="margin-bottom:16px;">
          <div style="display:flex;justify-content:space-between;margin-bottom:6px;">
            <span style="font-size:14px;font-weight:600;color:{THEME['text_dark']};">{escape(bar["label"])}</span>
            <span style="font-size:16px;font-weight:800;color:{color};font-family:Consolas,'SF Mono',monospace;">
              {escape(str(val))}{escape(unit)}</span>
          </div>
          <div style="height:12px;background:{THEME['bg']};border-radius:6px;overflow:hidden;
                      border:1px solid {THEME['border']};">
            <div style="height:100%;width:{pct}%;background:linear-gradient(90deg,{color},{color}cc);
                        border-radius:6px;"></div>
          </div>
        </div>
        """

    footnote = ""
    if data.get("footnote"):
        footnote = f"""
        <div style="margin-top:12px;font-size:12px;color:{THEME['text_muted']};text-align:center;
                    padding:8px;background:{THEME['bg']};border-radius:6px;">
          {escape(data["footnote"])}
        </div>
        """

    return f"""
    <div class="card">
      <div class="title">{escape(data["title"])}</div>
      {bars_html}
      {footnote}
    </div>
    """


BUILDERS = {
    "comparison": build_comparison,
    "timeline": build_timeline,
    "hub": build_hub,
    "datapanel": build_datapanel,
    "flowchart": build_flowchart,
    "matrix": build_matrix,
    "pyramid": build_pyramid,
    "percentage": build_percentage,
}


def render_to_html(chart_type, data):
    if chart_type not in BUILDERS:
        print(f"[ERROR] 不支持的图表类型: {chart_type}。支持: {', '.join(BUILDERS.keys())}")
        sys.exit(1)
    body_html = BUILDERS[chart_type](data)
    return f"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8"/>
<style>{BASE_STYLE}</style>
</head>
<body style="display:flex;justify-content:center;padding:16px;">
{body_html}
</body></html>"""


def html_to_png(html_content, output_path, scale=2):
    with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w", encoding="utf-8") as f:
        f.write(html_content)
        tmp_path = f.name

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(device_scale_factor=scale)
            page.goto(f"file://{tmp_path}", wait_until="networkidle")

            card = page.query_selector(".card")
            if card:
                card.screenshot(path=output_path)
            else:
                page.screenshot(path=output_path, full_page=True)

            browser.close()
        print(f"  ✅ 截图完成: {output_path} ({os.path.getsize(output_path)} bytes, {scale}x)")
    finally:
        os.unlink(tmp_path)


def main():
    parser = argparse.ArgumentParser(description="HTML+CSS 信息图生成器")
    parser.add_argument("--type", type=str, required=True, choices=BUILDERS.keys(),
                        help="图表类型: comparison/timeline/hub/datapanel/flowchart/matrix")
    parser.add_argument("--data", type=str, required=True, help="JSON 数据文件路径，或直接传 JSON 字符串")
    parser.add_argument("--output", type=str, required=True, help="输出 PNG 文件路径")
    parser.add_argument("--scale", type=int, default=2, help="截图缩放倍数（默认2x高清）")
    parser.add_argument("--html-only", action="store_true", help="只输出 HTML 不截图")
    args = parser.parse_args()

    if os.path.isfile(args.data):
        with open(args.data, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        try:
            data = json.loads(args.data)
        except json.JSONDecodeError:
            print(f"[ERROR] 无法解析 JSON: {args.data}")
            sys.exit(1)

    print(f"📊 生成信息图: type={args.type}")
    html = render_to_html(args.type, data)

    if args.html_only:
        html_path = args.output.replace(".png", ".html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"  ✅ HTML 已保存: {html_path}")
        return

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    html_to_png(html, args.output, args.scale)


if __name__ == "__main__":
    main()

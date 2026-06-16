#!/usr/bin/env python3
"""
generate_report.py - 将诊断结果渲染为 HTML 报告

Usage:
    python generate_report.py --input diagnosis.json --output report.html
    python generate_report.py --input diagnosis.json --template ./assets/report-template.html

diagnosis.json format:
{
    "candidate": "张三",
    "target_role": "高级产品经理",
    "persona": "LISA",
    "persona_desc": "综合型 HR，8 年经验",
    "overall_score": 7.2,
    "inner_monologue": "...",
    "highlights": ["...", "..."],
    "must_fix": [{"issue": "...", "before": "...", "after": "..."}],
    "improvements": ["..."],
    "scores": {
        "content": 8.0,
        "structure": 7.0,
        "expression": 6.0,
        "jd_match": 7.0,
        "risk": 8.0
    },
    "sending_advice": ["..."]
}
"""

import sys
import json
import argparse
import html
from pathlib import Path
from typing import Dict, Any


def render_report(data: Dict[str, Any], template_path: Path) -> str:
    """根据数据 + 模板渲染报告"""
    if not template_path.exists():
        # fallback 到内联简单模板
        return _render_simple(data)

    template = template_path.read_text(encoding="utf-8")

    # 准备替换值
    candidate = html.escape(data.get("candidate", "未提供"))
    target_role = html.escape(data.get("target_role", "未提供"))
    persona = html.escape(data.get("persona", "LISA"))
    persona_desc = html.escape(data.get("persona_desc", "综合型 HR，8 年经验"))
    overall = data.get("overall_score", 0)
    monologue = html.escape(data.get("inner_monologue", ""))

    highlights = data.get("highlights", [])
    must_fix = data.get("must_fix", [])
    improvements = data.get("improvements", [])
    scores = data.get("scores", {})
    advice = data.get("sending_advice", [])

    # 渲染列表
    highlights_html = "\n".join(f'<li>{html.escape(h)}</li>' for h in highlights)
    improvements_html = "\n".join(f'<li>{html.escape(i)}</li>' for i in improvements)
    advice_html = "\n".join(f'<li>{html.escape(a)}</li>' for a in advice)

    # 渲染 must_fix（含改写前后对比）
    must_fix_html_parts = []
    for idx, item in enumerate(must_fix, 1):
        issue = html.escape(item.get("issue", ""))
        before = html.escape(item.get("before", ""))
        after = html.escape(item.get("after", ""))
        must_fix_html_parts.append(f'''
        <div class="must-fix-item">
            <h4>⚠️ 问题 {idx}：{issue}</h4>
            <div class="rewrite">
                <div class="before">
                    <div class="label">❌ 改写前</div>
                    <pre>{before}</pre>
                </div>
                <div class="arrow">→</div>
                <div class="after">
                    <div class="label">✅ 改写后</div>
                    <pre>{after}</pre>
                </div>
            </div>
        </div>
        ''')
    must_fix_html = "\n".join(must_fix_html_parts)

    # 渲染评分雷达（用 SVG 简单实现）
    radar_svg = _render_radar_svg(scores)

    # 替换占位符
    template = template.replace("{{candidate}}", candidate)
    template = template.replace("{{target_role}}", target_role)
    template = template.replace("{{persona}}", persona)
    template = template.replace("{{persona_desc}}", persona_desc)
    template = template.replace("{{overall_score}}", str(overall))
    template = template.replace("{{monologue}}", monologue)
    template = template.replace("{{highlights}}", highlights_html)
    template = template.replace("{{must_fix}}", must_fix_html)
    template = template.replace("{{improvements}}", improvements_html)
    template = template.replace("{{advice}}", advice_html)
    template = template.replace("{{radar_svg}}", radar_svg)
    template = template.replace("{{date}}", html.escape(data.get("date", "")))

    return template


def _render_radar_svg(scores: Dict[str, float]) -> str:
    """渲染 5 维评分雷达图（SVG）"""
    if not scores:
        return "<p style='text-align:center;color:#999'>未提供评分数据</p>"

    labels_map = {
        "content": "内容质量",
        "structure": "结构清晰",
        "expression": "表达专业",
        "jd_match": "JD 匹配",
        "risk": "风险扫描",
    }

    import math
    cx, cy = 200, 200
    r_max = 150
    n = len(labels_map)
    points = []
    label_pos = []

    for i, (key, label) in enumerate(labels_map.items()):
        score = float(scores.get(key, 0))
        angle = -math.pi / 2 + 2 * math.pi * i / n
        x = cx + r_max * score / 10 * math.cos(angle)
        y = cy + r_max * score / 10 * math.sin(angle)
        points.append(f"{x:.1f},{y:.1f}")
        lx = cx + (r_max + 30) * math.cos(angle)
        ly = cy + (r_max + 30) * math.sin(angle)
        label_pos.append((label, score, lx, ly, x, y))

    # 网格层
    grid_layers = ""
    for level in [0.2, 0.4, 0.6, 0.8, 1.0]:
        grid_points = []
        for i in range(n):
            angle = -math.pi / 2 + 2 * math.pi * i / n
            x = cx + r_max * level * math.cos(angle)
            y = cy + r_max * level * math.sin(angle)
            grid_points.append(f"{x:.1f},{y:.1f}")
        grid_layers += f'<polygon points="{" ".join(grid_points)}" fill="none" stroke="#e0e0e0" stroke-width="1" />\n'

    # 轴线
    axis_lines = ""
    for i in range(n):
        angle = -math.pi / 2 + 2 * math.pi * i / n
        x = cx + r_max * math.cos(angle)
        y = cy + r_max * math.sin(angle)
        axis_lines += f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="#d0d0d0" stroke-width="1" />\n'

    # 数据多边形
    data_polygon = f'<polygon points="{" ".join(points)}" fill="rgba(33,150,243,0.3)" stroke="#2196f3" stroke-width="2" />'

    # 标签
    label_html = ""
    for label, score, lx, ly, dx, dy in label_pos:
        label_html += f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" font-size="14" font-weight="bold" fill="#333">{label}</text>\n'
        label_html += f'<text x="{lx:.1f}" y="{ly+18:.1f}" text-anchor="middle" font-size="12" fill="#2196f3">{score}/10</text>\n'

    return f'''
    <svg viewBox="0 0 400 400" width="400" height="400" xmlns="http://www.w3.org/2000/svg" class="radar-chart">
        {grid_layers}
        {axis_lines}
        {data_polygon}
        {label_html}
    </svg>
    '''


def _render_simple(data: Dict[str, Any]) -> str:
    """简单 fallback 模板（无外部 HTML 文件时）"""
    candidate = html.escape(data.get("candidate", "未提供"))
    overall = data.get("overall_score", 0)
    monologue = html.escape(data.get("inner_monologue", ""))
    highlights = "<br>".join(html.escape(h) for h in data.get("highlights", []))
    advice = "<br>".join(html.escape(a) for a in data.get("sending_advice", []))

    return f'''<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>简历诊断报告 - {candidate}</title>
<style>
body {{ font-family: -apple-system, sans-serif; max-width: 800px; margin: 40px auto; padding: 20px; }}
h1 {{ color: #333; }}
.score {{ font-size: 48px; color: #2196f3; font-weight: bold; }}
</style></head>
<body>
<h1>简历诊断报告 - {candidate}</h1>
<p class="score">{overall}/10</p>
<h2>HR 内心戏</h2>
<p>{monologue}</p>
<h2>亮点</h2>
<p>{highlights}</p>
<h2>投递建议</h2>
<p>{advice}</p>
</body></html>'''


def main():
    parser = argparse.ArgumentParser(description="Render diagnosis report as HTML")
    parser.add_argument("--input", "-i", required=True, help="Input diagnosis JSON file")
    parser.add_argument("--output", "-o", default="report.html", help="Output HTML file path")
    parser.add_argument("--template", "-t", default="../assets/report-template.html", help="HTML template path")
    args = parser.parse_args()

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))

    template_path = Path(args.template)
    if not template_path.is_absolute():
        # 相对路径，相对脚本所在目录
        template_path = (Path(__file__).parent / template_path).resolve()

    html_content = render_report(data, template_path)

    output_path = Path(args.output)
    output_path.write_text(html_content, encoding="utf-8")
    print(f"✅ 报告已生成：{output_path.absolute()}")


if __name__ == "__main__":
    main()

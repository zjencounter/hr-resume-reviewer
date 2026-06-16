#!/usr/bin/env python3
"""
analyze_resume.py - 结构化解析简历文本

将用户粘贴的简历文本解析为结构化 JSON，输出到 stdout。
供 HR Resume Reviewer skill 在 review 前快速提取信息。

Usage:
    python analyze_resume.py < resume.txt
    python analyze_resume.py --input resume.txt
    cat resume.txt | python analyze_resume.py

Output: JSON object with fields:
    basics: {name, contact, target_role, years_of_experience}
    education: [{school, major, degree, period, gpa, honors, courses}]
    work: [{company, title, period, description_bullets}]
    projects: [{name, role, period, description}]
    skills: {hard, soft, languages, certificates}
    self_evaluation: str
    raw_text: str
    stats: {char_count, line_count, has_contact, has_target_role, ...}
"""

import sys
import json
import re
from typing import Dict, List, Any


# ============== 工具函数 ==============

def _safe_text(text: str) -> str:
    """归一化空白字符"""
    return re.sub(r"\s+", " ", text or "").strip()


def _extract_email(text: str) -> str:
    m = re.search(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", text)
    return m.group(0) if m else ""


def _extract_phone(text: str) -> str:
    """匹配大陆 11 位手机号、固话、+86"""
    patterns = [
        r"(?<!\d)(?:\+?86[-\s]?)?1[3-9]\d{9}(?!\d)",
        r"(?<!\d)\d{3,4}-\d{7,8}(?!\d)",
    ]
    for p in patterns:
        m = re.search(p, text)
        if m:
            return m.group(0)
    return ""


def _extract_years(text: str) -> int:
    """从「5 年经验 / 5+ years / 工作年限：5」中提取数字

    按优先级匹配：
    1. 求职意向附近的年限（最准确）
    2. 自我评价中的「X 年 X 经验」
    3. 5+ years 这种英文
    """
    patterns = [
        r"(\d+)\s*年\s*(?:经验|工作|以上|互联网|行业|产品|开发|运营|设计|HR|教学|销售|管理|从业)",
        r"(\d+)\s*\+?\s*years?",
        r"工作年限[:：\s]*(\d+)",
        r"从业[:：\s]*(\d+)\s*年",
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            return int(m.group(1))
    return 0


def _extract_target_role(text: str) -> str:
    """从「求职意向：XX / 目标岗位：XX / 期望岗位：XX」中提取"""
    patterns = [
        r"(?:求职意向|目标岗位|期望岗位|应聘岗位|意向岗位|目标职位|期望职位)[:：\s]*([^\n\r,，;；]{2,30})",
    ]
    for p in patterns:
        m = re.search(p, text)
        if m:
            return _safe_text(m.group(1))
    return ""


# ============== 分块 ==============

SECTION_PATTERNS = {
    "education": r"(?:教育背景|教育经历|学历|教育|EDUCATION)",
    "work": r"(?:工作经历|工作经验|工作|Employment|Work Experience|职业经历)",
    "project": r"(?:项目经验|项目经历|项目|Project)",
    "skill": r"(?:专业技能|技能|技术栈|Skills?|个人技能)",
    "self_eval": r"(?:自我评价|个人评价|个人简介|自我介绍|Summary|About Me)",
    "award": r"(?:获奖|荣誉|奖项|Awards?|证书|Certifications?)",
}


def _split_sections(text: str) -> Dict[str, str]:
    """按大标题分块"""
    lines = text.splitlines()
    sections: Dict[str, List[str]] = {"header": []}
    current = "header"
    for line in lines:
        stripped = line.strip()
        matched = None
        for key, pat in SECTION_PATTERNS.items():
            if re.match(pat, stripped) and len(stripped) <= 20:
                matched = key
                break
        if matched:
            current = matched
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


# ============== 解析教育背景 ==============

def _parse_education(text: str) -> List[Dict[str, str]]:
    """从教育块提取学校、专业、学历、时间、GPA、奖项、课程

    识别多种格式：
    1. 单行格式：学校 | 专业 | 学历 | GPA
    2. 多行格式：学校 + 各字段分行写
    """
    items: List[Dict[str, str]] = []
    if not text:
        return items

    lines = [l.strip() for l in text.splitlines() if l.strip()]
    current: Dict[str, str] | None = None

    school_keywords = r"(大学|学院|学校|Institute|University|College|School)"
    period_re = re.compile(r"(\d{4}[\.\-/年]\s*\d{1,2}\s*[月]?\s*[-到至~]\s*(?:\d{4}[\.\-/年]\s*\d{1,2}\s*[月]?|至今|present|now))", re.IGNORECASE)

    def flush():
        nonlocal current
        if current is not None and (current.get("school") or current.get("major")):
            items.append(current)
        current = None

    for line in lines:
        # 学校行
        if re.search(school_keywords, line):
            flush()
            current = {"school": line, "major": "", "degree": "", "period": "", "gpa": "", "honors": "", "courses": ""}
            # 同行可能含专业/学历/GPA/时间（用 | 或 ， 分隔）
            parts = [p.strip() for p in re.split(r"[|｜,，;；]", line) if p.strip()]
            if len(parts) > 1:
                current["school"] = parts[0]
                for p in parts[1:]:
                    if re.search(r"(本科|硕士|博士|研究生|大专|MBA|PhD|Bachelor|Master|Doctor)", p):
                        current["degree"] = p
                    elif re.search(r"(GPA|绩点)", p, re.IGNORECASE):
                        current["gpa"] = p
                    elif period_re.search(p):
                        current["period"] = p
                    elif not current.get("major"):
                        current["major"] = p
            continue

        if current is None:
            continue

        # 后续行
        if re.search(r"(本科|硕士|博士|研究生|大专|MBA|PhD|Bachelor|Master|Doctor)", line):
            current["degree"] = line
        elif re.search(r"(GPA|绩点)", line, re.IGNORECASE):
            current["gpa"] = line
        elif period_re.search(line):
            current["period"] = line
        elif "奖学金" in line or "honor" in line.lower() or "优秀" in line or "三好" in line:
            current["honors"] = (current.get("honors", "") + "; " + line).strip("; ")
        elif "课程" in line or re.search(r"[\u4e00-\u9fa5]{4,}.*[（(]?\d{2,3}[)）]?", line):
            # 课程行：含中文+分数
            if not current.get("major"):
                current["major"] = line
            else:
                current["courses"] = (current.get("courses", "") + "; " + line).strip("; ")
        else:
            # 普通行：可能是专业
            if not current.get("major"):
                current["major"] = line

    flush()
    return items


# ============== 解析工作经历 ==============

def _parse_work(text: str) -> List[Dict[str, str]]:
    """从工作块提取公司、职位、时间、描述

    识别两种格式：
    1. 同行带时间：产品经理 | 字节跳动  2022.07 - 至今
    2. 上下行分离：产品经理 | 字节跳动  /  2022.07 - 至今
    """
    items: List[Dict[str, str]] = []
    if not text:
        return items

    lines = [l.rstrip() for l in text.splitlines()]
    current: Dict[str, str] | None = None
    desc_buffer: List[str] = []
    pending_header: Dict[str, str] | None = None  # 暂存"职位|公司"等头部

    period_re = re.compile(r"(\d{4}[\.\-/年]\s*\d{1,2}\s*[月]?\s*[-到至~]\s*(?:\d{4}[\.\-/年]\s*\d{1,2}\s*[月]?|至今|present|now))", re.IGNORECASE)
    bullet_re = re.compile(r"^\s*[-•·●]|\d+[.、)]")
    header_sep_re = re.compile(r"[|·•/／]")

    def flush():
        nonlocal current, desc_buffer, pending_header
        if current is not None:
            if desc_buffer:
                current["description"] = "\n".join(desc_buffer).strip()
            if current.get("company") or current.get("title") or current.get("description"):
                items.append(current)
        current = None
        desc_buffer = []
        pending_header = None

    def is_header_line(stripped: str) -> bool:
        """判断这行是否像"职位|公司"形式的头部行"""
        if not stripped or len(stripped) > 60:
            return False
        if not header_sep_re.search(stripped):
            return False
        # 必须有非分隔符的实质内容
        parts = [p.strip() for p in re.split(r"[|·•/／,，]", stripped) if p.strip()]
        if len(parts) < 2:
            return False
        # 至少 1 个部分包含中文字符
        if not any(re.search(r"[\u4e00-\u9fa5A-Za-z]", p) for p in parts):
            return False
        # 不以动词开头（避免把描述行误判）
        first = parts[0]
        if first.startswith(("负责", "参与", "协助", "完成", "主导", "做", "写", "通过", "基于", "推动", "独立", "作为")):
            return False
        return True

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        period_match = period_re.search(stripped)

        if period_match:
            # 时间行：先处理 pending_header，再 flush，再创建 current
            period_str = period_match.group(0)
            other_part = stripped.replace(period_str, "").strip(" -|·•,")

            if pending_header:
                if not other_part:
                    other_part = pending_header.get("raw", "")
                else:
                    other_part = pending_header.get("raw", "") + " " + other_part
                pending_header = None

            flush()

            parts = [p.strip() for p in re.split(r"[\|·•/／,，]", other_part) if p.strip()]
            current = {
                "period": period_str,
                "company": parts[1] if len(parts) >= 2 else (parts[0] if parts else ""),
                "title": parts[0] if parts else "",
                "description": "",
            }
            desc_buffer = []
        elif is_header_line(stripped):
            # 新的"职位|公司"行
            if current is None:
                # 在时间之前，暂存
                pending_header = {"raw": stripped}
            elif current.get("description") or (current.get("company") and current.get("title")):
                # 上一段已有内容 或 company/title 已填，这行是下一段的开头
                flush()
                pending_header = {"raw": stripped}
            else:
                # current 还在初始化阶段，补全 company/title
                parts = [p.strip() for p in re.split(r"[\|·•/／,，]", stripped) if p.strip()]
                if len(parts) >= 2:
                    current["title"] = parts[0]
                    current["company"] = parts[1]
                elif not current.get("title"):
                    current["title"] = parts[0] if parts else stripped
        elif bullet_re.match(stripped):
            if current is None:
                desc_buffer.append(bullet_re.sub("", stripped).strip())
            else:
                desc_buffer.append(bullet_re.sub("", stripped).strip())
        elif current is None:
            # 时间之前出现的、不是 header 的行
            if len(stripped) <= 30 and not stripped.startswith(("负责", "参与", "协助", "完成", "主导", "做", "写", "通过", "基于", "推动", "独立", "作为")):
                pending_header = {"raw": stripped}
            else:
                desc_buffer.append(stripped)
        else:
            desc_buffer.append(stripped)

    flush()
    return items


# ============== 解析项目 ==============

def _parse_projects(text: str) -> List[Dict[str, str]]:
    """从项目块提取项目名、角色、时间、描述

    识别两种格式：
    1. 同行带时间：项目名（团队 X 人）  2023.03 - 2023.09
    2. 上下行分离：项目名（团队 X 人）  /  2023.03 - 2023.09
    """
    items: List[Dict[str, str]] = []
    if not text:
        return items

    lines = [l.rstrip() for l in text.splitlines()]
    current: Dict[str, str] | None = None
    desc_buffer: List[str] = []
    pending_header: Dict[str, str] | None = None
    period_re = re.compile(r"(\d{4}[\.\-/年]\s*\d{1,2}\s*[月]?\s*[-到至~]\s*(?:\d{4}[\.\-/年]\s*\d{1,2}\s*[月]?|至今|present|now))", re.IGNORECASE)
    bullet_re = re.compile(r"^\s*[-•·●]|\d+[.、)]")

    def flush():
        nonlocal current, desc_buffer, pending_header
        if current is not None:
            if desc_buffer:
                current["description"] = "\n".join(desc_buffer).strip()
            if current.get("name") or current.get("description"):
                items.append(current)
        current = None
        desc_buffer = []
        pending_header = None

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        period_match = period_re.search(stripped)
        if period_match:
            period_str = period_match.group(0)
            other_part = stripped.replace(period_str, "").strip(" -|·•,")
            if pending_header and not other_part:
                other_part = pending_header.get("raw", "")
                pending_header = None
            elif pending_header:
                other_part = pending_header.get("raw", "") + " " + other_part
                pending_header = None
            flush()
            # 用括号内提取 role：项目名（团队 X 人，任负责人）
            full_name = other_part.strip()
            role_match = re.search(r"[（(](.*?)[）)]", full_name)
            role = role_match.group(1) if role_match else ""
            name = re.sub(r"[（(].*?[）)]", "", full_name).strip()
            current = {
                "name": name,
                "role": role,
                "period": period_str,
                "description": "",
            }
            desc_buffer = []
        elif bullet_re.match(stripped):
            if current is None:
                desc_buffer.append(bullet_re.sub("", stripped).strip())
            else:
                desc_buffer.append(bullet_re.sub("", stripped).strip())
        elif current is None:
            pending_header = {"raw": stripped}
        else:
            # 已有 current 且这行像新项目开头（"项目名 | 角色"）时，flush 并开新段
            if "|" in stripped and len(stripped) <= 80:
                flush()
                pending_header = {"raw": stripped}
            else:
                desc_buffer.append(stripped)

    flush()
    return items


# ============== 解析技能 ==============

def _parse_skills(text: str) -> Dict[str, List[str]]:
    """从技能块分类提取技能"""
    result: Dict[str, List[str]] = {"hard": [], "soft": [], "languages": [], "certificates": [], "other": []}
    if not text:
        return result

    # 常见分类关键词
    category_map = {
        "hard": r"(?:编程语言|技术栈|技术|工具|框架|开发|语言能力|语言|计算机|专业技能|技术能力)",
        "soft": r"(?:软技能|通用能力|个人能力|素质)",
        "languages": r"(?:语言|英语|日语|法语|外语|英文|外语水平)",
        "certificates": r"(?:证书|资质|认证|Certif)",
    }

    lines = [l.strip() for l in text.splitlines() if l.strip()]
    current_cat = "hard"
    for line in lines:
        # 检测分类标签
        new_cat = None
        for cat, pat in category_map.items():
            if re.match(pat, line) and len(line) <= 15:
                new_cat = cat
                break
        if new_cat:
            current_cat = new_cat
            continue
        # 拆分逗号、顿号、分号
        items = re.split(r"[,，;；/／、]", line)
        # 去掉分类前缀（如「编程语言：Python、Java」）
        items = [re.sub(r"^[^:：]+[:：]\s*", "", x).strip() for x in items if x.strip()]
        result[current_cat].extend(items)

    # 清理空值
    for k in list(result.keys()):
        result[k] = [x for x in result[k] if x and len(x) < 50]
    return result


# ============== 统计 ==============

def _compute_stats(text: str, sections: Dict[str, str], work: List[Dict], skills: Dict) -> Dict[str, Any]:
    """计算简历统计信息"""
    char_count = len(text)
    line_count = len([l for l in text.splitlines() if l.strip()])

    # 量化数据条数
    quant_re = re.compile(r"\d+(?:\.\d+)?\s*(?:%|％|万|w|W|k|K|亿|倍|个|人|家|条|次|天|月|年|岁|分)?")
    quant_count = len(quant_re.findall(text))

    # 弱动词
    weak_verbs = ["参与了", "协助了", "负责了", "参与了", "了解了", "知道了"]
    weak_count = sum(text.count(v) for v in weak_verbs)

    # 工作年限
    years = _extract_years(text)

    # 联系方式
    has_phone = bool(_extract_phone(text))
    has_email = bool(_extract_email(text))
    has_target_role = bool(_extract_target_role(text))

    return {
        "char_count": char_count,
        "line_count": line_count,
        "quant_count": quant_count,
        "weak_verb_count": weak_count,
        "years_of_experience": years,
        "work_count": len(work),
        "has_phone": has_phone,
        "has_email": has_email,
        "has_target_role": has_target_role,
        "skill_count": sum(len(v) for v in skills.values()),
        "has_self_evaluation": bool(sections.get("self_eval")),
        "has_education": bool(sections.get("education")),
        "has_work": bool(sections.get("work")),
    }


# ============== 主流程 ==============

def analyze(text: str) -> Dict[str, Any]:
    text = (text or "").strip()
    sections = _split_sections(text)

    # 基础信息
    header_text = sections.get("header", "")
    basics = {
        "name": _safe_text(header_text.splitlines()[0]) if header_text else "",
        "contact": _extract_phone(text),
        "email": _extract_email(text),
        "target_role": _extract_target_role(text),
        "years_of_experience": _extract_years(text),
    }

    return {
        "basics": basics,
        "education": _parse_education(sections.get("education", "")),
        "work": _parse_work(sections.get("work", "")),
        "projects": _parse_projects(sections.get("project", "")),
        "skills": _parse_skills(sections.get("skill", "")),
        "self_evaluation": sections.get("self_eval", "").strip(),
        "raw_text": text,
        "stats": _compute_stats(text, sections, _parse_work(sections.get("work", "")), _parse_skills(sections.get("skill", ""))),
    }


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Parse resume text into structured JSON")
    parser.add_argument("--input", "-i", help="Input file path (default: stdin)")
    args = parser.parse_args()

    if args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            text = f.read()
    else:
        text = sys.stdin.read()

    result = analyze(text)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

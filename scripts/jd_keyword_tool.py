"""
JD 关键词提取器 - 从 JD 中提取硬技能/软技能/经验/学历等关键词
并与简历文本对比，给出匹配度评分
"""
import re
from typing import Dict, List, Set, Tuple
from collections import Counter

# 硬技能词库（按类别）
HARD_SKILLS = {
    "编程语言": ["Python", "Java", "Go", "C++", "C#", "JavaScript", "TypeScript", "Ruby",
              "PHP", "Rust", "Swift", "Kotlin", "Scala", "R", "MATLAB", "SQL"],
    "前端": ["React", "Vue", "Angular", "HTML", "CSS", "Webpack", "Vite", "Next.js",
          "Redux", "TypeScript", "Sass", "Less", "Tailwind"],
    "后端": ["Spring", "Spring Boot", "Django", "Flask", "FastAPI", "Express", "NestJS",
          "Gin", "Node.js", ".NET", "Microservices", "微服务", "REST", "GraphQL", "gRPC"],
    "数据库": ["MySQL", "PostgreSQL", "MongoDB", "Redis", "Elasticsearch", "ClickHouse",
            "TiDB", "Oracle", "SQL Server", "HBase", "Cassandra", "Kafka", "RabbitMQ"],
    "云/运维": ["AWS", "Azure", "GCP", "阿里云", "腾讯云", "华为云", "Docker", "Kubernetes",
             "K8s", "Terraform", "Jenkins", "GitLab CI", "Prometheus", "Grafana", "Linux"],
    "数据/AI": ["Hadoop", "Spark", "Flink", "Hive", "Presto", "Airflow", "Tableau", "Power BI",
             "TensorFlow", "PyTorch", "Scikit-learn", "Pandas", "NumPy", "机器学习",
             "深度学习", "NLP", "LLM", "RAG", "推荐系统"],
    "设计": ["Figma", "Sketch", "Photoshop", "Illustrator", "Premiere", "After Effects",
          "Axure", "墨刀", "Principle", "XD"],
    "办公": ["Excel", "PowerPoint", "Word", "Visio", "Xmind", "Notion", "飞书", "钉钉", "企微"],
    "机械/制造": ["AutoCAD", "SolidWorks", "CATIA", "Pro/E", "UG", "ANSYS", "ABAQUS",
              "MATLAB", "有限元", "CAE", "CAM", "CNC", "PLC"],
    "产品/运营": ["Axure", "墨刀", "Figma", "SQL", "Tableau", "用户增长", "A/B Test",
              "数据分析", "产品设计", "PRD", "用户调研", "竞品分析", "GMV", "DAU", "MAU"],
}

# 软技能/通用能力词
SOFT_SKILLS = [
    "沟通能力", "团队协作", "抗压", "责任心", "学习能力", "执行力", "主动",
    "owner 意识", "自驱", "产品思维", "业务理解", "逻辑清晰", "推动力",
    "跨部门协作", "项目管理", "时间管理", "结果导向"
]

# 经验关键词
EXPERIENCE_KEYWORDS = [
    "年以上", "年以上经验", "经验", "经历", "实习", "应届", "校招",
    "3 年", "5 年", "2 年", "1 年", "有经验", "优先"
]

# 学历关键词
EDUCATION_KEYWORDS = {
    "985": ["985", "C9", "清华", "北大", "复旦", "交大", "浙大", "中科大", "哈工大", "西交", "南大"],
    "211": ["211", "985", "重点大学"],
    "硕士": ["硕士", "研究生", "Master", "MSc", "PhD", "博士", "MBA"],
    "本科": ["本科", "学士", "Bachelor"],
}

# 行业关键词
INDUSTRY_KEYWORDS = [
    "互联网", "电商", "金融", "银行", "证券", "保险", "教育", "医疗", "游戏",
    "广告", "营销", "零售", "物流", "制造业", "汽车", "新能源", "半导体",
    "AI", "人工智能", "SaaS", "ToB", "ToC", "出海", "跨境电商"
]


def extract_jd_keywords(jd_text: str) -> Dict[str, List[str]]:
    """从 JD 文本中提取关键词，按类别分类"""
    result = {
        "hard_skills": [],
        "soft_skills": [],
        "experience": [],
        "education": [],
        "industry": [],
    }

    # 硬技能
    found_hard = set()
    for category, skills in HARD_SKILLS.items():
        for skill in skills:
            if skill.lower() in jd_text.lower():
                found_hard.add(skill)
    result["hard_skills"] = sorted(found_hard)

    # 软技能
    for soft in SOFT_SKILLS:
        if soft in jd_text:
            result["soft_skills"].append(soft)

    # 经验
    exp_pattern = r"(\d+)\s*年(以上)?(经验|工作|相关)?|应届|校招|社招"
    for m in re.finditer(exp_pattern, jd_text):
        result["experience"].append(m.group(0))

    # 学历
    for level, keywords in EDUCATION_KEYWORDS.items():
        for kw in keywords:
            if kw in jd_text:
                result["education"].append(level)
                break  # 一个 level 只加一次

    # 行业
    for ind in INDUSTRY_KEYWORDS:
        if ind in jd_text:
            result["industry"].append(ind)

    return result


def compute_match_score(jd_text: str, resume_text: str) -> Dict:
    """
    计算 JD 与简历的匹配度
    返回：
    - overall_score: 0-100
    - category_scores: 各类别匹配详情
    - missing: 简历中缺失的关键技能
    """
    jd_kws = extract_jd_keywords(jd_text)
    resume_lower = resume_text.lower()

    # 计算各类别匹配
    category_scores = {}

    # 硬技能匹配（权重 50%）
    if jd_kws["hard_skills"]:
        matched = [s for s in jd_kws["hard_skills"] if s.lower() in resume_lower]
        missing = [s for s in jd_kws["hard_skills"] if s.lower() not in resume_lower]
        score = len(matched) / len(jd_kws["hard_skills"]) * 100
        category_scores["hard_skills"] = {
            "score": round(score, 1),
            "matched": matched,
            "missing": missing,
            "total_in_jd": len(jd_kws["hard_skills"]),
        }

    # 软技能匹配（权重 15%）
    if jd_kws["soft_skills"]:
        matched = [s for s in jd_kws["soft_skills"] if s in resume_text]
        missing = [s for s in jd_kws["soft_skills"] if s not in resume_text]
        score = len(matched) / len(jd_kws["soft_skills"]) * 100
        category_scores["soft_skills"] = {
            "score": round(score, 1),
            "matched": matched,
            "missing": missing,
            "total_in_jd": len(jd_kws["soft_skills"]),
        }

    # 经验匹配（权重 20%）
    if jd_kws["experience"]:
        has_exp_keywords = any(kw in resume_text for kw in ["工作", "实习", "项目", "经历"])
        category_scores["experience"] = {
            "score": 80 if has_exp_keywords else 40,
            "matched": jd_kws["experience"][:3],
            "jd_requires": jd_kws["experience"],
        }

    # 学历匹配（权重 10%）
    if jd_kws["education"]:
        edu_match = False
        for level in jd_kws["education"]:
            if level in ["硕士", "PhD"] and ("硕士" in resume_text or "研究生" in resume_text or "PhD" in resume_text or "博士" in resume_text):
                edu_match = True
            elif level in ["本科", "学士"] and ("本科" in resume_text or "学士" in resume_text or "大学" in resume_text):
                edu_match = True
        category_scores["education"] = {
            "score": 90 if edu_match else 50,
            "matched": [level for level in jd_kws["education"] if level not in []],
            "jd_requires": jd_kws["education"],
        }

    # 行业匹配（权重 5%）
    if jd_kws["industry"]:
        matched = [s for s in jd_kws["industry"] if s in resume_text]
        score = len(matched) / len(jd_kws["industry"]) * 100
        category_scores["industry"] = {
            "score": round(score, 1),
            "matched": matched,
            "missing": [s for s in jd_kws["industry"] if s not in resume_text],
        }

    # 加权总分
    weights = {
        "hard_skills": 0.50,
        "experience": 0.20,
        "soft_skills": 0.15,
        "education": 0.10,
        "industry": 0.05,
    }
    overall = 0
    for cat, w in weights.items():
        if cat in category_scores:
            overall += category_scores[cat]["score"] * w
    overall = round(overall, 1)

    # 整合所有缺失项
    all_missing = []
    for cat_data in category_scores.values():
        if "missing" in cat_data:
            all_missing.extend(cat_data["missing"])

    return {
        "overall_score": overall,
        "category_scores": category_scores,
        "jd_keywords": jd_kws,
        "missing_keywords": all_missing,
        "matched_count": sum(len(d.get("matched", [])) for d in category_scores.values()),
        "missing_count": len(all_missing),
    }


if __name__ == "__main__":
    # 测试
    sample_jd = """
    高级产品经理（AI 方向）

    职责：
    - 负责 AI 产品规划，主导从 0 到 1 的产品设计
    - 协调算法/工程/设计 3 方资源，推动产品上线
    - 通过数据分析（A/B Test）验证产品假设

    要求：
    - 3 年以上产品经验，有 SaaS 行业背景优先
    - 985/211 本科及以上
    - 熟悉 Python、SQL、Tableau
    - 良好的沟通能力和跨部门协作能力
    """

    sample_resume = """
    产品经理 | 5 年经验
    985 本科，211 硕士
    熟悉 SQL、Python、Tableau
    主导过电商平台 0 到 1 搭建
    """

    result = compute_match_score(sample_jd, sample_resume)
    import json
    print(json.dumps(result, ensure_ascii=False, indent=2))

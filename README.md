# 📋 HR Resume Reviewer
![GitHub stars](https://img.shields.io/github/stars/zjencounter/hr-resume-reviewer?style=social)
![GitHub release](https://img.shields.io/github/v/release/zjencounter/hr-resume-reviewer)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

> 一个让 WorkBuddy 化身影资深 HR，从招聘者视角点评用户简历的 Skill。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![WorkBuddy Skill](https://img.shields.io/badge/WorkBuddy-Skill-blue.svg)](https://www.codebuddy.cn)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8+-green.svg)](https://www.python.org/)

## ✨ 它能做什么

把你的简历贴给 WorkBuddy，它会：

- 🎭 **化身资深 HR** — 默认 8 年经验 LISA，可切换大厂 / 外企 / 创业 / 国企人设
- 👁️ **模拟 6 秒扫描** — 输出"HR 内心戏"，告诉你简历在前 6-8 秒被看到什么
- 📊 **5 维度评分** — 内容质量 / 结构清晰 / 表达专业 / JD 匹配 / 风险扫描
- ✍️ **具体改写建议** — 不是空话"要量化"，而是给"改写前 → 改写后"对比
- 🎯 **JD 匹配分析** — 贴上目标岗位 JD，自动算匹配度
- 📄 **可导出 HTML 报告** — 一键生成可视化报告

## 🎬 典型使用场景

> "帮我看看这份简历有什么问题"

> "投了几家都没回应，HR 看到我的简历会有什么想法？"

> "我想投字节的产品岗，能帮我模拟一下 HR 视角吗？"

> "这是我的简历，帮我用外企 HR 的标准点评一下"

## 📦 安装

将本仓库放在 WorkBuddy 的 skills 目录中：

```bash
# 用户级（推荐）
cp -r hr-resume-reviewer ~/.workbuddy/skills/

# 或项目级
cp -r hr-resume-reviewer .workbuddy/skills/
```

安装后，WorkBuddy 会自动识别。当用户提到"简历点评"、"HR 视角"等关键词时触发。

## 🚀 快速上手

### 1. 对话中直接使用

```
用户：帮我看看这份简历
[粘贴简历内容]

WorkBuddy（以 LISA 视角）：
🎭 HR 内心戏：这位候选人是 5 年产品经理，最近一段经历亮点不突出...
📊 整体评分：7.2/10
✅ 亮点：...
⚠️ 必须改进：...
💡 建议优化：...
```

### 2. 命令行解析简历

```bash
# 把简历文本保存为 resume.txt
python scripts/analyze_resume.py --input resume.txt > parsed.json
```

### 3. 生成 HTML 报告

```bash
# 1. 准备好诊断结果 JSON（参照 assets/report-template.md 结构）
# 2. 生成报告
python scripts/generate_report.py --input diagnosis.json --output report.html
```

## 🧩 切换 HR 人设

支持 4 种人设，对应不同公司类型：

| 人设 | 代号 | 适用场景 |
|------|------|----------|
| 综合型 HR | LISA | 默认，通用场景 |
| 互联网大厂 HR | ALICE | 投 BAT/TMD/字节等大厂 |
| 外企 HR | EMMA | 投 500 强外企 |
| 创业公司 HR | MIA | 投早期创业公司 |
| 国企/央企 HR | 宋老师 | 投国企、央企、体制内 |

切换方式：在对话中说"用大厂 HR 视角" / "外企标准" / "创业公司风格"等。

## 📁 目录结构

```
hr-resume-reviewer/
├── SKILL.md                       # 核心：触发词、工作流、6 步诊断流程
├── README.md                      # 本文件
├── LICENSE                        # MIT 协议
├── .gitignore
├── references/                    # 参考资料（按需加载到 context）
│   ├── persona-prompts.md         # 5 种 HR 人设的 prompt 定义
│   ├── hr-checklist.md            # 6 秒扫描清单
│   ├── red-flags.md               # 简历雷区清单
│   ├── power-verbs.md             # 专业动词库
│   └── rewrite-examples.md        # 20+ 改写前后对比案例
├── scripts/                       # 可执行脚本
│   ├── analyze_resume.py          # 解析简历 → 结构化 JSON
│   └── generate_report.py         # 渲染诊断报告 HTML
└── assets/                        # 资源文件
    ├── report-template.html       # HTML 报告模板
    └── report-template.md         # Markdown 报告模板
```

## 🎯 5 维度评分标准

| 维度 | 重点检查项 |
|------|------------|
| **内容质量** | STAR 法则应用 / 量化数据比例 / 主动动词使用 / 成果导向 |
| **结构清晰度** | 求职意向位置 / 简历长度 / 模块顺序 / 视觉层次 |
| **表达专业度** | 错别字 / 口语化表达 / 行业术语 / 中英文标点 |
| **JD 匹配度** | 关键词覆盖 / 经验相关性 / 技能栈匹配（需用户提供 JD） |
| **风险扫描** | 跳槽频率 / 时间断层 / 简历造假嫌疑 / 技能堆砌 |

## 📚 5 步诊断工作流

1. **解析简历** — `scripts/analyze_resume.py` 提取结构化信息
2. **选择人设** — 默认 LISA，可切换 ALICE/EMMA/MIA/宋老师
3. **6 秒扫描** — 模拟 HR 第一眼，输出"内心戏"
4. **多维诊断** — 5 维度评分 + 改写前后对比
5. **生成报告** — 对话内输出 + 可选 HTML 导出

## 🤝 贡献指南

欢迎 PR！特别欢迎以下方向的贡献：

- 🎯 **新行业 HR 人设**（如：教师、医生、律师、销售）
- 📋 **新行业简历模板**
- 🇨🇳 **i18n 翻译**（英文 / 繁体版本）
- 🐛 **Bug 反馈**：在 Issues 中描述问题
- 💡 **新功能建议**：在 Issues 中讨论

### 添加新 HR 人设

1. 编辑 `references/persona-prompts.md`，在末尾追加新的人设章节
2. 更新 `SKILL.md` 中的"切换人设"提示词映射
3. 更新本 README 的人设对照表
4. 提交 PR

## 📜 License

MIT © 2026 HR Resume Reviewer Contributors

## 🙏 致谢

- 受真实 HR 招聘流程启发
- STAR 法则（Situation-Task-Action-Result）
- 受 LISA / ALICE / EMMA / MIA 等虚构的资深 HR 启发

---

⭐ 如果这个 Skill 帮到了你，欢迎 Star 鼓励作者继续迭代！

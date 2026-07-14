"""岗位建议、简历优化建议、招聘筛选结论。"""

from __future__ import annotations

import re
from typing import Any

import httpx

from app.config import Settings
from app.models.schemas import (
    JobSuggestion,
    KeyInfo,
    MatchResult,
    ResumeAdvice,
    ScreeningAdvice,
)
from app.services.ai_extractor import _parse_json_content

ROLE_LIBRARY: list[dict[str, Any]] = [
    {
        "title": "Python 后端开发工程师",
        "skills": ["python", "fastapi", "django", "flask", "mysql", "redis", "docker", "api"],
        "blurb": "偏服务端开发与接口稳定性",
    },
    {
        "title": "Java 后端开发工程师",
        "skills": ["java", "spring", "mysql", "redis", "微服务", "kafka", "maven"],
        "blurb": "偏企业级后端与中间件",
    },
    {
        "title": "前端开发工程师",
        "skills": ["javascript", "typescript", "react", "vue", "css", "前端", "webpack"],
        "blurb": "偏页面与交互实现",
    },
    {
        "title": "全栈开发工程师",
        "skills": ["前端", "后端", "react", "vue", "nodejs", "python", "全栈"],
        "blurb": "前后端都能承接的综合研发岗",
    },
    {
        "title": "数据分析师",
        "skills": ["数据分析", "sql", "python", "excel", "可视化", "统计", "bi"],
        "blurb": "偏数据清洗、统计与业务洞察",
    },
    {
        "title": "机器学习 / 算法工程师",
        "skills": ["机器学习", "深度学习", "nlp", "算法", "pytorch", "tensorflow", "模型"],
        "blurb": "偏模型训练与算法落地",
    },
    {
        "title": "测试开发工程师",
        "skills": ["测试", "自动化测试", "pytest", "selenium", "质量", "ci/cd"],
        "blurb": "偏质量保障与自动化",
    },
    {
        "title": "运维 / DevOps 工程师",
        "skills": ["运维", "devops", "linux", "docker", "kubernetes", "k8s", "监控", "ci/cd"],
        "blurb": "偏部署、稳定性与基础设施",
    },
    {
        "title": "产品经理",
        "skills": ["产品", "需求", "原型", "用户体验", "竞品", "roadmap"],
        "blurb": "偏需求定义与产品规划",
    },
]


def build_screening(match: MatchResult) -> ScreeningAdvice:
    """帮助招聘者快速筛选候选人。"""
    score = match.score
    if score >= 75:
        decision = "建议进入面试"
        priority = "高"
        summary = "匹配较高，建议优先安排面试深入考察。"
    elif score >= 55:
        decision = "建议待定 / 二次筛选"
        priority = "中"
        summary = "有一定相关性，可先入库或补充材料后再评估。"
    else:
        decision = "建议暂不推进"
        priority = "低"
        summary = "匹配分数不足，若无特殊优势建议暂缓面试。"

    reasons: list[str] = [
        f"综合匹配分 {score:.1f}",
        f"技能匹配率 {match.skill_match_rate:.1f}%",
        f"经验相关性 {match.experience_relevance:.1f}%",
    ]
    if match.matched_keywords:
        reasons.append("已覆盖关键能力：" + "、".join(match.matched_keywords[:6]))
    if match.missing_keywords:
        reasons.append("明显缺口：" + "、".join(match.missing_keywords[:6]))

    risks: list[str] = []
    if match.skill_match_rate < 40:
        risks.append("核心技能覆盖不足，上岗需较长培养期")
    if match.experience_relevance < 45:
        risks.append("过往经历与岗位场景关联较弱")
    if len(match.missing_keywords) >= 8:
        risks.append("岗位关键词缺失较多")

    next_steps: list[str] = []
    if decision.startswith("建议进入"):
        next_steps = [
            "安排 30–45 分钟技术初面",
            "针对缺失关键词做场景题验证",
            "核对项目真实性与贡献度",
        ]
    elif "待定" in decision:
        next_steps = [
            "请候选人补齐缺失技能相关项目描述",
            "与同批次候选人对比后再决定",
            "可放入人才库备用",
        ]
    else:
        next_steps = [
            "反馈明确不匹配点，避免无效沟通",
            "若团队另有岗位可参考「建议岗位」再匹配",
        ]

    return ScreeningAdvice(
        decision=decision,
        priority=priority,
        summary=summary,
        reasons=reasons,
        risks=risks,
        next_steps=next_steps,
    )


def suggest_jobs(resume_text: str, key_info: KeyInfo, top_n: int = 3) -> list[JobSuggestion]:
    """基于简历内容推荐更合适的岗位方向。"""
    hay = (
        resume_text
        + " "
        + key_info.job.intention
        + " "
        + " ".join(key_info.background.projects)
        + " "
        + key_info.background.education
    ).lower()

    scored: list[JobSuggestion] = []
    for role in ROLE_LIBRARY:
        skills: list[str] = role["skills"]
        hit = [s for s in skills if s.lower() in hay or s in hay]
        if not hit and key_info.job.intention:
            # 意向字面相近加一点分
            if any(tok in key_info.job.intention for tok in role["title"].split()):
                hit = [role["title"]]
        rate = len(hit) / max(1, len(skills)) * 100
        if rate <= 0 and not hit:
            continue
        fit = round(min(96.0, 35 + rate * 0.55 + min(15, len(hit) * 4)), 1)
        reason = (
            f"简历中出现与该岗位相关的信号：{('、'.join(hit[:5]))}；"
            f"{role['blurb']}。建议作为候选方向之一。"
        )
        if key_info.job.intention and any(
            w in key_info.job.intention for w in re.findall(r"[\u4e00-\u9fff]{2,}", role["title"])
        ):
            fit = min(98.0, fit + 8)
            reason = f"与求职意向「{key_info.job.intention}」接近。" + reason
        scored.append(
            JobSuggestion(
                title=role["title"],
                fit_score=fit,
                reason=reason,
                matched_signals=hit[:8],
            )
        )

    scored.sort(key=lambda x: x.fit_score, reverse=True)
    if not scored:
        scored = [
            JobSuggestion(
                title="通用职能 / 待明确方向",
                fit_score=40.0,
                reason="简历信息有限，建议先补充求职意向、技能清单与项目成果后再匹配岗位。",
                matched_signals=[],
            )
        ]
    return scored[:top_n]


def suggest_resume_improvements(
    key_info: KeyInfo,
    match: MatchResult,
) -> list[str]:
    """给出可执行的简历优化建议。"""
    tips: list[str] = []

    if not key_info.basic.name:
        tips.append("补充清晰姓名，并放在页眉显著位置。")
    if not key_info.basic.phone or not key_info.basic.email:
        tips.append("确保电话与邮箱完整、正确，便于招聘方联系。")
    if not key_info.job.intention:
        tips.append("写明求职意向（目标岗位），降低招聘方判断成本。")
    if not key_info.job.expected_salary:
        tips.append("可补充期望薪资区间，便于双方预期对齐。")
    if not key_info.background.work_years:
        tips.append("明确工作年限或「应届/实习」身份。")
    if not key_info.background.education:
        tips.append("补充学历、院校与专业信息。")
    if len(key_info.background.projects) < 2:
        tips.append("项目经历建议写清背景、职责、技术栈与可量化结果（如提升 x%）。")
    if match.missing_keywords:
        tips.append(
            "针对目标岗位，补充或强化以下能力表述："
            + "、".join(match.missing_keywords[:8])
            + "。"
        )
    if match.skill_match_rate < 55:
        tips.append("技能区按岗位 JD 关键词重排，把最相关技能置顶并给出熟练度。")
    if match.experience_relevance < 55:
        tips.append("工作/实习描述改写成与目标岗位相关的业务场景，避免只罗列职责。")

    tips.append("避免大段空话，用「动作 + 技术 + 结果」句式提升可读性。")
    tips.append("统一排版与时间线，页数控制在 1–2 页便于快速筛选。")

    # 去重保序
    seen: set[str] = set()
    out: list[str] = []
    for t in tips:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out[:8]


def build_resume_advice(
    resume_text: str,
    key_info: KeyInfo,
    match: MatchResult,
) -> ResumeAdvice:
    jobs = suggest_jobs(resume_text, key_info)
    opts = suggest_resume_improvements(key_info, match)
    summary = (
        f"当前与目标岗位综合匹配 {match.score:.1f} 分；"
        f"更可能适配的方向优先看「{jobs[0].title}」。"
        "下方同时给出招聘筛选结论与简历优化建议。"
    )
    return ResumeAdvice(
        summary=summary,
        job_suggestions=jobs,
        optimization_tips=opts,
        screening=build_screening(match),
    )


async def ai_enrich_advice(
    resume_text: str,
    key_info: KeyInfo,
    job_description: str,
    match: MatchResult,
    advice: ResumeAdvice,
    settings: Settings,
) -> ResumeAdvice:
    """有 AI 时补充更精准的岗位建议与优化建议。"""
    if not settings.ai_enabled:
        return advice

    prompt = f"""你是资深招聘与职业顾问。根据简历与岗位 JD，输出 JSON：
{{
  "job_suggestions": [
    {{"title": "岗位名", "fit_score": 0-100, "reason": "推荐原因", "matched_signals": ["信号"]}}
  ],
  "optimization_tips": ["简历优化建议1", "建议2"],
  "screening": {{
    "decision": "建议进入面试|建议待定 / 二次筛选|建议暂不推进",
    "priority": "高|中|低",
    "summary": "给招聘者的一句话结论",
    "reasons": ["原因"],
    "risks": ["风险"],
    "next_steps": ["下一步"]
  }},
  "summary": "总体摘要"
}}
要求：job_suggestions 最多 3 条；optimization_tips 最多 6 条；中文；勿编造简历未出现的事实。

岗位 JD：
{job_description[:2500]}

简历关键信息：
{key_info.model_dump_json()}

简历摘要：
{resume_text[:3500]}

规则评分：{match.score}，技能 {match.skill_match_rate}，经验 {match.experience_relevance}
缺失关键词：{match.missing_keywords[:10]}
"""
    try:
        url = settings.ai_base_url.rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.ai_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": settings.ai_model,
            "messages": [
                {"role": "system", "content": "你只输出合法 JSON。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
        data = _parse_json_content(content)

        jobs: list[JobSuggestion] = []
        for item in data.get("job_suggestions") or []:
            jobs.append(
                JobSuggestion(
                    title=str(item.get("title") or ""),
                    fit_score=float(item.get("fit_score") or 0),
                    reason=str(item.get("reason") or ""),
                    matched_signals=[str(x) for x in (item.get("matched_signals") or [])],
                )
            )
        tips = [str(x) for x in (data.get("optimization_tips") or []) if str(x).strip()]
        sc = data.get("screening") or {}
        screening = ScreeningAdvice(
            decision=str(sc.get("decision") or advice.screening.decision),
            priority=str(sc.get("priority") or advice.screening.priority),
            summary=str(sc.get("summary") or advice.screening.summary),
            reasons=[str(x) for x in (sc.get("reasons") or advice.screening.reasons)],
            risks=[str(x) for x in (sc.get("risks") or advice.screening.risks)],
            next_steps=[str(x) for x in (sc.get("next_steps") or advice.screening.next_steps)],
        )
        return ResumeAdvice(
            summary=str(data.get("summary") or advice.summary),
            job_suggestions=jobs or advice.job_suggestions,
            optimization_tips=tips or advice.optimization_tips,
            screening=screening,
        )
    except Exception:
        return advice

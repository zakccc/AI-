"""岗位关键词提取与简历匹配评分。"""

from __future__ import annotations

import re
from typing import Any

import httpx
import jieba

from app.config import Settings
from app.models.schemas import KeyInfo, MatchResult
from app.services.ai_extractor import _parse_json_content

# 常见技术/软技能词，用于关键词抽取加权
SKILL_VOCAB = {
    "python", "java", "javascript", "typescript", "go", "golang", "c++", "c#",
    "react", "vue", "angular", "nodejs", "node.js", "spring", "django", "fastapi",
    "flask", "mysql", "postgresql", "mongodb", "redis", "kafka", "docker",
    "kubernetes", "k8s", "linux", "git", "ci/cd", "aws", "azure", "gcp",
    "机器学习", "深度学习", "nlp", "计算机视觉", "数据分析", "算法",
    "前端", "后端", "全栈", "微服务", "分布式", "高并发", "结构设计",
    "测试", "运维", "产品", "运营", "沟通", "团队协作", "项目管理",
}

STOPWORDS = {
    "的", "了", "和", "与", "及", "或", "等", "在", "为", "是", "有", "对",
    "要求", "具备", "熟悉", "掌握", "了解", "优先", "相关", "工作", "经验",
    "岗位", "职责", "以上", "能力", "我们", "公司", "你", "能", "可", "以及",
}


def extract_job_keywords(job_description: str, top_k: int = 25) -> list[str]:
    """对岗位需求做关键词提取与简单分析。"""
    text = job_description.lower()
    found: list[str] = []

    for skill in sorted(SKILL_VOCAB, key=len, reverse=True):
        if skill.lower() in text or skill in job_description:
            found.append(skill)

    tokens = jieba.lcut(job_description)
    for tok in tokens:
        t = tok.strip().lower()
        if len(t) < 2 or t in STOPWORDS:
            continue
        if re.fullmatch(r"[\d.]+", t):
            continue
        if t not in [x.lower() for x in found]:
            found.append(tok.strip())

    # 去重保序
    seen: set[str] = set()
    unique: list[str] = []
    for k in found:
        key = k.lower()
        if key not in seen:
            seen.add(key)
            unique.append(k)
    return unique[:top_k]


def rule_based_match(
    resume_text: str,
    key_info: KeyInfo,
    job_description: str,
) -> MatchResult:
    """基于关键词重合度计算技能匹配与经验相关性。"""
    keywords = extract_job_keywords(job_description)
    haystack = (
        resume_text
        + " "
        + key_info.job.intention
        + " "
        + key_info.background.education
        + " "
        + " ".join(key_info.background.projects)
    ).lower()

    matched: list[str] = []
    missing: list[str] = []
    for kw in keywords:
        if kw.lower() in haystack or kw in haystack:
            matched.append(kw)
        else:
            missing.append(kw)

    skill_rate = (len(matched) / len(keywords) * 100) if keywords else 0.0

    # 经验相关性：年限 + 意向/项目命中
    exp_score = 40.0
    years = _parse_years(key_info.background.work_years)
    jd_years = _parse_years(job_description)
    if jd_years > 0 and years > 0:
        if years >= jd_years:
            exp_score += 40.0
        else:
            exp_score += max(0.0, 40.0 * years / jd_years)
    elif years > 0:
        exp_score += 20.0

    intention = key_info.job.intention
    if intention and any(w in job_description for w in re.findall(r"[\u4e00-\u9fff]{2,}|[A-Za-z+#.]{2,}", intention)):
        exp_score += 15.0
    if key_info.background.projects:
        exp_score += min(15.0, 5.0 * len(key_info.background.projects))
    exp_score = min(100.0, exp_score)

    overall = round(0.55 * skill_rate + 0.45 * exp_score, 2)
    details = (
        f"从岗位描述提取 {len(keywords)} 个关键词，命中 {len(matched)} 个；"
        f"技能匹配率 {skill_rate:.1f}%，经验相关性 {exp_score:.1f}%。"
    )
    return MatchResult(
        score=overall,
        skill_match_rate=round(skill_rate, 2),
        experience_relevance=round(exp_score, 2),
        keywords=keywords,
        matched_keywords=matched,
        missing_keywords=missing[:15],
        ai_score=None,
        details=details,
    )


async def ai_refine_score(
    resume_text: str,
    key_info: KeyInfo,
    job_description: str,
    base: MatchResult,
    settings: Settings,
) -> MatchResult:
    """加分项：利用 AI 对匹配度做更精准评分。"""
    if not settings.ai_enabled:
        return base

    prompt = f"""你是招聘匹配评审专家。请根据岗位描述与简历信息，给出更精准的匹配评分。
只输出 JSON：
{{
  "ai_score": 0-100的数字,
  "skill_match_rate": 0-100,
  "experience_relevance": 0-100,
  "details": "简短中文评语"
}}

岗位描述：
{job_description[:3000]}

简历关键信息：
{key_info.model_dump_json()}

简历文本摘要：
{resume_text[:4000]}

规则评分参考：总分{base.score}，技能{base.skill_match_rate}，经验{base.experience_relevance}
命中关键词：{base.matched_keywords}
缺失关键词：{base.missing_keywords}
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
        data: dict[str, Any] = _parse_json_content(content)
        ai_score = float(data.get("ai_score", base.score))
        skill = float(data.get("skill_match_rate", base.skill_match_rate))
        exp = float(data.get("experience_relevance", base.experience_relevance))
        # 融合规则分与 AI 分，提升稳定性
        final = round(0.4 * base.score + 0.6 * ai_score, 2)
        return MatchResult(
            score=final,
            skill_match_rate=round(skill, 2),
            experience_relevance=round(exp, 2),
            keywords=base.keywords,
            matched_keywords=base.matched_keywords,
            missing_keywords=base.missing_keywords,
            ai_score=round(ai_score, 2),
            details=str(data.get("details") or base.details),
        )
    except Exception:
        return base


def _parse_years(text: str) -> float:
    if not text:
        return 0.0
    m = re.search(r"(\d+(?:\.\d+)?)\s*年", text)
    if m:
        return float(m.group(1))
    m2 = re.search(r"(\d+(?:\.\d+)?)", text)
    return float(m2.group(1)) if m2 else 0.0

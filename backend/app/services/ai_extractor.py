"""关键信息提取：优先调用 AI，失败时回退到规则抽取。"""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from app.config import Settings
from app.models.schemas import BackgroundInfo, BasicInfo, JobInfo, KeyInfo

EXTRACT_PROMPT = """你是专业的简历信息抽取助手。请从下列简历文本中提取关键信息，严格输出 JSON，不要输出其它内容。

JSON 结构：
{
  "basic": {"name": "", "phone": "", "email": "", "address": ""},
  "job": {"intention": "", "expected_salary": ""},
  "background": {"work_years": "", "education": "", "projects": []}
}

规则：
- 缺失字段填空字符串，projects 为字符串数组
- education 用一句话概括最高学历/院校/专业
- work_years 如“3年”、“应届”等
- 仅依据原文，不要编造

简历文本：
"""


async def extract_key_info(text: str, settings: Settings) -> tuple[KeyInfo, bool]:
    """返回 (关键信息, 是否使用了 AI)。"""
    if settings.ai_enabled:
        try:
            data = await _call_ai_json(EXTRACT_PROMPT + text[:8000], settings)
            return _dict_to_key_info(data), True
        except Exception:
            pass
    return heuristic_extract(text), False


async def _call_ai_json(prompt: str, settings: Settings) -> dict[str, Any]:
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
        "temperature": 0.1,
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
    return _parse_json_content(content)


def _parse_json_content(content: str) -> dict[str, Any]:
    content = content.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
    if fence:
        content = fence.group(1).strip()
    return json.loads(content)


def _dict_to_key_info(data: dict[str, Any]) -> KeyInfo:
    basic = data.get("basic") or {}
    job = data.get("job") or {}
    bg = data.get("background") or {}
    projects = bg.get("projects") or []
    if isinstance(projects, str):
        projects = [projects] if projects else []
    return KeyInfo(
        basic=BasicInfo(
            name=str(basic.get("name") or ""),
            phone=str(basic.get("phone") or ""),
            email=str(basic.get("email") or ""),
            address=str(basic.get("address") or ""),
        ),
        job=JobInfo(
            intention=str(job.get("intention") or ""),
            expected_salary=str(job.get("expected_salary") or ""),
        ),
        background=BackgroundInfo(
            work_years=str(bg.get("work_years") or ""),
            education=str(bg.get("education") or ""),
            projects=[str(p) for p in projects],
        ),
    )


def heuristic_extract(text: str) -> KeyInfo:
    """无 API Key 时的规则抽取，保证演示可用。"""
    email_m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    phone_m = re.search(r"(?:\+?86[-\s]?)?1[3-9]\d{9}", text)
    salary_m = re.search(
        r"(?:期望薪资|薪资|月薪)[:：\s]*([^\n，,。]{2,20})",
        text,
    )
    intention_m = re.search(
        r"(?:求职意向|应聘岗位|目标岗位|意向岗位)[:：\s]*([^\n，,。]{2,30})",
        text,
    )
    years_m = re.search(
        r"(?:工作年限|工作经验)[:：\s]*([^\n，,。]{1,20})|(\d+)\s*年(?:以上)?(?:工作|经验)",
        text,
    )
    edu_m = re.search(
        r"(本科|硕士|博士|大专|研究生|学士).{0,40}?(大学|学院|学校)?",
        text,
    )
    addr_m = re.search(
        r"(?:现居|住址|地址|居住地)[:：\s]*([^\n，,]{2,40})",
        text,
    )

    name = ""
    for line in text.split("\n")[:8]:
        line = line.strip()
        if 1 < len(line) <= 4 and re.fullmatch(r"[\u4e00-\u9fff]+", line):
            name = line
            break

    projects: list[str] = []
    in_proj = False
    for line in text.split("\n"):
        if "项目" in line and len(line) <= 12:
            in_proj = True
            continue
        if in_proj:
            if any(k in line for k in ("技能", "教育", "工作经历", "自我评价")) and len(line) <= 12:
                break
            if line.strip():
                projects.append(line.strip()[:120])
            if len(projects) >= 5:
                break

    work_years = ""
    if years_m:
        work_years = (years_m.group(1) or years_m.group(2) or "").strip()
        if years_m.group(2) and "年" not in work_years:
            work_years = f"{work_years}年"

    return KeyInfo(
        basic=BasicInfo(
            name=name,
            phone=phone_m.group(0) if phone_m else "",
            email=email_m.group(0) if email_m else "",
            address=addr_m.group(1).strip() if addr_m else "",
        ),
        job=JobInfo(
            intention=intention_m.group(1).strip() if intention_m else "",
            expected_salary=salary_m.group(1).strip() if salary_m else "",
        ),
        background=BackgroundInfo(
            work_years=work_years,
            education=edu_m.group(0).strip() if edu_m else "",
            projects=projects,
        ),
    )

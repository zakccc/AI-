"""判别上传 PDF 是否为简历。"""

from __future__ import annotations

import re

from app.models.schemas import ResumeDetection

RESUME_POSITIVE = [
    "简历", "resume", "curriculum vitae", "cv",
    "求职意向", "工作经历", "教育背景", "教育经历", "项目经历",
    "实习经历", "自我评价", "专业技能", "个人技能", "获奖情况",
    "联系方式", "期望薪资", "工作年限", "校园经历",
    "work experience", "education", "projects", "skills",
    "email", "电话", "手机",
]

RESUME_NEGATIVE = [
    "发票", "合同", "协议书", "会议纪要", "报价单", "财务报表",
    "成绩单说明", "使用说明书", "技术白皮书", "验收报告",
    "invoice", "contract agreement", "meeting minutes",
]

CONTACT_PATTERNS = [
    re.compile(r"1[3-9]\d{9}"),
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
]


def detect_resume(text: str, filename: str = "") -> ResumeDetection:
    """基于规则打分，判断文本是否像简历。"""
    lower = text.lower()
    hits: list[str] = []
    score = 0.0

    for kw in RESUME_POSITIVE:
        if kw.lower() in lower or kw in text:
            hits.append(kw)
            score += 8.0

    for kw in RESUME_NEGATIVE:
        if kw.lower() in lower or kw in text:
            score -= 20.0

    contact_hits = 0
    for pat in CONTACT_PATTERNS:
        if pat.search(text):
            contact_hits += 1
            score += 10.0

    # 结构信号：存在分段标题式短行
    section_like = 0
    for line in text.split("\n"):
        s = line.strip()
        if 2 <= len(s) <= 12 and any(
            k in s for k in ("经历", "教育", "技能", "项目", "评价", "意向")
        ):
            section_like += 1
    score += min(24.0, section_like * 6.0)

    if filename and any(x in filename.lower() for x in ("resume", "cv", "简历")):
        score += 10.0
        hits.append("文件名含简历标识")

    # 文本过短且无联系方式，更像误传
    if len(text.strip()) < 80 and contact_hits == 0:
        score -= 25.0

    confidence = max(0.0, min(100.0, score))
    is_resume = (confidence >= 35.0 and contact_hits >= 1) or confidence >= 50.0

    if is_resume:
        reason = (
            f"检测为简历（置信度 {confidence:.0f}%）。"
            f"命中特征：{('、'.join(hits[:6]) if hits else '结构与内容特征')}。"
        )
    else:
        reason = (
            f"不太像简历（置信度 {confidence:.0f}%）。"
            "缺少典型简历章节、联系方式或求职信息，请上传个人简历 PDF。"
        )

    return ResumeDetection(
        is_resume=is_resume,
        confidence=round(confidence, 1),
        reason=reason,
        signals=hits[:12],
    )

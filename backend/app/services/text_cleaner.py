"""简历文本清洗与分段。"""

from __future__ import annotations

import re


_MULTI_SPACE = re.compile(r"[ \t\u3000]+")
_MULTI_NEWLINE = re.compile(r"\n{3,}")
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def clean_resume_text(raw: str) -> tuple[str, list[str]]:
    """清洗冗余字符并合理分段，返回 (清洗文本, 段落列表)。"""
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    text = _CTRL.sub("", text)
    text = text.replace("\ufeff", "")
    text = _MULTI_SPACE.sub(" ", text)
    text = _MULTI_NEWLINE.sub("\n\n", text)

    lines = [line.strip() for line in text.split("\n")]
    lines = [line for line in lines if line]
    cleaned = "\n".join(lines)

    paragraphs: list[str] = []
    buf: list[str] = []
    section_markers = (
        "教育", "工作经历", "项目", "技能", "自我评价", "获奖",
        "实习", "校园经历", "个人简介", "基本信息", "求职意向",
    )

    for line in lines:
        is_section = any(m in line and len(line) <= 20 for m in section_markers)
        if is_section and buf:
            paragraphs.append("\n".join(buf))
            buf = [line]
        else:
            buf.append(line)
    if buf:
        paragraphs.append("\n".join(buf))

    return cleaned, paragraphs

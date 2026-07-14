"""PDF 解析：支持多页简历文本提取。"""

from __future__ import annotations

import io

import pdfplumber
from fastapi import HTTPException


def extract_pdf_text(file_bytes: bytes) -> tuple[str, int]:
    """从 PDF 字节流提取全文，返回 (文本, 页数)。"""
    if not file_bytes:
        raise HTTPException(status_code=400, detail="上传文件为空")

    try:
        pages_text: list[str] = []
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            page_count = len(pdf.pages)
            if page_count == 0:
                raise HTTPException(status_code=400, detail="PDF 中没有可解析的页面")

            for page in pdf.pages:
                text = page.extract_text() or ""
                pages_text.append(text.strip())

        raw = "\n\n".join(t for t in pages_text if t)
        if not raw.strip():
            raise HTTPException(
                status_code=400,
                detail="未能从 PDF 提取到文本，请确认文件为可选中文本型 PDF（非纯扫描图）",
            )
        return raw, page_count
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"PDF 解析失败: {exc}") from exc

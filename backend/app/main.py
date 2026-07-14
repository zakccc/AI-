"""FastAPI 入口：简历上传、解析、关键提取、岗位匹配。"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.models.schemas import AnalyzeResponse, HealthResponse, ParseResult
from app.services.advisor import ai_enrich_advice, build_resume_advice
from app.services.ai_extractor import extract_key_info
from app.services.cache import CacheService
from app.services.matcher import ai_refine_score, rule_based_match
from app.services.pdf_parser import extract_pdf_text
from app.services.resume_detector import detect_resume
from app.services.text_cleaner import clean_resume_text

settings = get_settings()
cache = CacheService(settings)
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    # 预热 jieba
    import jieba

    jieba.initialize()
    yield


app = FastAPI(
    title="AI 赋能的智能简历分析系统",
    description="简历判别、解析提取、岗位匹配、筛选建议与优化建议",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        ai_enabled=settings.ai_enabled,
        cache_backend=cache.backend,
        extras={"model": settings.ai_model if settings.ai_enabled else ""},
    )


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_resume(
    file: UploadFile = File(..., description="单个 PDF 简历文件"),
    job_description: str = Form(..., description="招聘岗位需求描述"),
    use_cache: bool = Form(True),
) -> AnalyzeResponse:
    """上传 PDF + 岗位描述，返回解析、匹配、筛选与优化建议。"""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 格式简历")

    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=400, detail="文件过大，上限 10MB")

    jd = (job_description or "").strip()
    if not jd:
        raise HTTPException(status_code=400, detail="岗位需求描述不能为空")

    # v2：含简历判别与建议字段
    cache_key = "v2:" + CacheService.make_key(content, jd)
    if use_cache:
        cached = cache.get(cache_key)
        if cached:
            cached["cached"] = True
            return AnalyzeResponse(**cached)

    raw_text, pages = extract_pdf_text(content)
    cleaned, paragraphs = clean_resume_text(raw_text)

    detection = detect_resume(cleaned, filename=file.filename or "")
    if not detection.is_resume:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "上传的 PDF 经判别不像简历，已中止分析",
                "resume_detection": detection.model_dump(),
            },
        )

    key_info, ai_used_extract = await extract_key_info(cleaned, settings)

    match = rule_based_match(cleaned, key_info, jd)
    match = await ai_refine_score(cleaned, key_info, jd, match, settings)

    advice = build_resume_advice(cleaned, key_info, match)
    advice = await ai_enrich_advice(cleaned, key_info, jd, match, advice, settings)

    ai_used = ai_used_extract or (match.ai_score is not None)

    result = AnalyzeResponse(
        parse_result=ParseResult(
            raw_text=raw_text[:20000],
            cleaned_text=cleaned[:20000],
            pages=pages,
            paragraphs=paragraphs[:50],
        ),
        key_info=key_info,
        match=match,
        resume_detection=detection,
        advice=advice,
        cached=False,
        ai_used=ai_used,
        message="分析完成" + ("（含 AI）" if ai_used else "（规则引擎）"),
    )
    cache.set(cache_key, result.model_dump())
    return result


@app.post("/api/parse", response_model=AnalyzeResponse)
async def parse_only(
    file: UploadFile = File(...),
) -> AnalyzeResponse:
    """仅解析与关键提取（不评分），便于分步调试。"""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 格式简历")
    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=400, detail="文件过大，上限 10MB")

    raw_text, pages = extract_pdf_text(content)
    cleaned, paragraphs = clean_resume_text(raw_text)
    detection = detect_resume(cleaned, filename=file.filename or "")
    if not detection.is_resume:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "上传的 PDF 经判别不像简历，已中止分析",
                "resume_detection": detection.model_dump(),
            },
        )

    key_info, ai_used = await extract_key_info(cleaned, settings)
    match = rule_based_match(cleaned, key_info, "通用岗位")
    advice = build_resume_advice(cleaned, key_info, match)

    return AnalyzeResponse(
        parse_result=ParseResult(
            raw_text=raw_text[:20000],
            cleaned_text=cleaned[:20000],
            pages=pages,
            paragraphs=paragraphs[:50],
        ),
        key_info=key_info,
        match=match,
        resume_detection=detection,
        advice=advice,
        cached=False,
        ai_used=ai_used,
        message="解析完成",
    )


# 生产同源部署：托管前端构建产物
if STATIC_DIR.exists():
    assets_dir = STATIC_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/")
    async def spa_index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str) -> FileResponse:
        candidate = STATIC_DIR / full_path
        if full_path.startswith("api"):
            raise HTTPException(status_code=404, detail="Not Found")
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(STATIC_DIR / "index.html")

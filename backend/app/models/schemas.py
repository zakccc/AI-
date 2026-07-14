"""API 响应数据模型。"""

from typing import Any

from pydantic import BaseModel, Field


class BasicInfo(BaseModel):
    name: str = ""
    phone: str = ""
    email: str = ""
    address: str = ""


class JobInfo(BaseModel):
    intention: str = ""
    expected_salary: str = ""


class BackgroundInfo(BaseModel):
    work_years: str = ""
    education: str = ""
    projects: list[str] = Field(default_factory=list)


class KeyInfo(BaseModel):
    basic: BasicInfo = Field(default_factory=BasicInfo)
    job: JobInfo = Field(default_factory=JobInfo)
    background: BackgroundInfo = Field(default_factory=BackgroundInfo)


class ParseResult(BaseModel):
    raw_text: str = ""
    cleaned_text: str = ""
    pages: int = 0
    paragraphs: list[str] = Field(default_factory=list)


class MatchResult(BaseModel):
    score: float = 0.0
    skill_match_rate: float = 0.0
    experience_relevance: float = 0.0
    keywords: list[str] = Field(default_factory=list)
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    ai_score: float | None = None
    details: str = ""


class ResumeDetection(BaseModel):
    """上传文件是否为简历的判别结果。"""

    is_resume: bool = False
    confidence: float = 0.0
    reason: str = ""
    signals: list[str] = Field(default_factory=list)


class JobSuggestion(BaseModel):
    title: str = ""
    fit_score: float = 0.0
    reason: str = ""
    matched_signals: list[str] = Field(default_factory=list)


class ScreeningAdvice(BaseModel):
    """面向招聘者的快速筛选结论。"""

    decision: str = ""
    priority: str = ""
    summary: str = ""
    reasons: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)


class ResumeAdvice(BaseModel):
    summary: str = ""
    job_suggestions: list[JobSuggestion] = Field(default_factory=list)
    optimization_tips: list[str] = Field(default_factory=list)
    screening: ScreeningAdvice = Field(default_factory=ScreeningAdvice)


class AnalyzeResponse(BaseModel):
    parse_result: ParseResult
    key_info: KeyInfo
    match: MatchResult
    resume_detection: ResumeDetection = Field(default_factory=ResumeDetection)
    advice: ResumeAdvice = Field(default_factory=ResumeAdvice)
    cached: bool = False
    ai_used: bool = False
    message: str = "ok"


class HealthResponse(BaseModel):
    status: str = "ok"
    ai_enabled: bool = False
    cache_backend: str = "memory"
    extras: dict[str, Any] = Field(default_factory=dict)

/** API 类型与请求封装 */

export type AnalyzeResponse = {
  parse_result: {
    raw_text: string;
    cleaned_text: string;
    pages: number;
    paragraphs: string[];
  };
  key_info: {
    basic: { name: string; phone: string; email: string; address: string };
    job: { intention: string; expected_salary: string };
    background: { work_years: string; education: string; projects: string[] };
  };
  match: {
    score: number;
    skill_match_rate: number;
    experience_relevance: number;
    keywords: string[];
    matched_keywords: string[];
    missing_keywords: string[];
    ai_score: number | null;
    details: string;
  };
  resume_detection: {
    is_resume: boolean;
    confidence: number;
    reason: string;
    signals: string[];
  };
  advice: {
    summary: string;
    job_suggestions: Array<{
      title: string;
      fit_score: number;
      reason: string;
      matched_signals: string[];
    }>;
    optimization_tips: string[];
    screening: {
      decision: string;
      priority: string;
      summary: string;
      reasons: string[];
      risks: string[];
      next_steps: string[];
    };
  };
  cached: boolean;
  ai_used: boolean;
  message: string;
};

const params = new URLSearchParams(window.location.search);
const runtimeApi =
  params.get("api") ||
  window.localStorage.getItem("VITE_API_BASE") ||
  "";
const API_BASE =
  runtimeApi ||
  (import.meta.env.VITE_API_BASE as string | undefined) ||
  "";

export function setRuntimeApiBase(url: string) {
  window.localStorage.setItem("VITE_API_BASE", url.replace(/\/$/, ""));
}

function formatApiError(detail: unknown, fallback: string): string {
  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object") {
    const d = detail as { message?: string; resume_detection?: { reason?: string } };
    if (d.message && d.resume_detection?.reason) {
      return `${d.message}：${d.resume_detection.reason}`;
    }
    if (d.message) return d.message;
    return JSON.stringify(detail);
  }
  return fallback;
}

export async function analyzeResume(
  file: File,
  jobDescription: string,
): Promise<AnalyzeResponse> {
  const form = new FormData();
  form.append("file", file);
  form.append("job_description", jobDescription);
  form.append("use_cache", "true");

  const resp = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    body: form,
  });

  if (!resp.ok) {
    let detail: unknown = "分析失败";
    try {
      const err = await resp.json();
      detail = err.detail ?? detail;
    } catch {
      /* ignore */
    }
    throw new Error(formatApiError(detail, "分析失败"));
  }
  return resp.json();
}

export async function checkHealth(): Promise<{
  status: string;
  ai_enabled: boolean;
  cache_backend: string;
}> {
  const resp = await fetch(`${API_BASE}/api/health`);
  if (!resp.ok) throw new Error("后端未就绪");
  return resp.json();
}

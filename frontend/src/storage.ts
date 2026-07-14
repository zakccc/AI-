import type { AnalyzeResponse } from "./api";

const HISTORY_KEY = "resume_insight_history_v1";
const SAVED_JD_KEY = "resume_insight_saved_jd_v1";
const THEME_KEY = "resume_insight_theme";
const GUIDE_KEY = "resume_insight_guide_done";

export type HistoryItem = {
  id: string;
  at: string;
  fileName: string;
  jobPreview: string;
  jobFull: string;
  score: number;
  decision: string;
  result: AnalyzeResponse;
};

export type SavedJd = { id: string; title: string; content: string };

export function loadHistory(): HistoryItem[] {
  try {
    return JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
  } catch {
    return [];
  }
}

export function pushHistory(item: Omit<HistoryItem, "id" | "at">): HistoryItem[] {
  const next: HistoryItem = {
    ...item,
    id: `${Date.now()}`,
    at: new Date().toLocaleString(),
  };
  const list = [next, ...loadHistory()].slice(0, 20);
  localStorage.setItem(HISTORY_KEY, JSON.stringify(list));
  return list;
}

export function loadSavedJd(): SavedJd[] {
  try {
    return JSON.parse(localStorage.getItem(SAVED_JD_KEY) || "[]");
  } catch {
    return [];
  }
}

export function saveJd(title: string, content: string): SavedJd[] {
  const list = [
    { id: `${Date.now()}`, title, content },
    ...loadSavedJd().filter((x) => x.content !== content),
  ].slice(0, 12);
  localStorage.setItem(SAVED_JD_KEY, JSON.stringify(list));
  return list;
}

export function getTheme(): "light" | "dark" {
  return localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light";
}

export function setTheme(theme: "light" | "dark") {
  localStorage.setItem(THEME_KEY, theme);
}

export function guideDone(): boolean {
  return localStorage.getItem(GUIDE_KEY) === "1";
}

export function markGuideDone() {
  localStorage.setItem(GUIDE_KEY, "1");
}

export function exportReportText(data: AnalyzeResponse, fileName: string): string {
  const { match: m, advice: a, key_info: k } = data;
  return [
    "智析简历 · 筛选报告",
    `文件：${fileName}`,
    `结论：${a.screening.decision}（优先级 ${a.screening.priority}）`,
    `综合匹配分：${m.score} / 100`,
    `技能匹配率：${m.skill_match_rate}%`,
    `经验相关性：${m.experience_relevance}%`,
    `摘要：${a.screening.summary}`,
    "",
    "筛选理由：",
    ...a.screening.reasons.map((r) => `- ${r}`),
    "",
    "建议岗位：",
    ...a.job_suggestions.map((j) => `- ${j.title}（${j.fit_score}） ${j.reason}`),
    "",
    "优化建议：",
    ...a.optimization_tips.map((t, i) => `${i + 1}. ${t}`),
    "",
    `候选人：${k.basic.name || "未识别"} | ${k.basic.phone || "-"} | ${k.basic.email || "-"}`,
  ].join("\n");
}

import {
  DragEvent,
  FormEvent,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { analyzeResume, AnalyzeResponse, checkHealth } from "./api";
import {
  exportReportText,
  getTheme,
  guideDone,
  HistoryItem,
  loadHistory,
  loadSavedJd,
  markGuideDone,
  pushHistory,
  SavedJd,
  saveJd,
  setTheme,
} from "./storage";
import { JD_TEMPLATES } from "./templates";

const MAX_MB = 10;

function scoreGrade(score: number): string {
  if (score >= 80) return "优秀";
  if (score >= 60) return "合格";
  if (score >= 40) return "待提升";
  return "不及格";
}

function softenSummary(text: string): string {
  if (text.includes("除非有特殊加分项")) {
    return "匹配分数不足，若无特殊优势建议暂缓面试";
  }
  return text;
}

export default function App() {
  const [file, setFile] = useState<File | null>(null);
  const [jd, setJd] = useState(JD_TEMPLATES.python.content);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [health, setHealth] = useState("检测中…");
  const [dragOver, setDragOver] = useState(false);
  const [showExample, setShowExample] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [history, setHistory] = useState<HistoryItem[]>(() => loadHistory());
  const [savedList, setSavedList] = useState<SavedJd[]>(() => loadSavedJd());
  const [theme, setThemeState] = useState<"light" | "dark">(getTheme);
  const [showGuide, setShowGuide] = useState(() => !guideDone());
  const [jobIdx, setJobIdx] = useState(0);
  const [skillsOpen, setSkillsOpen] = useState(false);
  const [reasonsOpen, setReasonsOpen] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    setTheme(theme);
  }, [theme]);

  useEffect(() => {
    checkHealth()
      .then((h) =>
        setHealth(
          h.ai_enabled ? `服务正常 · AI 已启用` : `服务正常 · 本地分析模式`,
        ),
      )
      .catch(() => setHealth("后端未连接"));
  }, []);

  useEffect(() => {
    setJobIdx(0);
    setSkillsOpen(false);
    setReasonsOpen(false);
  }, [result]);

  function acceptFile(f: File | null) {
    setError("");
    if (!f) return;
    if (!f.name.toLowerCase().endsWith(".pdf")) {
      setError("仅支持 PDF 格式文件");
      return;
    }
    if (f.size > MAX_MB * 1024 * 1024) {
      setError(`文件过大，单文件上限 ${MAX_MB}MB`);
      return;
    }
    setFile(f);
  }

  function onDrop(e: DragEvent) {
    e.preventDefault();
    setDragOver(false);
    acceptFile(e.dataTransfer.files?.[0] ?? null);
  }

  async function runAnalyze() {
    setError("");
    if (!file) {
      setError("请先上传 PDF 简历");
      return;
    }
    if (!jd.trim()) {
      setError("请填写岗位需求描述");
      return;
    }
    setLoading(true);
    try {
      const data = await analyzeResume(file, jd.trim());
      setResult(data);
      setHistory(
        pushHistory({
          fileName: file.name,
          jobPreview: jd.trim().slice(0, 40),
          jobFull: jd.trim(),
          score: data.match.score,
          decision: data.advice.screening.decision,
          result: data,
        }),
      );
    } catch (err) {
      setResult(null);
      const msg = err instanceof Error ? err.message : "请求失败";
      if (msg.includes("不像简历")) setError(msg);
      else if (msg.includes("PDF") || msg.includes("文本")) setError(msg);
      else setError(`解析失败：${msg}`);
    } finally {
      setLoading(false);
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    void runAnalyze();
  }

  function clearJd() {
    setJd("");
  }

  function applyTemplate(key: string) {
    const t = JD_TEMPLATES[key];
    if (t) setJd(t.content);
  }

  function saveCurrentJd() {
    const title = prompt("为该岗位起个简称", "常用岗位") || "常用岗位";
    setSavedList(saveJd(title, jd));
  }

  function exportReport() {
    if (!result || !file) return;
    const text = exportReportText(result, file.name);
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `筛选报告_${file.name.replace(/\.pdf$/i, "")}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function copyJd() {
    void navigator.clipboard.writeText(jd);
  }

  const fileSize = useMemo(
    () => (file ? `${(file.size / 1024).toFixed(0)} KB` : ""),
    [file],
  );

  return (
    <div className="page">
      <div className="atmosphere" aria-hidden />

      <nav className="nav">
        <div className="nav-brand">智析简历</div>
        <div className="nav-links">
          <a className="active" href="#screen">
            简历筛选
          </a>
          <a href="#jobs">岗位库</a>
          <button type="button" onClick={() => setHistoryOpen((v) => !v)}>
            历史记录
          </button>
          <a href="#profile">个人中心</a>
        </div>
        <div className="nav-right">
          <span className="status">{health}</span>
          <button
            type="button"
            className="ghost-btn"
            onClick={() => setThemeState((t) => (t === "light" ? "dark" : "light"))}
            aria-label="切换明暗模式"
          >
            {theme === "light" ? "深色" : "浅色"}
          </button>
        </div>
      </nav>

      {historyOpen ? (
        <aside className="history-panel" aria-label="历史记录">
          <div className="history-head">
            <strong>历史记录</strong>
            <button type="button" className="ghost-btn" onClick={() => setHistoryOpen(false)}>
              关闭
            </button>
          </div>
          {history.length === 0 ? (
            <p className="muted-text">暂无记录，完成一次匹配后会出现在这里。</p>
          ) : (
            <ul>
              {history.map((h) => (
                <li key={h.id}>
                  <button
                    type="button"
                    onClick={() => {
                      setResult(h.result);
                      setJd(h.jobFull);
                      setHistoryOpen(false);
                    }}
                  >
                    <span>{h.fileName}</span>
                    <small>
                      {h.decision} · {h.score.toFixed(0)} 分 · {h.at}
                    </small>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </aside>
      ) : null}

      <header className="hero" id="screen">
        <h1 className="headline">帮招聘者快速筛选候选人</h1>
        <p className="subhead">AI简历智能匹配工具</p>
        <ul className="feature-row">
          <li>
            <i aria-hidden>✓</i>简历识别
          </li>
          <li>
            <i aria-hidden>✓</i>匹配评分
          </li>
          <li>
            <i aria-hidden>✓</i>筛选结论
          </li>
          <li>
            <i aria-hidden>✓</i>优化建议
          </li>
        </ul>
        <p className="lead">
          AI自动识别简历，输出匹配分数、筛选结论、适配岗位及简历优化方案
        </p>
      </header>

      {showGuide ? (
        <div className="guide">
          <ol>
            <li>上传 PDF 简历</li>
            <li>填写或导入岗位需求</li>
            <li>点击「一键匹配分析」查看结果</li>
          </ol>
          <button
            type="button"
            className="ghost-btn"
            onClick={() => {
              markGuideDone();
              setShowGuide(false);
            }}
          >
            知道了
          </button>
        </div>
      ) : null}

      <section className="workbench">
        <form className="card left-card" onSubmit={onSubmit} id="jobs">
          <div className="card-title">上传与岗位需求</div>

          <div className="section">
            <div className="section-label">简历文件</div>
            <div
              className={`dropzone ${dragOver ? "over" : ""} ${file ? "has-file" : ""}`}
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={onDrop}
              onClick={() => fileInputRef.current?.click()}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") fileInputRef.current?.click();
              }}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept="application/pdf,.pdf"
                hidden
                onChange={(e) => acceptFile(e.target.files?.[0] ?? null)}
              />
              {!file ? (
                <>
                  <div className="drop-icon" aria-hidden>
                    PDF
                  </div>
                  <p>拖拽简历 PDF 至此处 / 点击选择文件</p>
                  <small>仅支持 PDF，单文件上限 {MAX_MB}MB</small>
                </>
              ) : (
                <div className="file-chip" onClick={(e) => e.stopPropagation()}>
                  <span className="pdf-badge">PDF</span>
                  <div>
                    <strong>{file.name}</strong>
                    <small>
                      {fileSize} · 已就绪
                    </small>
                  </div>
                  <span className="ok-check" title="上传成功">
                    ✓
                  </span>
                  <button
                    type="button"
                    className="ghost-btn"
                    onClick={() => {
                      setFile(null);
                      if (fileInputRef.current) fileInputRef.current.value = "";
                    }}
                  >
                    移除
                  </button>
                </div>
              )}
            </div>
          </div>

          <div className="divider" />

          <div className="section">
            <div className="section-label-row">
              <span className="section-label">岗位需求描述</span>
              <div className="toolbar">
                <button type="button" className="ghost-btn" onClick={clearJd}>
                  清空
                </button>
                <select
                  aria-label="导入模板"
                  defaultValue=""
                  onChange={(e) => {
                    if (e.target.value) applyTemplate(e.target.value);
                    e.target.value = "";
                  }}
                >
                  <option value="" disabled>
                    模板导入
                  </option>
                  {Object.entries(JD_TEMPLATES).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v.label}
                    </option>
                  ))}
                </select>
                <button type="button" className="ghost-btn" onClick={saveCurrentJd}>
                  保存常用
                </button>
                {savedList.length ? (
                  <select
                    aria-label="常用岗位"
                    defaultValue=""
                    onChange={(e) => {
                      const item = savedList.find((x) => x.id === e.target.value);
                      if (item) setJd(item.content);
                      e.target.value = "";
                    }}
                  >
                    <option value="" disabled>
                      常用岗位
                    </option>
                    {savedList.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.title}
                      </option>
                    ))}
                  </select>
                ) : null}
              </div>
            </div>
            <textarea
              className="jd-input"
              value={jd}
              onChange={(e) => setJd(e.target.value)}
              placeholder="粘贴招聘岗位需求…"
              rows={12}
            />
            <button
              type="button"
              className="linkish"
              onClick={() => setShowExample((v) => !v)}
            >
              {showExample ? "收起岗位示例" : "展开岗位示例参考"}
            </button>
            {showExample ? (
              <pre className="example">{JD_TEMPLATES.python.content}</pre>
            ) : null}
          </div>

          {error ? <p className="error">{error}</p> : null}
        </form>

        <div className="card right-card" id="profile">
          <div className="card-title">AI 筛选结果</div>
          {result ? (
            <ResultView
              data={result}
              jobIdx={jobIdx}
              setJobIdx={setJobIdx}
              skillsOpen={skillsOpen}
              setSkillsOpen={setSkillsOpen}
              reasonsOpen={reasonsOpen}
              setReasonsOpen={setReasonsOpen}
              onExport={exportReport}
              onRematch={() => void runAnalyze()}
              onCopyJd={copyJd}
            />
          ) : (
            <EmptyState hasFile={!!file} hasJd={!!jd.trim()} />
          )}
        </div>
      </section>

      <div className="cta-bar">
        <button
          className="cta"
          type="button"
          disabled={loading}
          onClick={() => void runAnalyze()}
        >
          {loading ? "分析中…" : "一键匹配分析"}
        </button>
      </div>

      {loading ? (
        <div className="loading-mask" role="alert" aria-live="polite">
          <div className="spinner" />
          <p>AI 解析简历并匹配岗位需求中…</p>
        </div>
      ) : null}

      <footer className="foot">ResumeInsight · 智析简历</footer>
    </div>
  );
}

function EmptyState({ hasFile, hasJd }: { hasFile: boolean; hasJd: boolean }) {
  return (
    <div className="empty">
      <div className="empty-art" aria-hidden>
        <span />
        <span />
      </div>
      <h2>等待开始筛选</h2>
      <p>
        {!hasFile
          ? "请先在左侧上传 PDF 简历"
          : !hasJd
            ? "请填写岗位需求描述"
            : "点击底部「一键匹配分析」生成结果"}
      </p>
    </div>
  );
}

function ResultView({
  data,
  jobIdx,
  setJobIdx,
  skillsOpen,
  setSkillsOpen,
  reasonsOpen,
  setReasonsOpen,
  onExport,
  onRematch,
  onCopyJd,
}: {
  data: AnalyzeResponse;
  jobIdx: number;
  setJobIdx: (n: number | ((p: number) => number)) => void;
  skillsOpen: boolean;
  setSkillsOpen: (v: boolean | ((p: boolean) => boolean)) => void;
  reasonsOpen: boolean;
  setReasonsOpen: (v: boolean | ((p: boolean) => boolean)) => void;
  onExport: () => void;
  onRematch: () => void;
  onCopyJd: () => void;
}) {
  const { match: m, advice: a, resume_detection: d, key_info: k } = data;
  const jobs = a.job_suggestions;
  const job = jobs[Math.min(jobIdx, Math.max(0, jobs.length - 1))];
  const conf = Math.max(0, Math.min(100, d.confidence));
  const ring = 2 * Math.PI * 34;
  const dash = (conf / 100) * ring;
  const tone =
    a.screening.priority === "高" ? "pos" : a.screening.priority === "中" ? "mid" : "neg";

  return (
    <div className="result">
      <section className="block-slice detect-card">
        <div className="detect-row">
          <div className={`status-pill ${d.is_resume ? "ok" : "bad"}`}>
            {d.is_resume ? "简历判别通过" : "非简历"}
          </div>
          <div className="ring-wrap" title={d.reason}>
            <svg viewBox="0 0 80 80" className="ring">
              <circle cx="40" cy="40" r="34" className="ring-bg" />
              <circle
                cx="40"
                cy="40"
                r="34"
                className="ring-fg"
                strokeDasharray={`${dash} ${ring}`}
              />
            </svg>
            <div className="ring-label">
              <strong>{conf.toFixed(0)}%</strong>
              <span>置信度</span>
            </div>
          </div>
        </div>
        <div className="signal-tags">
          {(d.signals.length ? d.signals : ["结构特征"]).slice(0, 8).map((s) => (
            <span key={s} className="chip" title={s}>
              {s}
            </span>
          ))}
        </div>
      </section>

      <section className={`block-slice decision-card tone-${tone}`}>
        <div className="decision-top">
          <div>
            <p className="meta-label">筛选结论</p>
            <h2 className="decision">
              <span className="decision-icon" aria-hidden>
                {tone === "pos" ? "●" : tone === "mid" ? "▲" : "!"}
              </span>
              {a.screening.decision}
            </h2>
            <p className="decision-sum">{softenSummary(a.screening.summary)}</p>
          </div>
          <span className={`prio prio-${tone}`}>优先级 {a.screening.priority}</span>
        </div>
        <button
          type="button"
          className="linkish"
          onClick={() => setReasonsOpen((v) => !v)}
        >
          {reasonsOpen ? "收起不匹配明细" : "展开不匹配明细"}
        </button>
        {reasonsOpen ? (
          <div className="detail-box">
            <p className="meta-label">依据</p>
            <ul>
              {a.screening.reasons.map((r) => (
                <li key={r}>{r}</li>
              ))}
            </ul>
            {a.screening.risks.length ? (
              <>
                <p className="meta-label">风险</p>
                <ul>
                  {a.screening.risks.map((r) => (
                    <li key={r}>{r}</li>
                  ))}
                </ul>
              </>
            ) : null}
            <p className="meta-label">下一步</p>
            <ul>
              {a.screening.next_steps.map((r) => (
                <li key={r}>{r}</li>
              ))}
            </ul>
          </div>
        ) : null}
      </section>

      <section className="block-slice score-card">
        <div className="score-main tippable">
          <p className="meta-label">
            综合匹配分
            <span className="tip">综合技能、年限、项目与岗位关键词加权得出</span>
          </p>
          <div className="score-line">
            <AnimatedNumber value={m.score} />
            <small>满分 100 · {scoreGrade(m.score)}</small>
          </div>
        </div>
        <div className="meter-cards">
          <ProgressCard label="技能匹配率" value={m.skill_match_rate} />
          <ProgressCard label="经验相关性" value={m.experience_relevance} />
          {m.ai_score != null ? <ProgressCard label="AI 精评分" value={m.ai_score} /> : null}
        </div>
        <button
          type="button"
          className="linkish"
          onClick={() => setSkillsOpen((v) => !v)}
        >
          {skillsOpen ? "收起技能缺失清单" : "查看技能缺失清单"}
        </button>
        {skillsOpen ? (
          <div className="detail-box">
            <p className="meta-label">已命中</p>
            <div className="chips">
              {m.matched_keywords.length ? (
                m.matched_keywords.map((t) => (
                  <span key={t} className="chip on">
                    {t}
                  </span>
                ))
              ) : (
                <span className="muted-text">暂无</span>
              )}
            </div>
            <p className="meta-label">岗位要求未匹配</p>
            <div className="chips">
              {m.missing_keywords.length ? (
                m.missing_keywords.map((t) => (
                  <span key={t} className="chip miss">
                    {t}
                  </span>
                ))
              ) : (
                <span className="muted-text">无明显缺失</span>
              )}
            </div>
          </div>
        ) : null}
        <p className="meta-note">
          {data.cached ? "缓存结果 · " : ""}
          {data.ai_used ? "AI 分析依据" : "本地分析依据"} · {data.parse_result.pages} 页
        </p>
      </section>

      <div className="two-cards">
        <section className="mini-card">
          <div className="mini-head">
            <h3>适配推荐岗位</h3>
            {jobs.length > 1 ? (
              <div className="switcher">
                <button
                  type="button"
                  className="ghost-btn"
                  onClick={() =>
                    setJobIdx((i) => (i - 1 + jobs.length) % jobs.length)
                  }
                >
                  上一个
                </button>
                <button
                  type="button"
                  className="ghost-btn"
                  onClick={() => setJobIdx((i) => (i + 1) % jobs.length)}
                >
                  下一个
                </button>
              </div>
            ) : null}
          </div>
          {job ? (
            <>
              <div className="job-title-row">
                <strong>{job.title}</strong>
                <span>{job.fit_score.toFixed(0)}</span>
              </div>
              <p>{job.reason}</p>
              <div className="chips">
                {job.matched_signals.map((s) => (
                  <span key={s} className="chip on">
                    {s}
                  </span>
                ))}
              </div>
              <small className="muted-text">
                {jobIdx + 1} / {jobs.length}
              </small>
            </>
          ) : (
            <p className="muted-text">暂无推荐</p>
          )}
        </section>

        <section className="mini-card">
          <h3>简历优化建议</h3>
          <ol className="tips">
            {a.optimization_tips.map((t) => (
              <li key={t}>
                <p>{t}</p>
                <small className="example-tip">
                  示例：在对应经历中用「动作 + 技术 + 结果」改写，如「使用 Redis
                  缓存将接口 P99 降低 30%」。
                </small>
              </li>
            ))}
          </ol>
        </section>
      </div>

      <section className="block-slice info-lite">
        <div className="info-grid">
          <div>
            <span>姓名</span>
            <strong>{k.basic.name || "—"}</strong>
          </div>
          <div>
            <span>电话</span>
            <strong>{k.basic.phone || "—"}</strong>
          </div>
          <div>
            <span>邮箱</span>
            <strong>{k.basic.email || "—"}</strong>
          </div>
          <div>
            <span>意向</span>
            <strong>{k.job.intention || "—"}</strong>
          </div>
        </div>
      </section>

      <div className="result-actions">
        <button type="button" className="ghost-btn solid" onClick={onExport}>
          导出筛选报告
        </button>
        <button type="button" className="ghost-btn solid" onClick={onRematch}>
          重新匹配
        </button>
        <button type="button" className="ghost-btn solid" onClick={onCopyJd}>
          复制岗位需求
        </button>
      </div>
    </div>
  );
}

function ProgressCard({ label, value }: { label: string; value: number }) {
  const low = value < 40;
  return (
    <div className="prog-card">
      <div className="prog-top">
        <span>{label}</span>
        <strong className={low ? "low" : ""}>{value.toFixed(1)}</strong>
      </div>
      <div className="prog-bar">
        <i
          className={low ? "warn" : ""}
          style={{ width: `${Math.max(0, Math.min(100, value))}%` }}
        />
      </div>
    </div>
  );
}

function AnimatedNumber({ value }: { value: number }) {
  const [n, setN] = useState(0);
  useEffect(() => {
    let raf = 0;
    const start = performance.now();
    const from = 0;
    const dur = 650;
    const tick = (t: number) => {
      const p = Math.min(1, (t - start) / dur);
      setN(from + (value - from) * (1 - (1 - p) ** 3));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value]);
  return <p className="big-score">{n.toFixed(1)}</p>;
}

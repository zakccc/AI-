# AI 赋能的智能简历分析系统

基于 FastAPI + React 的智能简历分析系统，覆盖需求文档中的全部必选模块，并实现 AI 精评分、Redis/内存缓存等加分项。

## 在线验收地址

详细说明见 [DEPLOY.md](./DEPLOY.md)。

| 用途 | 地址 |
|------|------|
| **完整系统（推荐验收）** | https://blogging-boot-select-allocation.trycloudflare.com |
| GitHub Pages 前端 | https://zakccc.github.io/AI-/ |
| 代码仓库 | https://github.com/zakccc/AI- |

> GitHub Pages 需在仓库 **Settings → Pages** 中选择 Source 为 `gh-pages` / root（若尚未开启）。长期稳定托管可用 Render Blueprint：见 `DEPLOY.md`。

## 功能对照

| 模块 | 实现 |
|------|------|
| 模块一 上传与解析 | `POST /api/analyze` 上传单个 PDF，pdfplumber 多页提取 + 文本清洗分段 |
| 模块二 关键信息提取 | OpenAI 兼容大模型抽取；无 Key 时自动回退规则引擎 |
| 模块三 评分与匹配 | 关键词提取、技能匹配率、经验相关性；可选 AI 精评分 |
| 模块四 结果与缓存 | 结构化 JSON；Redis 优先，失败回退内存缓存 |
| 模块五 前端页面 | Vite + React，支持 GitHub Pages 部署 |

## 项目结构

```
├── backend/                 # FastAPI 服务
│   ├── app/
│   │   ├── main.py          # 接口入口
│   │   ├── config.py
│   │   ├── models/
│   │   └── services/        # PDF / 清洗 / AI / 匹配 / 缓存
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                # React 前端
├── .github/workflows/       # GitHub Pages 自动部署
├── docker-compose.yml
└── 项目需求文档.md
```

## 快速开始

### 1. 启动后端

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows；Linux/macOS 用 cp
uvicorn app.main:app --reload --port 8000
```

可选：在 `.env` 中配置 AI（DeepSeek / 通义 / OpenAI 等兼容接口）：

```env
AI_API_KEY=sk-xxx
AI_BASE_URL=https://api.deepseek.com/v1
AI_MODEL=deepseek-chat
REDIS_URL=redis://localhost:6379/0
```

未配置 `AI_API_KEY` 时，系统仍可运行（规则抽取 + 规则评分）。

可选启动 Redis：

```bash
docker compose up redis -d
```

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

浏览器打开 http://localhost:5173

### 3. 生成示例简历 PDF

```bash
cd backend
python scripts/generate_sample_pdf.py
```

## 接口说明

### `GET /api/health`

健康检查：AI 是否启用、缓存后端类型。

### `POST /api/analyze`

表单字段：

- `file`：PDF 文件
- `job_description`：岗位需求文本
- `use_cache`：是否读缓存（默认 `true`）

返回 JSON 包含 `parse_result`、`key_info`、`match`、`cached`、`ai_used`。

### `POST /api/parse`

仅解析与关键提取（便于调试）。

交互式文档：http://127.0.0.1:8000/docs

## AI 选型说明

- 默认对接 **OpenAI 兼容 Chat Completions API**（推荐 DeepSeek，成本低、中文表现好）
- 通过 `AI_BASE_URL` / `AI_MODEL` / `AI_API_KEY` 切换模型厂商
- 调用失败自动降级到规则引擎，保证可用性

## 缓存设计

- 缓存 Key = `SHA256(PDF字节 + 岗位描述)`
- 命中后直接返回历史分析结果，避免重复解析与模型调用
- 有 Redis 则用 Redis（TTL 可配）；否则进程内内存缓存

## 性能优化思路

1. 同源缓存去重（文件 + JD）
2. PDF 解析后文本截断送入模型，控制 token
3. 规则分先出结果，再按需 AI 精修
4. 前端 Vite 构建静态资源，GitHub Pages CDN 分发

## 前端部署（GitHub Pages）

1. 将本仓库推送到 GitHub，开启 **Settings → Pages → GitHub Actions**
2. 在仓库 **Settings → Secrets and variables → Actions → Variables** 新增：
   - `VITE_API_BASE` = 已部署后端地址（如 `https://xxx.onrender.com`）
3. 若仓库为 Project Pages，在 `frontend/vite.config.ts` / workflow 中设置 `VITE_BASE=/仓库名/`
4. Push `main` 触发 `.github/workflows/deploy-pages.yml`

### 后端公开部署建议

可选用 Render / Railway / Fly.io 部署 `backend`（可用仓库内 `Dockerfile` 或 `docker-compose.yml`）。

部署后请将后端 CORS 中的前端域名加入 `CORS_ORIGINS`。

## 验收自检清单

- [ ] 上传单页/多页 PDF 可解析
- [ ] 返回姓名/电话/邮箱等关键字段
- [ ] 输入 JD 后输出匹配分、技能匹配率、经验相关性
- [ ] 重复提交相同文件 + JD 返回 `cached: true`
- [ ] 前端可公开访问

## 技术栈

- 后端：Python 3.12、FastAPI、pdfplumber、jieba、httpx、redis
- 前端：React 19、Vite 6、TypeScript
- 部署：GitHub Pages + 任意容器/云函数后端

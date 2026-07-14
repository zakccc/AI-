# 在线部署说明

## 当前可公开访问地址（评审验收）

| 用途 | 地址 |
|------|------|
| **完整系统（推荐）** | https://blogging-boot-select-allocation.trycloudflare.com |
| API 健康检查 | https://blogging-boot-select-allocation.trycloudflare.com/api/health |
| API 文档 | https://blogging-boot-select-allocation.trycloudflare.com/docs |
| 前端 GitHub Pages | https://zakccc.github.io/AI-/ |
| 代码仓库 | https://github.com/zakccc/AI- |

> 完整系统地址通过 Cloudflare Tunnel 公网穿透本机服务，**本机需保持开机且本项目后端在运行**。适合答辩演示与短期验收。

## 长期托管（可选，更稳）

### 方案 A：Render 一键部署前后端（推荐长期）

1. 打开：https://dashboard.render.com/blueprint/new?repo=https://github.com/zakccc/AI-
2. 使用 GitHub 登录并确认 Blueprint（`render.yaml`）
3. 部署完成后获得形如 `https://resume-analyzer.onrender.com` 的永久地址
4. 在 GitHub 仓库 Settings → Secrets and variables → Actions → Variables 中设置：
   - `VITE_API_BASE` = Render 地址（无末尾斜杠）
5. 重新运行 Actions「Deploy Frontend to GitHub Pages」

### 方案 B：仅前端 GitHub Pages + 独立后端

- Frontend：已配置 `.github/workflows/deploy-pages.yml`，`base` 为 `/AI-/`
- Backend：可用 `backend/Dockerfile` 部署到 Railway / Fly.io / 任意容器平台
- 本地临时公网：`cloudflared tunnel --url http://127.0.0.1:8000`

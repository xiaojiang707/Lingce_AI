# 灵测AI 项目报告

## 1. 项目概述

灵测AI 是一个本地部署的 AI 辅助测试管理平台，围绕“项目/产品 -> 需求 -> 测试用例 -> Bug -> 自动化执行 -> 回归 -> 报告 -> 发布准入”的测试闭环设计。项目适合个人测试流程练习、作品集演示、本机自动化验证和小团队质量管理原型。

系统采用前后端分离架构：前端使用 React + Vite + Tailwind CSS 构建 SaaS 风格工作台，后端使用 FastAPI 提供 REST API，数据库默认支持 MySQL 8，本地测试/演示可回退 SQLite。AI 能力通过 OpenAI 兼容网关接入 Qwen、Zhipu 等模型，未配置 API Key 时回退到本地 mock，保证功能可演示。

文档采用三级结构：一级标题为文档名称，二级标题为报告章节，三级标题为具体功能域或操作项。

## 2. 技术架构

| 层级 | 技术/组件 | 说明 |
| --- | --- | --- |
| 前端 | React、Vite、Tailwind CSS、React Router、Axios | 页面路由、状态展示、表单交互、API 调用 |
| 后端 | Python 3.11、FastAPI、Pydantic v2、Uvicorn | API 服务、参数校验、路由组织 |
| 数据库 | MySQL 8、SQLite | MySQL 用于本地持久化，SQLite 用于测试/演示回退 |
| AI 网关 | OpenAI-compatible API | 支持 Qwen、Zhipu、Groq 或其他兼容端点 |
| 自动化 | pytest、npm test、JUnit XML | 本机真实执行白名单命令，解析结果入库 |
| 文档/报告 | Markdown、HTML、PDF、DOCX | 测试报告可导出多种格式 |
| 运维脚本 | PowerShell | 本地启动、停止、状态检查、启动自检 |

## 3. 目录结构

```text
.
├─ backend/                 FastAPI 后端
│  ├─ app/
│  │  ├─ routers/           API 路由
│  │  ├─ schemas/           Pydantic 请求/响应模型
│  │  ├─ services/          业务服务
│  │  └─ database/          数据库连接、建表、种子数据
│  ├─ local_tests/          本机自动化示例测试
│  ├─ scripts/              数据库初始化/迁移脚本
│  └─ tests/                后端测试用例
├─ frontend/                React 前端
│  ├─ src/
│  │  ├─ api/               Axios API 封装
│  │  ├─ components/        通用组件
│  │  ├─ context/           认证和主题上下文
│  │  └─ pages/             业务页面
├─ scripts/                 本地启动/停止/诊断脚本
├─ storage/                 上传文件和报告输出
└─ docs/                    项目报告和接口文档
```

## 4. 主要功能

### 4.1 账号与权限

- 登录、注册、获取当前用户、修改密码。
- 登录审计记录。
- 微信模拟登录配置和 mock 登录。
- 组织成员、角色权限、项目成员分配和个人权限查看。

### 4.2 项目与研发测试闭环

- 项目管理：项目增删改查。
- 产品、迭代、模块管理。
- 需求管理：增删改查、详情、状态流转、关联 Bug、生成测试用例。
- 测试用例管理：增删改查、详情、评审状态流转。
- Bug 管理：增删改查、详情、状态流转、生成回归用例、执行回归。
- 工作流看板：聚合当前迭代需求、用例、缺陷。
- 需求追踪矩阵：关联需求、用例、缺陷和风险。
- 发布准入：发布质量检查、发布报告、发布审批、发布通知。

### 4.3 自动化与执行中心

- 自动化任务管理和运行历史。
- 自动化调度：创建、更新、暂停、恢复、删除、立即执行。
- 白名单本机命令执行，支持：
  - `python -m pytest ...`
  - `py -m pytest ...`
  - `pytest ...`
  - `npm test`
  - `npm run test`
- 测试执行中心：执行环境、测试套件、测试计划、运行历史和运行详情。
- Selenium/Appium 通过 pytest 套件承载，失败日志来自真实本机环境。
- JUnit XML 自动解析并写入 `automation_runs`、`test_runs`、`test_run_results` 等表。

### 4.4 AI 能力

- AI 需求分析。
- AI 生成测试用例。
- AI Bug 分析。
- AI 需求质量评分。
- AI 发布风险分析。
- AI 测试日报。
- AI 助手聊天。
- 企业 AI 中心：模型供应商、Prompt 模板、调用日志、用量统计、审计日志和降级策略。

### 4.5 报告与证据管理

- 测试报告生成、详情查看和导出。
- 支持 Markdown、HTML、PDF、DOCX 导出。
- 报告可聚合需求、用例、Bug、自动化运行、执行中心运行、回归记录和附件证据。
- 文件上传、下载、预览、删除、重新解析、AI 总结。
- 支持文本、DOCX、Excel、PDF 等文件解析能力。

### 4.6 集成能力

- 工作工具集成：Jira、禅道、TAPD、GitLab Issues 等外部事项同步和导入。
- DevOps 集成：代码仓库、CI/CD 流水线、构建记录、构建日志 AI 分析。
- 协作集成：企业微信、飞书、钉钉、Slack、Teams 等通知渠道、告警规则、日报推送和审批流。

## 5. 运行方式

### 5.1 一键启动

在项目根目录执行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-local.ps1 -ForceRestart
```

访问地址：

- 前端：http://127.0.0.1:5173
- 后端健康检查：http://127.0.0.1:8000/api/health
- Swagger：http://127.0.0.1:8000/docs

### 5.2 停止服务

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\stop-local.ps1
```

### 5.3 状态检查

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\status-local.ps1
```

### 5.4 启动自检

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\doctor-local.ps1
```

自检会覆盖 MySQL 服务、后端健康检查、前端页面、当前数据库后端，以及需求、Bug、测试用例数量。

## 6. 数据库与配置

本地 MySQL 配置存放在 `backend/.env`，核心配置如下：

```text
DB_BACKEND=mysql
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_DATABASE=aitestflow
MYSQL_USER=aitestflow_user
```

初始化 MySQL：

```powershell
mysql -u root -p < backend\scripts\mysql_init.sql
```

迁移核心 SQLite 数据到 MySQL：

```powershell
cd backend
python scripts\migrate_sqlite_core_to_mysql.py
```

## 7. AI 模型配置

默认 Qwen Provider：

```text
AI_PROVIDER=qwen
AI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
AI_MODEL=qwen-plus
AI_API_KEY=
AI_TIMEOUT_SECONDS=90
AI_FALLBACK_TO_MOCK=true
```

Zhipu 示例：

```text
AI_PROVIDER=zhipu
AI_BASE_URL=https://open.bigmodel.cn/api/paas/v4
AI_MODEL=glm-4-flash
AI_TIMEOUT_SECONDS=90
```

当 `AI_API_KEY` 为空或供应商请求失败时，AI 接口返回本地 mock 内容，并带有 `mode="mock"` 和 `fallback_reason`。

## 8. 测试与质量保障

后端测试覆盖以下模块：

- 工作工具集成
- 产品闭环
- 二阶段能力
- 本机测试运行器
- 本地启动脚本
- 测试执行中心
- 企业组织权限
- 企业认证
- 企业 AI
- DevOps 服务和集成
- 协作集成
- 自动化任务展示

常用验证命令：

```powershell
cd backend
python -m pytest tests -q
python -m pytest local_tests -q
```

前端构建验证：

```powershell
cd frontend
npm install
npm run build
```

## 9. 部署与 CI

项目提供 `docker-compose.yml`，包含后端和前端服务：

- 后端端口：`8000`
- 前端端口：`5173`
- 后端 SQLite 文件通过 volume 映射

`Jenkinsfile` 包含两个阶段：

- 后端冒烟阶段（`Backend Smoke`）：安装后端依赖并运行 `tests/test_phase2.py`
- 前端构建阶段（`Frontend Build`）：安装前端依赖并执行 `npm run build`

Jenkins 默认未在本机启用。未配置 `JENKINS_URL`、`JENKINS_USER`、`JENKINS_TOKEN` 时，平台会明确返回失败，不生成假的 Jenkins 构建结果。

## 10. 项目结论

灵测AI 已具备一个本地测试管理平台的主要闭环能力：需求管理、用例管理、缺陷管理、自动化执行、AI 辅助、报告导出、组织权限、外部工具集成和协作通知。项目适合作为测试平台原型、质量工程作品集或本地自动化管理工具继续扩展。

后续可重点增强：

- 更完整的真实第三方集成认证。
- 更细粒度的权限控制和数据隔离。
- 自动化执行队列、并发控制和可观测性。
- 报告模板配置和历史趋势分析。
- 前端端到端测试和更完整的 API 契约测试。

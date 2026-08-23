# 灵测AI

灵测AI 是一个本地 AI 辅助测试管理平台，适合个人测试流程练习、作品集演示和本机自动化验证。

# 实际界面
<img width="1877" height="907" alt="PixPin_2026-08-23_14-35-11" src="https://github.com/user-attachments/assets/030474ec-fce2-42d5-b663-8ab3b3462562" />
<img width="1872" height="904" alt="PixPin_2026-08-23_14-35-31" src="https://github.com/user-attachments/assets/a4993111-2dd0-4143-9469-9f23113b0a06" />
<img width="1910" height="932" alt="PixPin_2026-08-23_14-35-51" src="https://github.com/user-attachments/assets/9b7fe493-7674-4223-8a8b-41b6dc26f311" />
<img width="1891" height="937" alt="PixPin_2026-08-23_14-36-15" src="https://github.com/user-attachments/assets/c09ff1cd-6592-4795-9ce5-4d3d68e566f0" />
<img width="1891" height="937" alt="PixPin_2026-08-23_14-36-40" src="https://github.com/user-attachments/assets/1c8b3d6f-8175-415b-a88f-20816c8366d6" />
<img width="1891" height="937" alt="PixPin_2026-08-23_14-37-01" src="https://github.com/user-attachments/assets/c86524ae-92e9-48e1-be06-8c0381433efe" />


## 技术栈

- 前端：React、Vite、Tailwind CSS、React Router、Axios
- 后端：Python 3.11、FastAPI、Pydantic、Uvicorn
- 数据库：MySQL 8 用于本地持久化数据，SQLite 作为测试/演示回退方案
- UI：支持深色/浅色主题的 SaaS 仪表盘，采用 iOS 风格导航

## 本地运行配置

本地 MySQL 配置存放在 `backend/.env`。

```text
DB_BACKEND=mysql
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_DATABASE=aitestflow
MYSQL_USER=aitestflow_user
```

不要提交 `backend/.env`；该文件已被 git 忽略。

## 启动

在项目根目录执行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-local.ps1 -ForceRestart
```

打开：

- 前端：http://127.0.0.1:5173
- 后端健康检查：http://127.0.0.1:8000/api/health
- Swagger：http://127.0.0.1:8000/docs

## 停止

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\stop-local.ps1
```

## 查看状态

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\status-local.ps1
```

## 启动自检

如果本地依赖、端口或 MySQL 状态看起来异常，可以在启动前运行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\doctor-local.ps1
```

状态脚本会检查：

- MySQL 服务
- 后端健康检查接口
- 前端仪表盘页面
- 当前数据库后端
- 需求、Bug 和测试用例数量

## 演示登录

- Email：`demo@aitestflow.local`
- Password：`demo`

## 查看 MySQL 数据

PowerShell：

```powershell
$env:MYSQL_PWD='AITestFlow@local2026'
mysql -u aitestflow_user aitestflow
```

常用 SQL：

```sql
SHOW TABLES;
SELECT * FROM requirements LIMIT 10;
SELECT * FROM bugs LIMIT 10;
SELECT * FROM test_cases LIMIT 10;
```

DataGrip 连接：

- 主机：`127.0.0.1`
- 端口：`3306`
- 用户：`aitestflow_user`
- 数据库：`aitestflow`

## 当前模块

- 登录和个人资料
- Dashboard
- 产品、迭代和模块
- 需求
- 测试用例
- Bug 和回归闭环
- 工作流看板和追踪矩阵
- 发布门禁
- 本地 pytest / npm 自动化中心，包含 pytest 承载的 Selenium/Appium 套件
- AI 助手，支持 Qwen/Zhipu 就绪的云模型回退
- 报告
- 协作模拟集成

## 本地真实自动化

自动化现在已经接入本机执行，不再只是返回模拟日志。

后端会运行白名单内的本地自动化命令，并将结果写入 MySQL。Selenium/Appium 通过 pytest 套件承载，因此浏览器驱动、移动设备或 Appium Server 的问题会以真实失败日志展示，不再返回模拟结果。pytest 默认在 backend 工作目录中执行：

```powershell
cd backend
python -m pytest local_tests -q
```

在 Web 应用中，可以创建自动化任务或执行套件，并使用类似下面的命令：

```text
python -m pytest local_tests -q
```

如需添加自己的真实测试，请将 pytest 文件放到 `backend/local_tests` 下，或把命令指向 backend 工作区内的其他 pytest 路径。Selenium/Appium 套件也应通过 `pytest ...` 或 `python -m pytest ...` 启动，这样平台才能解析 JUnit 输出。运行结果、通过率、耗时、日志和用例级结果会写入 MySQL 表，例如 `automation_runs`、`test_runs` 和 `test_run_results`。

支持的命令形式：

```text
python -m pytest ...
py -m pytest ...
pytest ...
npm test
npm run test
```

NPM 命令默认在 `frontend` 目录中执行。如有需要，可通过 `AITESTFLOW_NPM_WORKDIR` 覆盖。非支持命令会被直接拒绝，不再替换为示例运行。

Jenkins 默认不在本机启用。未配置 `JENKINS_URL`、`JENKINS_USER`、`JENKINS_TOKEN` 时，Jenkins 流水线会明确失败，平台不会生成假的 Jenkins 构建结果。

## 真实 AI 模型

AI API 会优先使用真实的 OpenAI 兼容云模型；如果未配置 key，则回退到本地模拟输出。

默认 Qwen Provider：

```text
AI_PROVIDER=qwen
AI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
AI_MODEL=qwen-plus
AI_API_KEY=
AI_TIMEOUT_SECONDS=90
AI_FALLBACK_TO_MOCK=true
```

将 DashScope / 百炼 API key 写入 `backend/.env` 的 `AI_API_KEY`，然后重启后端。同一个网关也可以通过修改 `AI_PROVIDER`、`AI_BASE_URL` 和 `AI_MODEL` 指向 Zhipu、Groq 或其他 OpenAI 兼容端点。

当前本地 Zhipu 示例：

```text
AI_PROVIDER=zhipu
AI_BASE_URL=https://open.bigmodel.cn/api/paas/v4
AI_MODEL=glm-4-flash
AI_TIMEOUT_SECONDS=90
```

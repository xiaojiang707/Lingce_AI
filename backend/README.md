# 灵测AI 后端

这是 灵测AI 的 FastAPI 后端服务。

## 运行环境

- Python 3.11
- FastAPI
- Pydantic v2
- Uvicorn
- MySQL 8，通过 PyMySQL 连接
- SQLite 作为测试或演示模式的回退方案

## 数据库

本地个人部署默认使用 MySQL。

```text
DB_BACKEND=mysql
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_DATABASE=aitestflow
MYSQL_USER=aitestflow_user
```

当前生效的配置文件是 `backend/.env`。

## 只启动后端

```powershell
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

健康检查：

```text
http://127.0.0.1:8000/api/health
```

Swagger：

```text
http://127.0.0.1:8000/docs
```

## MySQL 初始化

创建本地数据库和用户：

```powershell
cd C:\Users\15516\Documents\测试平台
mysql -u root -p < backend\scripts\mysql_init.sql
```

将核心 SQLite 数据迁移到 MySQL：

```powershell
cd backend
python scripts\migrate_sqlite_core_to_mysql.py
```

## 演示登录

- Email：`demo@aitestflow.local`
- Password：`demo`

## API 分组

- Auth：`/api/auth`
- Dashboard：`/api/dashboard`
- Products：`/api/products`
- Iterations：`/api/iterations`
- Modules：`/api/modules`
- Requirements：`/api/requirements`
- Test cases：`/api/test-cases`
- Bugs：`/api/bugs`
- Workflow：`/api/workflow`
- Reports：`/api/reports`
- Automation：`/api/automation`
- AI 真实/回退：`/api/ai`

## 本地自动化执行

自动化任务和测试执行计划现在会在本机运行白名单内的本地命令。Selenium/Appium 通过 pytest 套件承载，因此日志和失败原因会来自真实的本地浏览器、驱动、Appium Server 或设备环境。

默认 pytest 命令：

```powershell
python -m pytest local_tests -q
```

`backend/.env` 中的相关配置：

```text
AITESTFLOW_TEST_WORKDIR=./
AITESTFLOW_NPM_WORKDIR=../frontend
AITESTFLOW_TEST_TIMEOUT_SECONDS=120
```

支持的命令形式：

- `python -m pytest ...`
- `py -m pytest ...`
- `pytest ...`
- `npm test`
- `npm run test`

后端会自动追加 JUnit XML 输出文件，解析用例结果，并写入 MySQL：

- `automation_runs`
- `test_runs`
- `test_run_results`

不支持的命令会返回 400，不会被替换成示例 pytest 运行。Selenium/Appium 套件必须使用 `pytest ...`、`python -m pytest ...` 或 `py -m pytest ...` 命令启动，这样平台才能解析 JUnit 输出。

## Qwen / Zhipu 云模型

AI 服务使用 OpenAI 兼容网关，默认通过阿里云百炼 / DashScope 接入 Qwen：

```text
AI_PROVIDER=qwen
AI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
AI_MODEL=qwen-plus
AI_API_KEY=
AI_TIMEOUT_SECONDS=90
AI_FALLBACK_TO_MOCK=true
```

当 `AI_API_KEY` 为空，或供应商请求失败时，`/api/ai/*` 会返回本地模拟内容，并带有 `mode="mock"` 和 `fallback_reason`。

如果要使用 Zhipu 或其他兼容供应商，请在 `backend/.env` 中更新 `AI_PROVIDER`、`AI_BASE_URL`、`AI_MODEL` 和 `AI_API_KEY`，然后重启后端。

Zhipu 示例：

```text
AI_PROVIDER=zhipu
AI_BASE_URL=https://open.bigmodel.cn/api/paas/v4
AI_MODEL=glm-4-flash
AI_TIMEOUT_SECONDS=90
```

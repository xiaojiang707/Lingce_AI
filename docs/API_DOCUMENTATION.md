# 灵测AI 接口文档

## 1. 基础信息

- 服务名称：灵测AI API
- 后端框架：FastAPI
- 默认基础地址：`http://127.0.0.1:8000/api`
- Swagger 地址：`http://127.0.0.1:8000/docs`
- 健康检查：`GET /api/health`

除登录、注册、微信配置和微信模拟登录外，大部分接口需要携带 Bearer Token：

```http
Authorization: Bearer <token>
```

前端默认从 `localStorage` 或 `sessionStorage` 的 `ai-testflow-token` 读取 token，并通过 Axios 拦截器自动附加。

文档采用分级结构：一级标题为文档名称，二级标题按业务模块分组，三级标题按资源或接口子模块细分。接口路径、请求模型名和代码示例保留英文或原始命名，便于直接联调。

## 2. 通用约定

### 2.1 返回格式

接口主要返回 JSON。列表接口返回数组，详情和操作接口返回对象。删除接口通常返回：

```json
{
  "deleted": true,
  "id": 1
}
```

文件下载和报告导出接口返回文件流。

### 2.2 常见错误

| 状态码 | 场景 |
| --- | --- |
| 400 | 参数无效、不支持的自动化命令、业务校验失败 |
| 401 | 未登录或 token 无效 |
| 403 | 权限不足 |
| 404 | 资源不存在 |
| 500 | 服务内部错误、外部供应商调用异常 |

### 2.3 演示账号

```text
Email: demo@aitestflow.local
Password: demo
```

## 3. 健康检查

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 检查后端服务是否可用 |

响应示例：

```json
{
  "status": "ok",
  "service": "灵测AI API"
}
```

## 4. 认证接口

基础路径：`/api/auth`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| POST | `/login` | 登录并返回 token | `LoginRequest` |
| POST | `/register` | 注册并返回 token | `RegisterRequest` |
| GET | `/me` | 获取当前用户 | 无 |
| POST | `/change-password` | 修改当前用户密码 | `ChangePasswordRequest` |
| GET | `/audit-logs` | 获取登录审计日志 | 无 |
| GET | `/wechat/config` | 获取微信登录配置 | 无 |
| POST | `/wechat/mock-login` | 微信模拟登录 | `WeChatMockLoginRequest` |

请求体：

```json
// LoginRequest
{
  "email": "demo@aitestflow.local",
  "password": "demo"
}

// RegisterRequest
{
  "name": "Alex Chen",
  "email": "alex@example.com",
  "password": "Password123"
}

// ChangePasswordRequest
{
  "old_password": "demo",
  "new_password": "NewPassword123"
}

// WeChatMockLoginRequest
{
  "code": "mock-code",
  "nickname": "WeChat User"
}
```

登录/注册响应：

```json
{
  "token": "<jwt-token>",
  "user": {
    "id": 1,
    "name": "Alex Chen",
    "email": "demo@aitestflow.local",
    "role": "AI Test Engineer",
    "created_at": "2026-05-24 10:00:00",
    "auth_provider": "password",
    "is_active": 1,
    "last_login_at": null,
    "organization_role": "viewer",
    "permissions": []
  }
}
```

## 5. 仪表盘接口

基础路径：`/api/dashboard`

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/summary` | 获取质量态势汇总 |

## 6. 项目、产品、迭代、模块

### 6.1 项目 `/api/projects`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `` | 项目列表 | 无 |
| POST | `` | 新建项目 | `ProjectBase` |
| PUT | `/{item_id}` | 更新项目 | `ProjectBase` |
| DELETE | `/{item_id}` | 删除项目 | 无 |

```json
{
  "name": "AI 客服平台",
  "description": "覆盖智能问答、知识库召回和人工转接流程。",
  "status": "进行中"
}
```

### 6.2 产品 `/api/products`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `` | 产品列表 | 无 |
| POST | `` | 新建产品 | `ProductBase` |
| PUT | `/{item_id}` | 更新产品 | `ProductBase` |
| DELETE | `/{item_id}` | 删除产品 | 无 |

```json
{
  "name": "AI 客服平台",
  "version": "v2.8",
  "owner": "Mia",
  "status": "进行中",
  "description": "企业知识库问答平台"
}
```

### 6.3 迭代 `/api/iterations`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `` | 迭代列表 | 无 |
| POST | `` | 新建迭代 | `IterationBase` |
| PUT | `/{item_id}` | 更新迭代 | `IterationBase` |
| DELETE | `/{item_id}` | 删除迭代 | 无 |

```json
{
  "product_id": 1,
  "name": "Sprint 12",
  "version": "v2.8.0",
  "owner": "Alex Chen",
  "start_date": "2026-05-20",
  "end_date": "2026-06-02",
  "status": "测试中",
  "goal": "完成引用来源、需求追踪和发布风险闭环。"
}
```

### 6.4 模块 `/api/modules`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `` | 模块列表 | 无 |
| POST | `` | 新建模块 | `ModuleBase` |
| PUT | `/{item_id}` | 更新模块 | `ModuleBase` |
| DELETE | `/{item_id}` | 删除模块 | 无 |

```json
{
  "product_id": 1,
  "name": "AI Chat",
  "owner": "Mia",
  "status": "活跃",
  "description": "负责智能问答、引用来源和置信度。"
}
```

## 7. 需求、用例、Bug

### 7.1 需求 `/api/requirements`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `` | 需求列表 | 无 |
| POST | `` | 新建需求 | `RequirementBase` |
| GET | `/{item_id}/detail` | 需求详情，含关联用例和 Bug | 无 |
| PUT | `/{item_id}` | 更新需求 | `RequirementBase` |
| DELETE | `/{item_id}` | 删除需求 | 无 |
| POST | `/{item_id}/transition` | 需求状态流转 | `TransitionRequest` |
| POST | `/{item_id}/bugs` | 基于需求创建 Bug | `BugBase` |
| POST | `/{item_id}/generate-cases` | 基于需求生成测试用例 | 无 |

```json
{
  "title": "知识库答案引用来源",
  "priority": "P0",
  "module": "AI Chat",
  "description": "回答需要展示引用来源和置信度。",
  "status": "待评审",
  "iteration_id": 1,
  "module_id": 1,
  "owner": "Mia",
  "acceptance_criteria": "展示来源文档、段落和置信度。",
  "risk_score": 86
}
```

状态流转请求：

```json
{
  "status": "测试中"
}
```

### 7.2 测试用例 `/api/test-cases`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `` | 用例列表 | 无 |
| POST | `` | 新建用例 | `TestCaseBase` |
| GET | `/{item_id}/detail` | 用例详情，含关联需求和 Bug | 无 |
| PUT | `/{item_id}` | 更新用例 | `TestCaseBase` |
| DELETE | `/{item_id}` | 删除用例 | 无 |
| POST | `/{item_id}/review` | 更新评审状态 | `TestCaseReviewRequest` |

```json
{
  "title": "AI 回答展示引用来源",
  "precondition": "用户已登录并存在知识库文档",
  "steps": "提问包含知识库事实的问题\n查看回答底部引用",
  "expected_result": "回答展示来源文档、段落和置信度",
  "priority": "P0",
  "status": "待执行",
  "requirement_id": 1,
  "case_type": "功能",
  "review_status": "待评审",
  "module_id": 1,
  "iteration_id": 1
}
```

评审请求：

```json
{
  "review_status": "已通过"
}
```

### 7.3 Bug `/api/bugs`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `` | Bug 列表 | 无 |
| POST | `` | 新建 Bug | `BugBase` |
| GET | `/{item_id}/detail` | Bug 详情，含需求、回归用例、附件和回归历史 | 无 |
| PUT | `/{item_id}` | 更新 Bug | `BugBase` |
| DELETE | `/{item_id}` | 删除 Bug | 无 |
| POST | `/{item_id}/transition` | Bug 状态流转 | `TransitionRequest` |
| POST | `/{item_id}/generate-regression-case` | 生成回归用例 | 无 |
| POST | `/{item_id}/run-regression` | 执行 Bug 回归 | 无 |

```json
{
  "title": "引用来源偶发为空",
  "description": "AI 回答命中知识库但引用组件未渲染。",
  "severity": "High",
  "status": "新建",
  "assignee": "Mia",
  "requirement_id": 1,
  "test_case_id": 1,
  "iteration_id": 1,
  "environment": "staging",
  "reopen_count": 0,
  "fix_version": "Sprint 12"
}
```

## 8. AI 接口

基础路径：`/api/ai`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| POST | `/analyze-requirement` | 需求分析 | `TextPayload` |
| POST | `/generate-cases` | 生成测试用例建议 | `TextPayload` |
| POST | `/analyze-bug` | Bug 分析 | `TextPayload` |
| POST | `/daily-report` | 生成测试日报 | 无 |
| POST | `/chat` | AI 助手对话 | `ChatRequest` |
| POST | `/requirement-quality` | 需求质量评分 | `TextPayload` |
| POST | `/release-risk` | 发布风险分析 | `TextPayload` |

```json
// TextPayload
{
  "text": "需求、Bug 或测试上下文"
}

// ChatRequest
{
  "message": "帮我分析这个需求的测试点",
  "history": [
    {
      "role": "user",
      "content": "上一轮问题"
    }
  ]
}
```

响应模型：

```json
{
  "title": "AI 分析结果",
  "summary": "摘要",
  "suggestions": ["建议 1", "建议 2"],
  "markdown": "Markdown 格式详情",
  "provider": "qwen",
  "model": "qwen-plus",
  "mode": "live",
  "fallback_reason": ""
}
```

## 9. 自动化接口

基础路径：`/api/automation`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `/tasks` | 自动化任务列表 | 无 |
| POST | `/tasks` | 新建自动化任务 | `AutomationTaskCreate` |
| POST | `/tasks/{task_id}/run` | 运行自动化任务 | 无 |
| GET | `/runs` | 自动化运行历史 | 无 |
| POST | `/runs/{run_id}/cancel` | 取消运行 | 无 |
| GET | `/schedules` | 调度列表 | 无 |
| POST | `/schedules` | 新建调度 | `AutomationScheduleCreate` |
| PUT | `/schedules/{schedule_id}` | 更新调度 | `AutomationScheduleUpdate` |
| DELETE | `/schedules/{schedule_id}` | 删除调度 | 无 |
| POST | `/schedules/{schedule_id}/pause` | 暂停调度 | 无 |
| POST | `/schedules/{schedule_id}/resume` | 恢复调度 | 无 |
| POST | `/schedules/{schedule_id}/run-now` | 立即运行调度 | 无 |
| GET | `/schedule-runs` | 调度运行历史 | 无 |

```json
// AutomationTaskCreate
{
  "name": "核心 API 冒烟测试",
  "target": "python -m pytest local_tests -q",
  "status": "未执行",
  "pass_rate": 0,
  "duration": "-",
  "last_run": "-",
  "logs": ""
}

// AutomationScheduleCreate
{
  "task_id": 1,
  "name": "每日冒烟",
  "mode": "daily",
  "interval_minutes": 1440,
  "weekday": null,
  "run_time": "09:00",
  "enabled": true,
  "retry_limit": 1,
  "retry_delay_minutes": 5
}
```

支持命令：

```text
python -m pytest ...
py -m pytest ...
pytest ...
npm test
npm run test
```

## 10. 报告接口

基础路径：`/api/reports`

| 方法 | 路径 | 说明 | 请求体/参数 |
| --- | --- | --- | --- |
| GET | `` | 报告列表 | 无 |
| POST | `/generate` | 生成报告 | `ReportGenerateRequest` |
| GET | `/{report_id}` | 报告详情 | 无 |
| GET | `/{report_id}/export` | 导出报告 | query：`format` |

```json
{
  "title": "Sprint 12 测试报告",
  "scope_type": "all",
  "scope_id": null,
  "format": "markdown"
}
```

`format` 支持：

- `markdown`
- `html`
- `pdf`
- `docx`

另有兼容导出路径：`GET /api/reports/{report_id}/export` 来自产品运营路由。

## 11. 二阶段能力与文件接口

基础路径：`/api`

| 方法 | 路径 | 说明 | 请求体/参数 |
| --- | --- | --- | --- |
| GET | `/profile` | 获取个人资料 | 无 |
| PUT | `/profile` | 更新个人资料 | `ProfileUpdate` |
| GET | `/integrations` | 获取集成概览 | 无 |
| GET | `/agents` | 获取 AI Agent 列表 | 无 |
| POST | `/agents/{agent_id}/run` | 运行 Agent | 无 |
| GET | `/schedules` | 获取二阶段调度展示 | 无 |
| GET | `/files` | 文件列表 | query：`entity_type`、`entity_id` |
| POST | `/files/upload` | 上传真实文件 | multipart |
| POST | `/files/mock-upload` | 创建兼容 mock 文件 | `MockUploadRequest` |
| GET | `/files/{file_id}/preview` | 文件预览 | 无 |
| GET | `/files/{file_id}/download` | 文件下载 | 无 |
| DELETE | `/files/{file_id}` | 删除文件 | 无 |
| POST | `/files/{file_id}/reparse` | 重新解析文件 | 无 |
| POST | `/files/{file_id}/ai-summary` | 文件 AI 总结 | 无 |
| PUT | `/files/{file_id}/link` | 绑定文件到实体 | `FileLinkRequest` |
| GET | `/files/{file_id}` | 文件详情 | 无 |
| GET | `/collaboration` | 协作能力概览 | 无 |
| GET | `/permissions` | 权限能力概览 | 无 |
| GET | `/devops` | DevOps 能力概览 | 无 |
| GET | `/mobile-automation` | 移动自动化能力概览 | 无 |

```json
// ProfileUpdate
{
  "name": "Alex Chen",
  "role": "AI Test Engineer",
  "bio": "负责测试平台建设",
  "timezone": "Asia/Shanghai",
  "theme": "system"
}

// MockUploadRequest
{
  "name": "payment-failure.log",
  "category": "失败日志"
}

// FileLinkRequest
{
  "entity_type": "bug",
  "entity_id": 1
}
```

上传文件使用 `multipart/form-data`：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| file | file | 文件内容 |
| category | string | 文件分类，默认 `通用附件` |
| entity_type | string | 可选，绑定实体类型 |
| entity_id | integer | 可选，绑定实体 ID |

## 12. 产品运营接口

基础路径：`/api`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `/notifications` | 通知列表 | 无 |
| PUT | `/notifications/{notification_id}/read` | 标记通知已读 | 无 |
| GET | `/comments/{entity_type}/{entity_id}` | 获取实体评论 | 无 |
| POST | `/comments/{entity_type}/{entity_id}` | 创建实体评论 | `CommentCreate` |
| GET | `/reports/{report_id}/export` | 兼容报告导出 | query：`format` |
| POST | `/integrations/{provider}/test` | 测试集成连接 | `IntegrationTestRequest` |

```json
// CommentCreate
{
  "content": "这里需要补充回归证据。"
}

// IntegrationTestRequest
{
  "apiKeyConfigured": false,
  "model": "mock-gpt-4.1"
}
```

## 13. 组织权限接口

基础路径：`/api/org`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `/overview` | 组织、团队、成员、角色概览 | 无 |
| POST | `/members/invite` | 邀请成员 | `InviteMemberRequest` |
| PUT | `/members/{member_id}/role` | 修改成员角色 | `MemberRoleUpdateRequest` |
| PUT | `/members/{member_id}/status` | 修改成员状态 | `MemberStatusUpdateRequest` |
| POST | `/project-members` | 分配项目成员 | `ProjectMemberRequest` |
| GET | `/my-permissions` | 获取当前用户权限 | 无 |

```json
// InviteMemberRequest
{
  "name": "Nora",
  "email": "nora@example.com",
  "role_key": "tester",
  "team_id": 1
}

// ProjectMemberRequest
{
  "project_id": 1,
  "user_id": 1,
  "project_role": "测试负责人"
}
```

## 14. 工作工具集成

基础路径：`/api/work-tools`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `/providers` | 支持的工作工具供应商 | 无 |
| GET | `/connections` | 连接列表 | 无 |
| POST | `/connections` | 新建连接 | `WorkToolConnectionCreate` |
| POST | `/connections/{connection_id}/test` | 测试连接 | 无 |
| POST | `/connections/{connection_id}/sync` | 同步外部事项 | 无 |
| GET | `/connections/{connection_id}/items` | 获取连接下的事项 | 无 |
| POST | `/items/{item_id}/import` | 导入外部事项 | 无 |
| GET | `/sync-history` | 同步历史 | 无 |

```json
{
  "provider": "jira",
  "name": "Jira 测试项目",
  "base_url": "https://jira.example.com",
  "project_key": "AITF",
  "auth_type": "token",
  "token": "secret-token"
}
```

## 15. DevOps 接口

基础路径：`/api/devops`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `/repositories` | 仓库列表 | 无 |
| POST | `/repositories` | 新建仓库连接 | `RepositoryCreate` |
| POST | `/repositories/{repository_id}/test` | 测试仓库连接 | 无 |
| GET | `/pipelines` | 流水线列表 | 无 |
| POST | `/pipelines` | 新建流水线 | `PipelineCreate` |
| POST | `/pipelines/{pipeline_id}/trigger` | 触发流水线 | 无 |
| GET | `/builds` | 构建记录 | 无 |
| POST | `/builds/{build_id}/analyze-log` | AI 分析构建日志 | 无 |

```json
// RepositoryCreate
{
  "provider": "GitHub",
  "name": "ai-testflow",
  "repo_url": "https://github.com/example/ai-testflow",
  "default_branch": "main",
  "token": ""
}

// PipelineCreate
{
  "repository_id": 1,
  "name": "后端 CI",
  "provider": "Jenkins",
  "trigger_type": "manual",
  "config_ref": "Jenkinsfile"
}
```

## 16. 测试执行中心

基础路径：`/api/execution`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `/environments` | 执行环境列表 | 无 |
| POST | `/environments` | 新建执行环境 | `ExecutionEnvironmentCreate` |
| GET | `/suites` | 测试套件列表 | 无 |
| POST | `/suites` | 新建测试套件 | `TestSuiteCreate` |
| GET | `/plans` | 测试计划列表 | 无 |
| POST | `/plans` | 新建测试计划 | `TestPlanCreate` |
| POST | `/plans/{plan_id}/run` | 运行测试计划 | 无 |
| GET | `/runs` | 测试运行历史 | 无 |
| GET | `/runs/{run_id}` | 测试运行详情 | 无 |
| POST | `/runs/{run_id}/ai-analysis` | AI 分析运行结果 | 无 |

```json
// ExecutionEnvironmentCreate
{
  "name": "本机 pytest",
  "runner_type": "pytest",
  "base_url": "http://127.0.0.1",
  "capabilities": "local, junit",
  "status": "online"
}

// TestSuiteCreate
{
  "name": "本机冒烟测试",
  "framework": "pytest",
  "suite_type": "smoke",
  "command": "python -m pytest local_tests -q",
  "case_count": 3
}

// TestPlanCreate
{
  "name": "每日冒烟计划",
  "environment_id": 1,
  "suite_id": 1,
  "schedule": "manual",
  "owner": "Alex Chen"
}
```

## 17. 企业 AI 中心

基础路径：`/api/enterprise-ai`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `/providers` | AI 供应商列表 | 无 |
| POST | `/providers` | 新建 AI 供应商 | `AIProviderCreate` |
| POST | `/providers/{provider_id}/test` | 测试供应商 | 无 |
| GET | `/prompt-templates` | Prompt 模板列表 | 无 |
| POST | `/prompt-templates` | 新建 Prompt 模板 | `PromptTemplateCreate` |
| POST | `/invoke` | 使用供应商和模板试运行 | `AIInvokeRequest` |
| GET | `/invocations` | 调用日志 | 无 |
| GET | `/usage` | Token 和用量统计 | 无 |
| GET | `/audit` | AI 审计日志 | 无 |
| GET | `/fallback-policy` | 降级策略 | 无 |

```json
// AIProviderCreate
{
  "name": "Qwen",
  "provider_type": "qwen",
  "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
  "model": "qwen-plus",
  "api_key": "",
  "fallback_provider": "mock-local",
  "status": "enabled"
}

// PromptTemplateCreate
{
  "name": "需求质量分析",
  "scenario": "requirement_quality",
  "system_prompt": "你是资深测试专家。",
  "user_prompt": "请分析以下需求：{{input}}",
  "version": "v1"
}

// AIInvokeRequest
{
  "provider_id": 1,
  "template_id": 1,
  "input_text": "需求内容",
  "scenario": "requirement_quality"
}
```

## 18. 协作集成接口

基础路径：`/api/collab`

| 方法 | 路径 | 说明 | 请求体 |
| --- | --- | --- | --- |
| GET | `/providers` | 协作供应商列表 | 无 |
| GET | `/channels` | 通知渠道列表 | 无 |
| POST | `/channels` | 新建通知渠道 | `ChannelCreate` |
| POST | `/channels/{channel_id}/test` | 测试通知渠道 | 无 |
| GET | `/alert-rules` | 告警规则列表 | 无 |
| POST | `/alert-rules` | 新建告警规则 | `AlertRuleCreate` |
| POST | `/daily-reports/send` | 发送日报 | `DailyReportSend` |
| GET | `/approvals` | 审批列表 | 无 |
| POST | `/approvals` | 发起审批 | `ApprovalCreate` |
| PUT | `/approvals/{approval_id}/decision` | 审批决策 | `ApprovalDecision` |
| GET | `/messages` | 消息记录 | 无 |

```json
// ChannelCreate
{
  "provider": "feishu",
  "name": "测试通知群",
  "webhook_url": "https://open.feishu.cn/webhook/xxx",
  "secret": "",
  "status": "enabled"
}

// AlertRuleCreate
{
  "name": "自动化失败告警",
  "event_type": "automation_failed",
  "channel_id": 1,
  "severity": "high",
  "enabled": true
}

// ApprovalDecision
{
  "decision": "approved"
}
```

## 19. 工作流接口

基础路径：`/api/workflow`

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/board` | 研发测试工作流看板 |
| GET | `/traceability` | 需求追踪矩阵 |
| GET | `/release-gate` | 发布准入数据 |
| POST | `/release-gate/report` | 创建发布报告 |
| POST | `/release-gate/approval` | 创建发布审批 |
| POST | `/release-gate/notify` | 发送发布通知 |

## 20. 前端页面与接口对应关系

| 页面路径 | 页面 | 主要接口 |
| --- | --- | --- |
| `/login` | 登录页 | `/api/auth/*` |
| `/dashboard` | 质量态势总览 | `/api/dashboard/summary` |
| `/projects` | 项目管理 | `/api/projects` |
| `/products` | 产品/版本/迭代 | `/api/products`、`/api/iterations`、`/api/modules` |
| `/workflow` | 工作流看板 | `/api/workflow/board` |
| `/traceability` | 需求追踪矩阵 | `/api/workflow/traceability` |
| `/iteration-quality` | 发布准入工作台 | `/api/workflow/release-gate` |
| `/requirements` | 需求管理 | `/api/requirements`、`/api/ai/*` |
| `/test-cases` | 测试用例 | `/api/test-cases`、`/api/ai/*` |
| `/bugs` | Bug 管理 | `/api/bugs`、`/api/ai/*` |
| `/automation` | 自动化测试 | `/api/automation/*` |
| `/execution` | 测试执行中心 | `/api/execution/*` |
| `/reports` | 测试报告 | `/api/reports/*` |
| `/assistant` | AI 助手 | `/api/ai/chat` |
| `/organization` | 组织权限 | `/api/org/*` |
| `/work-tools` | 工作工具集成 | `/api/work-tools/*` |
| `/devops` | 代码仓库与 CI/CD | `/api/devops/*` |
| `/enterprise-ai` | 企业 AI 中心 | `/api/enterprise-ai/*` |
| `/collaboration` | 通知与协作 | `/api/collab/*` |
| `/phase-two` | 二阶段能力中心 | `/api/profile`、`/api/files/*`、`/api/agents` |
| `/profile` | 个人中心 | `/api/profile`、`/api/auth/*` |

## 21. 调用示例

登录：

```powershell
curl -X POST http://127.0.0.1:8000/api/auth/login `
  -H "Content-Type: application/json" `
  -d "{\"email\":\"demo@aitestflow.local\",\"password\":\"demo\"}"
```

携带 token 获取需求列表：

```powershell
curl http://127.0.0.1:8000/api/requirements `
  -H "Authorization: Bearer <token>"
```

生成测试报告：

```powershell
curl -X POST http://127.0.0.1:8000/api/reports/generate `
  -H "Authorization: Bearer <token>" `
  -H "Content-Type: application/json" `
  -d "{\"title\":\"Sprint 12 测试报告\",\"scope_type\":\"all\",\"scope_id\":null,\"format\":\"markdown\"}"
```

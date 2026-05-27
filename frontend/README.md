# 灵测AI 前端

这是 灵测AI 的 React + Vite 前端应用。

## 功能

- Apple 风格的深色 AI SaaS 仪表盘
- 演示登录和注册流程
- 带 token 记忆的受保护路由
- Dashboard、项目、需求、测试用例、Bug、自动化、AI 助手和报告页面
- 通过 Axios 对接 FastAPI 后端
- 个人中心
- 浅色/深色主题切换
- 二阶段集成中心，覆盖 OpenAI、AI Agent、Jenkins、Docker、CI/CD、Selenium、Appium、文件上传、协作和权限

## 运行

```bash
npm install
npm run dev
```

打开 http://localhost:5173。

## 环境变量

如果需要自定义后端地址，可以复制 `.env.example` 为 `.env`。

```bash
VITE_API_BASE_URL=http://localhost:8000/api
```

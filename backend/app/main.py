# 用途：FastAPI 后端应用入口，负责创建应用、注册路由并启动初始化任务。
# 命名原因：main 表示后端应用主入口，是 FastAPI/Python 项目常见入口命名。
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.database.session import initialize_database
from app.routers import ai, auth, automation, bugs, collab, dashboard, devops_enterprise, enterprise_ai, execution, iterations, modules, org, phase2, product_ops, products, projects, reports, requirements, test_cases, work_tools, workflow
from app.services.automation_scheduler_service import start_scheduler


app = FastAPI(
    title="灵测AI API",
    description="灵测AI 测试管理与自动化平台 API。",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    initialize_database()
    start_scheduler()


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "灵测AI API"}


app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(projects.router, prefix="/api/projects", tags=["Projects"])
app.include_router(products.router, prefix="/api/products", tags=["Products"])
app.include_router(iterations.router, prefix="/api/iterations", tags=["Iterations"])
app.include_router(modules.router, prefix="/api/modules", tags=["Modules"])
app.include_router(requirements.router, prefix="/api/requirements", tags=["Requirements"])
app.include_router(test_cases.router, prefix="/api/test-cases", tags=["Test Cases"])
app.include_router(bugs.router, prefix="/api/bugs", tags=["Bugs"])
app.include_router(ai.router, prefix="/api/ai", tags=["AI"])
app.include_router(automation.router, prefix="/api/automation", tags=["Automation"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])
app.include_router(phase2.router, prefix="/api", tags=["Phase Two"])
app.include_router(product_ops.router, prefix="/api", tags=["Product Operations"])
app.include_router(org.router, prefix="/api/org", tags=["Organization"])
app.include_router(work_tools.router, prefix="/api/work-tools", tags=["Work Tools"])
app.include_router(devops_enterprise.router, prefix="/api/devops", tags=["DevOps"])
app.include_router(execution.router, prefix="/api/execution", tags=["Execution Center"])
app.include_router(enterprise_ai.router, prefix="/api/enterprise-ai", tags=["Enterprise AI"])
app.include_router(collab.router, prefix="/api/collab", tags=["Collaboration Integrations"])
app.include_router(workflow.router, prefix="/api/workflow", tags=["Workflow"])


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")

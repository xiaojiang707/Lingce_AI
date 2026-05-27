import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  Bell,
  Bot,
  Bug,
  Building2,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  Cpu,
  FileText,
  Gauge,
  HardDrive,
  KanbanSquare,
  Layers3,
  LayoutDashboard,
  ListChecks,
  LogOut,
  Menu,
  Moon,
  Rocket,
  ShieldCheck,
  Sparkles,
  Sun,
  TestTube2,
  UserCircle,
  Wrench,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { productOpsApi } from "../api/client.js";
import { useAuth } from "../context/AuthContext.jsx";
import { useTheme } from "../context/ThemeContext.jsx";

const COLLAPSED_STORAGE_KEY = "ai-testflow-sidebar-collapsed";

const navGroups = [
  {
    title: "常用",
    items: [
      { to: "/app/dashboard", label: "Dashboard", icon: LayoutDashboard },
      { to: "/app/projects", label: "项目管理", icon: Rocket },
      { to: "/app/products", label: "产品与迭代", icon: Layers3 },
      { to: "/app/requirements", label: "需求管理", icon: FileText },
      { to: "/app/test-cases", label: "测试用例", icon: ClipboardCheck },
      { to: "/app/bugs", label: "Bug 管理", icon: Bug },
    ],
  },
  {
    title: "研发闭环",
    items: [
      { to: "/app/workflow", label: "工作流看板", icon: KanbanSquare },
      { to: "/app/traceability", label: "需求追踪矩阵", icon: ListChecks },
      { to: "/app/iteration-quality", label: "迭代质量总览", icon: ShieldCheck },
    ],
  },
  {
    title: "测试交付",
    items: [
      { to: "/app/automation", label: "自动化测试", icon: TestTube2 },
      { to: "/app/execution", label: "测试执行中心", icon: Cpu },
      { to: "/app/reports", label: "测试报告", icon: Gauge },
      { to: "/app/assistant", label: "AI 助手", icon: Bot },
    ],
  },
  {
    title: "平台运维",
    items: [
      { to: "/app/backend-workbench", label: "后端工作台", icon: HardDrive },
      { to: "/app/devops", label: "DevOps 集成", icon: Cpu },
      { to: "/app/enterprise-ai", label: "企业 AI 设置", icon: Sparkles },
      { to: "/app/collaboration", label: "协作空间", icon: Building2 },
      { to: "/app/phase-two", label: "二期集成中心", icon: Wrench },
    ],
  },
  {
    title: "配置",
    items: [
      { to: "/app/organization", label: "组织权限", icon: Building2 },
      { to: "/app/profile", label: "个人中心", icon: UserCircle },
      { to: "/app/future-features", label: "后续功能", icon: Wrench },
    ],
  },
];

function getInitialCollapsed() {
  return localStorage.getItem(COLLAPSED_STORAGE_KEY) === "true";
}

export default function AppLayout() {
  const { user, logout } = useAuth();
  const { activeTheme, setTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(getInitialCollapsed);
  const [notifications, setNotifications] = useState([]);
  const [showNotifications, setShowNotifications] = useState(false);

  useEffect(() => {
    productOpsApi.notifications().then(setNotifications).catch(() => setNotifications([]));
  }, []);

  useEffect(() => {
    localStorage.setItem(COLLAPSED_STORAGE_KEY, String(collapsed));
  }, [collapsed]);

  const isDashboard = location.pathname === "/app/dashboard" || location.pathname === "/app";
  const pageTitle = useMemo(() => {
    const activeItem = navGroups.flatMap((group) => group.items).find((item) => location.pathname === item.to);
    return activeItem?.label || "个人智能测试工作台";
  }, [location.pathname]);

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const handleBack = () => {
    if (window.history.length > 1) {
      navigate(-1);
      return;
    }
    navigate("/app/dashboard");
  };

  const asideWidthClass = collapsed ? "lg:w-20" : "lg:w-72";
  const mainPaddingClass = collapsed ? "lg:pl-20" : "lg:pl-72";

  return (
    <div className="min-h-screen text-slate-100">
      {open && <button aria-label="关闭侧边栏" className="fixed inset-0 z-20 bg-black/50 lg:hidden" onClick={() => setOpen(false)} />}

      <aside className={`fixed inset-y-0 left-0 z-30 flex h-screen w-72 flex-col border-r border-white/10 bg-black/45 px-3 py-4 backdrop-blur-2xl transition-[transform,width] duration-300 lg:translate-x-0 ${asideWidthClass} ${open ? "translate-x-0" : "-translate-x-full"}`}>
        <div className={`flex shrink-0 items-center gap-3 pb-4 ${collapsed ? "justify-center px-0 lg:flex-col" : "px-3"}`}>
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-white text-slate-950 shadow-glow">
            <Sparkles size={22} />
          </div>
          {!collapsed && (
            <div className="min-w-0 flex-1">
              <div className="truncate text-lg font-semibold tracking-tight">灵测AI</div>
              <div className="truncate text-xs text-slate-400">个人测试工作台</div>
            </div>
          )}
          <button
            onClick={() => setCollapsed((value) => !value)}
            className={`hidden h-9 w-9 shrink-0 items-center justify-center rounded-2xl border border-white/10 bg-white/[0.06] text-slate-300 transition hover:-translate-y-0.5 hover:bg-white/10 hover:text-white lg:flex ${collapsed ? "" : "ml-auto"}`}
            title={collapsed ? "展开侧边栏" : "收起侧边栏"}
            aria-label={collapsed ? "展开侧边栏" : "收起侧边栏"}
          >
            {collapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
          </button>
        </div>

        <div className={`sidebar-scroll thin-scrollbar flex-1 overflow-y-auto overscroll-contain pb-4 ${collapsed ? "px-0" : "px-1"}`}>
          <nav className={collapsed ? "space-y-3" : "space-y-5"}>
            {navGroups.map((group) => (
              <section key={group.title}>
                {!collapsed && <div className="px-3 pb-2 text-xs font-medium uppercase tracking-[0.18em] text-slate-500">{group.title}</div>}
                <div className={`overflow-hidden border border-white/10 bg-white/[0.055] ${collapsed ? "rounded-3xl" : "rounded-[1.35rem]"}`}>
                  {group.items.map((item, index) => {
                    const Icon = item.icon;
                    return (
                      <NavLink
                        key={item.to}
                        to={item.to}
                        title={collapsed ? item.label : undefined}
                        onClick={() => setOpen(false)}
                        className={({ isActive }) =>
                          `flex min-h-[48px] items-center border-white/10 text-sm transition ${index === 0 ? "" : "border-t"} ${collapsed ? "justify-center px-0 py-3" : "gap-3 px-3.5 py-3"} ${isActive ? "bg-white text-slate-950" : "text-slate-300 hover:-translate-y-0.5 hover:bg-white/10 hover:text-white"}`
                        }
                      >
                        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-white/10">
                          <Icon size={17} />
                        </span>
                        {!collapsed && <span className="min-w-0 flex-1 truncate">{item.label}</span>}
                      </NavLink>
                    );
                  })}
                </div>
              </section>
            ))}
          </nav>
        </div>

        <div className="shrink-0 border-t border-white/10 pt-3">
          <div className={`rounded-[1.35rem] border border-white/10 bg-white/[0.06] ${collapsed ? "p-2" : "p-3"}`}>
            {collapsed ? (
              <div className="flex flex-col items-center gap-2">
                <NavLink to="/app/profile" title="个人中心" className="flex h-10 w-10 items-center justify-center rounded-2xl bg-white/10 text-slate-300 transition hover:-translate-y-0.5 hover:bg-white/15 hover:text-white">
                  <UserCircle size={19} />
                </NavLink>
                <button onClick={handleLogout} title="退出登录" aria-label="退出登录" className="flex h-10 w-10 items-center justify-center rounded-2xl border border-white/10 text-slate-300 transition hover:-translate-y-0.5 hover:bg-white/10 hover:text-white">
                  <LogOut size={17} />
                </button>
              </div>
            ) : (
              <>
                <div className="truncate text-sm font-medium">{user?.name || "灵测AI 用户"}</div>
                <div className="mt-1 truncate text-xs text-slate-400">{user?.role || "tester"}</div>
                <button onClick={handleLogout} className="mt-3 flex w-full items-center justify-center gap-2 rounded-2xl border border-white/10 px-3 py-2 text-sm text-slate-300 transition hover:bg-white/10 hover:text-white">
                  <LogOut size={16} />
                  退出登录
                </button>
              </>
            )}
          </div>
        </div>
      </aside>

      <main className={`transition-[padding] duration-300 ${mainPaddingClass}`}>
        <header className="sticky top-0 z-20 border-b border-white/10 bg-surface-950/70 px-4 py-4 backdrop-blur-2xl sm:px-8">
          <div className="flex items-center justify-between gap-4">
            <div className="flex min-w-0 items-center gap-3">
              <button onClick={() => setOpen((value) => !value)} className="rounded-2xl border border-white/10 p-2 text-slate-300 lg:hidden" aria-label="打开侧边栏">
                <Menu size={20} />
              </button>
              {!isDashboard && (
                <button
                  type="button"
                  onClick={handleBack}
                  className="hover-lift flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl border border-white/10 bg-white/[0.06] text-slate-300 transition hover:bg-white/10 hover:text-white"
                  title="返回上一界面"
                  aria-label="返回上一界面"
                >
                  <ArrowLeft size={18} />
                </button>
              )}
              <div className="min-w-0">
                <div className="text-xs uppercase tracking-[0.26em] text-slate-500">智能测试平台</div>
                <div className="mt-1 truncate text-xl font-semibold">{pageTitle}</div>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="relative">
                <button onClick={() => setShowNotifications((value) => !value)} className="hover-lift rounded-2xl border border-white/10 bg-white/[0.06] p-3 text-slate-300 transition hover:bg-white/10 hover:text-white" title="通知中心">
                  <Bell size={18} />
                </button>
                {notifications.some((item) => !item.read) && <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-rose-400" />}
                {showNotifications && (
                  <div className="glass notification-popover absolute right-0 top-14 w-80 rounded-3xl p-3">
                    <div className="mb-2 px-2 text-sm font-semibold">通知中心</div>
                    <div className="thin-scrollbar max-h-80 space-y-2 overflow-auto">
                      {notifications.map((item) => (
                        <button
                          key={item.id}
                          onClick={async () => {
                            const updated = await productOpsApi.markNotificationRead(item.id);
                            setNotifications((current) => current.map((entry) => (entry.id === item.id ? updated : entry)));
                          }}
                          className="w-full rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-left text-sm hover:bg-white/10"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-medium">{item.title}</span>
                            {!item.read && <span className="h-2 w-2 rounded-full bg-blue-400" />}
                          </div>
                          <p className="mt-1 text-xs leading-5 text-slate-400">{item.content}</p>
                        </button>
                      ))}
                      {!notifications.length && <div className="px-2 py-6 text-center text-sm text-slate-400">暂无通知</div>}
                    </div>
                  </div>
                )}
              </div>
              <button onClick={() => setTheme(activeTheme === "dark" ? "light" : "dark")} className="hover-lift rounded-2xl border border-white/10 bg-white/[0.06] p-3 text-slate-300 transition hover:bg-white/10 hover:text-white" title="切换白天/黑夜主题">
                {activeTheme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
              </button>
              <div className="hidden rounded-full border border-emerald-400/25 bg-emerald-400/10 px-4 py-2 text-sm text-emerald-200 sm:block">Local Ready</div>
            </div>
          </div>
        </header>
        <div className="mx-auto max-w-7xl px-4 py-6 sm:px-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

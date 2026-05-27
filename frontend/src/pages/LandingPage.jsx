import { NavLink } from "react-router-dom";
import {
  ArrowRight,
  BellRing,
  Bot,
  Bug,
  CheckCircle2,
  ClipboardCheck,
  Gauge,
  GitBranch,
  Layers3,
  LineChart,
  PlayCircle,
  ShieldCheck,
  Sparkles,
  TestTube2,
} from "lucide-react";

const features = [
  { title: "需求到用例闭环", text: "把需求、评审、用例、缺陷和回归验证串成一条可追踪链路。", icon: ClipboardCheck },
  { title: "AI 测试助手", text: "辅助拆解需求、生成用例、分析缺陷，并给出每日风险摘要。", icon: Bot },
  { title: "自动化执行中心", text: "集中管理接口、UI、移动端自动化任务和执行历史。", icon: TestTube2 },
  { title: "质量报告", text: "沉淀迭代质量、缺陷趋势、通过率和发布准入判断。", icon: Gauge },
  { title: "协作通知", text: "连接团队成员、审批流和消息通知，让风险及时触达。", icon: BellRing },
  { title: "DevOps 集成", text: "对接代码仓库、流水线、构建日志和 AI 失败分析。", icon: GitBranch },
];

const sidebarItems = ["项目管理", "产品与迭代", "需求管理", "测试用例", "Bug 管理", "自动化测试", "后端工作台"];

export default function LandingPage() {
  return (
    <div className="min-h-screen text-white">
      <header className="sticky top-0 z-30 border-b border-white/10 bg-surface-950/75 px-4 py-4 backdrop-blur-2xl sm:px-8">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-white text-slate-950 shadow-glow">
              <Sparkles size={20} />
            </div>
            <div>
              <div className="text-lg font-semibold tracking-tight">灵测AI</div>
              <div className="text-xs text-slate-400">AI 测试管理与交付平台</div>
            </div>
          </div>
          <nav className="hidden items-center gap-6 text-sm text-slate-300 md:flex">
            <a href="#features" className="transition hover:text-white">
              功能
            </a>
            <a href="#workflow" className="transition hover:text-white">
              流程
            </a>
            <a href="#value" className="transition hover:text-white">
              价值
            </a>
          </nav>
          <NavLink to="/app/dashboard" className="inline-flex items-center gap-2 rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950 transition hover:bg-slate-200">
            即刻开始
            <ArrowRight size={16} />
          </NavLink>
        </div>
      </header>

      <main>
        <section className="relative overflow-hidden px-4 pb-14 pt-12 sm:px-8 lg:pt-16">
          <div className="mx-auto grid max-w-7xl items-center gap-10 lg:grid-cols-[0.96fr_1.04fr]">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-emerald-400/20 bg-emerald-400/10 px-4 py-2 text-sm text-emerald-200">
                <CheckCircle2 size={16} />
                覆盖需求、测试、交付和质量决策
              </div>
              <h1 className="mt-7 max-w-4xl text-5xl font-semibold tracking-tight sm:text-7xl">灵测AI</h1>
              <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-300">
                面向研发和测试团队的一体化质量平台，用 AI 加速需求分析、用例设计、缺陷定位、自动化执行和报告沉淀。
              </p>
              <div className="mt-9 flex flex-wrap gap-3">
                <NavLink to="/app/dashboard" className="inline-flex items-center gap-2 rounded-2xl bg-white px-5 py-3 font-medium text-slate-950 transition hover:-translate-y-0.5 hover:bg-slate-200">
                  即刻开始
                  <PlayCircle size={18} />
                </NavLink>
                <a href="#features" className="inline-flex items-center gap-2 rounded-2xl border border-white/10 bg-white/[0.06] px-5 py-3 font-medium text-slate-200 transition hover:-translate-y-0.5 hover:bg-white/10">
                  查看功能
                  <ArrowRight size={18} />
                </a>
              </div>
              <div className="mt-10 grid max-w-2xl gap-3 sm:grid-cols-3">
                {["需求追踪", "AI 分析", "发布准入"].map((item) => (
                  <div key={item} className="rounded-2xl border border-white/10 bg-white/[0.05] px-4 py-3 text-sm text-slate-300">
                    {item}
                  </div>
                ))}
              </div>
            </div>

            <div className="relative">
              <div className="overflow-hidden rounded-[2rem] border border-white/10 bg-slate-950/80 shadow-2xl">
                <div className="flex items-center gap-2 border-b border-white/10 bg-white/[0.04] px-5 py-4">
                  <span className="h-3 w-3 rounded-full bg-rose-400" />
                  <span className="h-3 w-3 rounded-full bg-amber-300" />
                  <span className="h-3 w-3 rounded-full bg-emerald-300" />
                  <span className="ml-3 text-xs text-slate-500">lingce.ai/app/dashboard</span>
                </div>
                <div className="grid min-h-[430px] grid-cols-[188px_1fr]">
                  <aside className="border-r border-white/10 bg-black/35 p-4">
                    <div className="mb-5 flex items-center gap-2 text-sm font-semibold">
                      <Sparkles size={16} />
                      灵测AI
                    </div>
                    <div className="space-y-2">
                      {sidebarItems.map((item, index) => (
                        <div key={item} className={`rounded-xl px-3 py-2 text-xs ${index === 0 ? "bg-white text-slate-950" : "bg-white/[0.05] text-slate-400"}`}>
                          {item}
                        </div>
                      ))}
                    </div>
                  </aside>
                  <div className="p-5">
                    <div className="mb-5 flex items-center justify-between">
                      <div>
                        <div className="text-xs uppercase tracking-[0.24em] text-slate-500">Quality Overview</div>
                        <div className="mt-2 text-2xl font-semibold">质量态势总览</div>
                      </div>
                      <div className="rounded-full border border-emerald-400/25 bg-emerald-400/10 px-3 py-1 text-xs text-emerald-200">Ready</div>
                    </div>
                    <div className="grid gap-3 sm:grid-cols-3">
                      {[
                        ["需求完成率", "86%"],
                        ["自动化通过率", "94%"],
                        ["开放 Bug", "5"],
                      ].map(([label, value]) => (
                        <div key={label} className="rounded-2xl border border-white/10 bg-white/[0.05] p-4">
                          <div className="text-xs text-slate-500">{label}</div>
                          <div className="mt-3 text-2xl font-semibold">{value}</div>
                        </div>
                      ))}
                    </div>
                    <div className="mt-5 rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                      <div className="mb-4 flex items-center justify-between text-sm">
                        <span>AI 风险洞察</span>
                        <Sparkles className="text-cyan-300" size={16} />
                      </div>
                      <div className="space-y-3">
                        {["支付链路回归覆盖不足", "移动端登录用例需要补充", "本次迭代建议增加发布审批"].map((item) => (
                          <div key={item} className="rounded-xl bg-black/25 px-3 py-2 text-xs leading-5 text-slate-300">
                            {item}
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="mt-5 h-24 rounded-2xl border border-cyan-300/20 bg-cyan-300/10 p-4">
                      <LineChart className="mb-3 text-cyan-200" size={18} />
                      <div className="flex h-8 items-end gap-2">
                        {[34, 46, 38, 58, 72, 66, 84].map((height) => (
                          <span key={height} className="flex-1 rounded-t bg-cyan-200/70" style={{ height: `${height}%` }} />
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section id="features" className="px-4 py-12 sm:px-8">
          <div className="mx-auto max-w-7xl">
            <div className="mb-7 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
              <div>
                <div className="text-xs uppercase tracking-[0.28em] text-slate-500">Features</div>
                <h2 className="mt-2 text-3xl font-semibold">把测试团队的核心工作放进一个平台</h2>
              </div>
              <p className="max-w-xl text-sm leading-6 text-slate-400">首页负责介绍和获客，真正业务功能进入软件前端后通过侧边栏展开。</p>
            </div>
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {features.map((feature) => {
                const Icon = feature.icon;
                return (
                  <article key={feature.title} className="glass rounded-[1.5rem] p-5">
                    <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-2xl bg-white text-slate-950">
                      <Icon size={20} />
                    </div>
                    <h3 className="text-lg font-semibold">{feature.title}</h3>
                    <p className="mt-2 text-sm leading-6 text-slate-400">{feature.text}</p>
                  </article>
                );
              })}
            </div>
          </div>
        </section>

        <section id="workflow" className="px-4 py-12 sm:px-8">
          <div className="mx-auto grid max-w-7xl gap-4 lg:grid-cols-4">
            {[
              ["01", "接入项目", "沉淀项目、成员、产品和迭代。"],
              ["02", "生成资产", "AI 辅助分析需求并生成测试用例。"],
              ["03", "执行验证", "运行自动化任务并追踪缺陷。"],
              ["04", "质量决策", "输出报告、风险洞察和发布建议。"],
            ].map(([step, title, text]) => (
              <div key={step} className="rounded-[1.5rem] border border-white/10 bg-white/[0.045] p-5">
                <div className="text-sm text-slate-500">{step}</div>
                <div className="mt-5 text-xl font-semibold">{title}</div>
                <p className="mt-3 text-sm leading-6 text-slate-400">{text}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="value" className="px-4 pb-16 pt-8 sm:px-8">
          <div className="mx-auto grid max-w-7xl gap-4 lg:grid-cols-[1.1fr_0.9fr]">
            <div className="glass rounded-[2rem] p-7">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-white text-slate-950">
                <ShieldCheck size={22} />
              </div>
              <h2 className="text-3xl font-semibold">更快发现风险，更稳完成交付</h2>
              <p className="mt-4 max-w-2xl text-sm leading-7 text-slate-400">
                灵测AI 把散落在文档、表格、流水线和聊天工具里的质量信息聚合到一个工作台，让团队在同一个上下文里推进测试交付。
              </p>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              {[
                [Bug, "缺陷更可控"],
                [Layers3, "迭代更清晰"],
                [Gauge, "报告更及时"],
                [Bot, "AI 更贴近流程"],
              ].map(([Icon, title]) => (
                <div key={title} className="rounded-[1.5rem] border border-white/10 bg-white/[0.05] p-5">
                  <Icon className="text-cyan-300" size={22} />
                  <div className="mt-5 font-semibold">{title}</div>
                </div>
              ))}
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}

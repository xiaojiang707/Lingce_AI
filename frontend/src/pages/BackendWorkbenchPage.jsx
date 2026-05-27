import { useEffect, useMemo, useState } from "react";
import { Activity, AlertTriangle, CheckCircle2, Clock3, Database, HardDrive, Network, Server, ShieldCheck } from "lucide-react";
import { API_BASE_URL, api, dashboardApi } from "../api/client.js";
import PageHeader from "../components/PageHeader.jsx";

function rootHealthUrl() {
  return API_BASE_URL.replace(/\/api\/?$/, "/health");
}

export default function BackendWorkbenchPage() {
  const [state, setState] = useState({ loading: true, health: null, summary: null, latency: null, error: "" });

  useEffect(() => {
    let active = true;
    async function load() {
      const startedAt = performance.now();
      try {
        const [health, summary] = await Promise.all([
          fetch(rootHealthUrl()).then((response) => response.json()),
          dashboardApi.summary(),
        ]);
        if (!active) return;
        setState({
          loading: false,
          health,
          summary,
          latency: Math.round(performance.now() - startedAt),
          error: "",
        });
      } catch (error) {
        if (!active) return;
        setState({
          loading: false,
          health: null,
          summary: null,
          latency: null,
          error: error?.message || "后端状态读取失败",
        });
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const apiRoot = useMemo(() => API_BASE_URL.replace(/\/api\/?$/, ""), []);
  const serviceOk = state.health?.status === "ok";
  const metrics = state.summary?.metrics || [];

  return (
    <div>
      <PageHeader
        eyebrow="Backend Workbench"
        title="后端工作台"
        description="集中查看后端服务、数据库、接口、任务和质量数据状态，方便开发和运维快速定位平台运行情况。"
      />

      <div className="grid gap-4 lg:grid-cols-4">
        <StatusCard
          icon={Server}
          label="后端服务"
          value={serviceOk ? "运行中" : "异常"}
          detail={state.health?.service || "灵测AI API"}
          tone={serviceOk ? "emerald" : "rose"}
        />
        <StatusCard icon={Network} label="API 地址" value={API_BASE_URL} detail={apiRoot} tone="cyan" />
        <StatusCard icon={Clock3} label="响应耗时" value={state.latency ? `${state.latency} ms` : "--"} detail="健康检查 + 概览数据" tone="amber" />
        <StatusCard icon={Database} label="数据源" value="MySQL" detail="本地开发环境" tone="violet" />
      </div>

      {state.error && (
        <div className="mt-5 rounded-3xl border border-rose-400/20 bg-rose-400/10 p-4 text-sm text-rose-200">
          <div className="flex items-center gap-2 font-medium">
            <AlertTriangle size={18} />
            后端状态读取失败
          </div>
          <p className="mt-2 text-rose-200/85">{state.error}</p>
        </div>
      )}

      <div className="mt-6 grid gap-6 xl:grid-cols-[1.05fr_0.95fr]">
        <section className="glass rounded-[2rem] p-6">
          <div className="mb-5 flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.24em] text-slate-500">Runtime</div>
              <h2 className="mt-2 text-xl font-semibold">运行状态</h2>
            </div>
            <div className={`rounded-full border px-3 py-1 text-sm ${serviceOk ? "border-emerald-400/25 bg-emerald-400/10 text-emerald-200" : "border-rose-400/25 bg-rose-400/10 text-rose-200"}`}>
              {serviceOk ? "Healthy" : "Check Required"}
            </div>
          </div>
          <div className="space-y-3">
            {[
              ["健康检查", serviceOk ? "通过" : "未通过", rootHealthUrl()],
              ["认证中间件", "已启用", "Bearer Token"],
              ["API 超时", `${api.defaults.timeout / 1000}s`, "前端请求配置"],
              ["跨域入口", "已配置", apiRoot],
            ].map(([name, value, detail]) => (
              <div key={name} className="flex flex-col gap-2 rounded-2xl border border-white/10 bg-white/[0.04] p-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <div className="font-medium">{name}</div>
                  <div className="mt-1 break-all text-sm text-slate-400">{detail}</div>
                </div>
                <div className="shrink-0 rounded-full bg-white/[0.08] px-3 py-1 text-sm text-slate-200">{value}</div>
              </div>
            ))}
          </div>
        </section>

        <section className="glass rounded-[2rem] p-6">
          <div className="mb-5 flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-white text-slate-950">
              <Activity size={20} />
            </div>
            <div>
              <h2 className="text-xl font-semibold">业务数据概览</h2>
              <p className="text-sm text-slate-400">来自后端 Dashboard 汇总接口</p>
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {metrics.map((metric) => (
              <div key={metric.label} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                <div className="text-sm text-slate-400">{metric.label}</div>
                <div className="mt-3 text-2xl font-semibold">{metric.value}</div>
                {metric.delta && <div className="mt-2 text-xs text-emerald-300">{metric.delta}</div>}
              </div>
            ))}
            {!metrics.length && (
              <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4 text-sm text-slate-400">
                {state.loading ? "正在读取数据..." : "暂无业务数据"}
              </div>
            )}
          </div>
        </section>
      </div>

      <section className="glass mt-6 rounded-[2rem] p-6">
        <div className="mb-5 flex items-center justify-between gap-4">
          <div>
            <div className="text-xs uppercase tracking-[0.24em] text-slate-500">Operations</div>
            <h2 className="mt-2 text-xl font-semibold">后端能力分区</h2>
          </div>
          <HardDrive className="text-slate-400" size={22} />
        </div>
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {[
            [Database, "数据服务", "项目、需求、用例、缺陷、报告等核心数据持久化。"],
            [ShieldCheck, "权限服务", "账号登录、组织角色、项目成员和操作审计。"],
            [Activity, "任务服务", "自动化执行、计划任务、构建分析和通知发送。"],
            [CheckCircle2, "质量服务", "汇总质量趋势、发布准入、AI 洞察和报告导出。"],
          ].map(([Icon, title, text]) => (
            <article key={title} className="rounded-3xl border border-white/10 bg-black/20 p-5">
              <Icon className="text-cyan-300" size={22} />
              <h3 className="mt-5 font-semibold">{title}</h3>
              <p className="mt-2 text-sm leading-6 text-slate-400">{text}</p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}

function StatusCard({ icon: Icon, label, value, detail, tone }) {
  const tones = {
    emerald: "border-emerald-400/20 bg-emerald-400/10 text-emerald-200",
    rose: "border-rose-400/20 bg-rose-400/10 text-rose-200",
    cyan: "border-cyan-300/20 bg-cyan-300/10 text-cyan-200",
    amber: "border-amber-300/20 bg-amber-300/10 text-amber-200",
    violet: "border-violet-300/20 bg-violet-300/10 text-violet-200",
  };

  return (
    <div className={`rounded-[1.5rem] border p-5 ${tones[tone] || tones.cyan}`}>
      <Icon size={22} />
      <div className="mt-5 text-sm opacity-80">{label}</div>
      <div className="mt-2 min-h-[2rem] break-words text-xl font-semibold">{value}</div>
      <div className="mt-2 break-all text-xs opacity-70">{detail}</div>
    </div>
  );
}

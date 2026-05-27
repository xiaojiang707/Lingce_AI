import { useEffect, useState } from "react";
import { Bot, CheckCircle2, Clock3, ShieldAlert, Sparkles } from "lucide-react";
import { dashboardApi } from "../api/client";
import MetricCard from "../components/MetricCard.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

export default function DashboardPage() {
  const [data, setData] = useState(null);

  useEffect(() => {
    dashboardApi.summary().then(setData);
  }, []);

  if (!data) {
    return <div className="text-slate-300">Loading dashboard...</div>;
  }

  const max = Math.max(...data.qualityTrend);
  const points = data.qualityTrend
    .map((value, index) => `${(index / (data.qualityTrend.length - 1)) * 100},${100 - (value / max) * 92}`)
    .join(" ");

  return (
    <div>
      <PageHeader
        eyebrow="Dashboard"
        title="质量态势总览"
        description="从当前迭代视角聚合项目、需求、用例、Bug、自动化执行和 AI 风险洞察，快速判断能不能发版。"
      />
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {data.metrics.map((metric) => (
          <MetricCard key={metric.label} metric={metric} />
        ))}
      </div>

      <section className="glass mt-6 rounded-[2rem] p-6">
        <div className="mb-5 flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="text-sm uppercase tracking-[0.24em] text-slate-500">Current Iteration</div>
            <h2 className="mt-2 text-2xl font-semibold">{data.currentIteration?.name || "Sprint 12"}</h2>
            <p className="mt-2 text-sm leading-6 text-slate-400">{data.currentIteration?.goal}</p>
          </div>
          <StatusBadge value={data.iterationQuality.riskLevel} />
        </div>
        <div className="grid gap-4 md:grid-cols-4">
          <Quality label="需求完成率" value={`${data.iterationQuality.requirementCompletion}%`} />
          <Quality label="用例评审率" value={`${data.iterationQuality.caseReviewRate}%`} />
          <Quality label="开放 Bug" value={data.iterationQuality.openBugs} />
          <div className="rounded-3xl border border-white/10 bg-white/[0.04] p-4">
            <div className="flex items-center justify-between text-sm text-slate-400">
              <span>发布准入</span>
              {data.iterationQuality.canRelease ? <CheckCircle2 className="text-emerald-300" size={18} /> : <ShieldAlert className="text-rose-300" size={18} />}
            </div>
            <div className="mt-3 text-xl font-semibold">{data.iterationQuality.canRelease ? "可进入评审" : "暂不建议发布"}</div>
          </div>
        </div>
      </section>

      <div className="mt-6 grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
        <section className="glass rounded-[2rem] p-6">
          <div className="mb-5 flex items-center justify-between">
            <div>
              <h2 className="text-xl font-semibold">测试通过率趋势</h2>
              <p className="mt-1 text-sm text-slate-400">最近 7 次执行结果</p>
            </div>
            <StatusBadge value="通过" />
          </div>
          <svg viewBox="0 0 100 100" className="h-64 w-full overflow-visible">
            <defs>
              <linearGradient id="trend" x1="0" x2="1">
                <stop offset="0%" stopColor="#60a5fa" />
                <stop offset="100%" stopColor="#5eead4" />
              </linearGradient>
            </defs>
            <polyline fill="none" stroke="url(#trend)" strokeWidth="3" points={points} vectorEffect="non-scaling-stroke" />
            {data.qualityTrend.map((value, index) => (
              <circle key={index} cx={(index / (data.qualityTrend.length - 1)) * 100} cy={100 - (value / max) * 92} r="1.8" fill="#fff" />
            ))}
          </svg>
        </section>

        <section className="glass rounded-[2rem] p-6">
          <div className="mb-5 flex items-center gap-3">
            <div className="rounded-2xl bg-white p-2 text-slate-950">
              <Bot size={20} />
            </div>
            <div>
              <h2 className="text-xl font-semibold">AI 分析结果</h2>
              <p className="text-sm text-slate-400">自动提炼今日风险</p>
            </div>
          </div>
          <div className="space-y-3">
            {data.aiInsights.map((item) => (
              <div key={item} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4 text-sm leading-6 text-slate-200">
                <Sparkles className="mb-2 text-cyan-300" size={16} />
                {item}
              </div>
            ))}
          </div>
        </section>
      </div>

      <section className="glass mt-6 rounded-[2rem] p-6">
        <div className="mb-5 flex items-center justify-between">
          <h2 className="text-xl font-semibold">今日执行任务</h2>
          <Clock3 className="text-slate-400" size={20} />
        </div>
        <div className="grid gap-4 lg:grid-cols-3">
          {data.todayTasks.map((task) => (
            <div key={task.id} className="rounded-3xl border border-white/10 bg-black/20 p-5">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h3 className="font-medium">{task.name}</h3>
                  <p className="mt-1 text-sm text-slate-400">{task.target}</p>
                </div>
                <CheckCircle2 className="text-emerald-300" size={20} />
              </div>
              <div className="mt-5 h-2 rounded-full bg-white/10">
                <div className="h-2 rounded-full bg-gradient-to-r from-blue-400 to-emerald-300" style={{ width: `${task.pass_rate}%` }} />
              </div>
              <div className="mt-3 flex justify-between text-sm text-slate-400">
                <span>{task.pass_rate}%</span>
                <span>{task.last_run}</span>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

function Quality({ label, value }) {
  return (
    <div className="rounded-3xl border border-white/10 bg-white/[0.04] p-4">
      <div className="text-sm text-slate-400">{label}</div>
      <div className="mt-3 text-2xl font-semibold">{value}</div>
    </div>
  );
}

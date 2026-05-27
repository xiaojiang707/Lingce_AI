import { useEffect, useState } from "react";
import { Bell, Bot, CheckCircle2, FileText, GitPullRequestArrow, Radio, ShieldAlert, Sparkles } from "lucide-react";
import ReactMarkdown from "react-markdown";
import { aiApi, enterpriseWorkflowApi } from "../api/client.js";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

export default function IterationQualityPage() {
  const [data, setData] = useState(null);
  const [aiResult, setAiResult] = useState(null);
  const [actionResult, setActionResult] = useState(null);
  const [busyAction, setBusyAction] = useState("");

  const load = () => enterpriseWorkflowApi.releaseGate().then(setData);

  useEffect(() => {
    load();
  }, []);

  if (!data) return <div className="text-slate-300">正在加载发布准入数据...</div>;

  const runAi = async () => {
    setAiResult(await aiApi.releaseRisk(`${data.iteration.name} ${data.release.aiSummary}`));
  };

  const runAction = async (key, label, task) => {
    setBusyAction(key);
    try {
      const result = await task();
      setActionResult({ label, result });
      await load();
    } finally {
      setBusyAction("");
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="Release Gate"
        title="发布准入工作台"
        description="把 Bug 回归结果、需求完成度、用例评审率和协作审批串起来，回答发布前最关键的问题：现在能不能发版。"
        action={
          <button onClick={runAi} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950">
            <Bot size={17} />
            AI 分析发布风险
          </button>
        }
      />

      <div className="grid gap-5 lg:grid-cols-4">
        <Metric label="需求完成率" value={`${data.release.requirementCompletion}%`} />
        <Metric label="用例评审率" value={`${data.release.caseReviewRate}%`} />
        <Metric label="开放 Bug" value={data.release.openBugs} />
        <div className="glass rounded-[1.75rem] p-5">
          <div className="flex items-center justify-between">
            <div className="text-sm text-slate-400">发布结论</div>
            <StatusBadge value={data.release.riskLevel} />
          </div>
          <div className="mt-4 flex items-center gap-3 text-2xl font-semibold text-white">
            {data.release.canRelease ? <CheckCircle2 className="text-emerald-300" /> : <ShieldAlert className="text-rose-300" />}
            {data.release.canRelease ? "可进入审批" : "暂不建议发布"}
          </div>
        </div>
      </div>

      <section className="glass mt-6 rounded-[2rem] p-6">
        <div className="flex flex-col gap-5 xl:flex-row xl:items-start xl:justify-between">
          <div>
            <div className="flex items-center gap-2 text-sm text-slate-400">
              <Radio size={17} />
              {data.iteration.name} · {data.iteration.version}
            </div>
            <h2 className="mt-2 text-2xl font-semibold text-white">发布门禁检查</h2>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-400">{data.release.aiSummary}</p>
          </div>
          <div className="flex flex-wrap gap-3">
            <ActionButton
              icon={FileText}
              label="生成发布报告"
              loading={busyAction === "report"}
              onClick={() => runAction("report", "发布报告已生成", enterpriseWorkflowApi.createReleaseReport)}
            />
            <ActionButton
              icon={GitPullRequestArrow}
              label="发起发布审批"
              loading={busyAction === "approval"}
              onClick={() => runAction("approval", "发布审批已发起", enterpriseWorkflowApi.createReleaseApproval)}
            />
            <ActionButton
              icon={Bell}
              label="发送发布通知"
              loading={busyAction === "notify"}
              onClick={() => runAction("notify", "发布通知已发送", enterpriseWorkflowApi.sendReleaseNotification)}
            />
          </div>
        </div>

        {actionResult && (
          <div className="mt-5 rounded-3xl border border-emerald-400/20 bg-emerald-400/10 p-4 text-sm text-emerald-200">
            {actionResult.label}。相关记录已同步到测试报告、协作审批或通知中心。
          </div>
        )}

        <div className="mt-6 grid gap-4 lg:grid-cols-4">
          {data.checks.map((check) => (
            <div key={check.key} className="rounded-3xl border border-white/10 bg-black/25 p-5">
              <div className="flex items-center justify-between gap-3">
                <h3 className="font-semibold text-white">{check.label}</h3>
                <StatusBadge value={check.status} />
              </div>
              <div className="mt-4 text-3xl font-semibold text-white">{check.value}</div>
              <p className="mt-3 text-sm leading-6 text-slate-400">{check.description}</p>
            </div>
          ))}
        </div>
      </section>

      <div className="mt-6 grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
        <section className="glass rounded-[2rem] p-6">
          <div className="mb-5 flex items-center justify-between gap-3">
            <div>
              <h2 className="text-xl font-semibold text-white">回归证据</h2>
              <p className="mt-1 text-sm text-slate-400">来自 Bug 详情中的回归验证记录，会直接影响发布准入结论。</p>
            </div>
            <StatusBadge value={data.regressions.length ? "通过" : "关注"} />
          </div>
          <div className="space-y-3">
            {data.regressions.map((run) => (
              <div key={run.id} className="rounded-3xl border border-white/10 bg-white/[0.04] p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h3 className="font-semibold text-white">{run.bug_title}</h3>
                    <p className="mt-1 text-sm text-slate-400">{run.test_case_title}</p>
                  </div>
                  <StatusBadge value={run.status} />
                </div>
                <div className="mt-4 grid gap-3 sm:grid-cols-3">
                  <Mini label="通过率" value={`${run.pass_rate}%`} />
                  <Mini label="执行人" value={run.executor} />
                  <Mini label="时间" value={run.created_at} />
                </div>
                <p className="mt-3 text-sm leading-6 text-slate-300">{run.ai_summary}</p>
              </div>
            ))}
            {!data.regressions.length && <p className="rounded-3xl border border-white/10 bg-white/[0.04] p-5 text-sm text-slate-400">还没有当前迭代的回归记录，可以先到 Bug 详情里发起回归验证。</p>}
          </div>
        </section>

        <section className="space-y-6">
          <Panel title="最近发布报告" empty="暂无报告">
            {data.reports.map((report) => (
              <CompactItem key={report.id} title={report.title} meta={`${report.pass_rate}% · Bug ${report.bug_count}`} badge={report.risk_level} />
            ))}
          </Panel>
          <Panel title="发布审批记录" empty="暂无审批">
            {data.approvals.map((approval) => (
              <CompactItem key={approval.id} title={approval.title} meta={`${approval.requester} → ${approval.approver}`} badge={approval.status} />
            ))}
          </Panel>
          <Panel title="通知中心" empty="暂无通知">
            {data.notifications.map((notice) => (
              <CompactItem key={notice.id} title={notice.title} meta={notice.content} badge={notice.read ? "已读" : "未读"} />
            ))}
          </Panel>
        </section>
      </div>

      {aiResult && (
        <Modal title={aiResult.title} onClose={() => setAiResult(null)}>
          <p className="mb-4 text-slate-300">{aiResult.summary}</p>
          <div className="markdown rounded-2xl border border-white/10 bg-black/30 p-4 text-sm leading-6">
            <ReactMarkdown>{aiResult.markdown}</ReactMarkdown>
          </div>
        </Modal>
      )}
    </div>
  );
}

function Metric({ label, value }) {
  return (
    <div className="glass rounded-[1.75rem] p-5">
      <div className="text-sm text-slate-400">{label}</div>
      <div className="mt-4 text-3xl font-semibold text-white">{value}</div>
    </div>
  );
}

function ActionButton({ icon: Icon, label, loading, onClick }) {
  return (
    <button
      onClick={onClick}
      disabled={loading}
      className="hover-lift inline-flex items-center gap-2 rounded-2xl border border-white/10 bg-white/[0.08] px-4 py-3 text-sm font-medium text-white disabled:cursor-wait disabled:opacity-60"
    >
      <Icon size={16} />
      {loading ? "处理中..." : label}
    </button>
  );
}

function Mini({ label, value }) {
  return (
    <div className="rounded-2xl bg-black/20 p-3">
      <div className="text-xs text-slate-500">{label}</div>
      <div className="mt-1 truncate text-sm font-medium text-slate-200">{value}</div>
    </div>
  );
}

function Panel({ title, empty, children }) {
  const count = Array.isArray(children) ? children.length : 0;
  return (
    <section className="glass rounded-[2rem] p-6">
      <h2 className="text-lg font-semibold text-white">{title}</h2>
      <div className="mt-4 space-y-3">
        {count ? children : <p className="rounded-2xl border border-white/10 bg-white/[0.04] p-4 text-sm text-slate-400">{empty}</p>}
      </div>
    </section>
  );
}

function CompactItem({ title, meta, badge }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="truncate text-sm font-semibold text-white">{title}</div>
          <div className="mt-1 line-clamp-2 text-xs leading-5 text-slate-400">{meta}</div>
        </div>
        <StatusBadge value={badge} />
      </div>
    </div>
  );
}

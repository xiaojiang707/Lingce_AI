import { useEffect, useMemo, useState } from "react";
import { Bot, GitBranch, GripVertical, ShieldCheck } from "lucide-react";
import ReactMarkdown from "react-markdown";
import { aiApi, enterpriseWorkflowApi } from "../api/client.js";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const laneMeta = {
  requirements: {
    title: "需求流",
    field: "status",
    statuses: ["评审中", "已确认", "开发中", "待测试", "测试中", "已完成", "已关闭"],
  },
  testCases: {
    title: "用例评审",
    field: "review_status",
    statuses: ["草稿", "待评审", "已通过", "需修改", "废弃"],
  },
  bugs: {
    title: "缺陷生命周期",
    field: "status",
    statuses: ["已确认", "修复中", "待回归", "已解决", "已关闭", "重新打开"],
  },
};

export default function WorkflowBoardPage() {
  const [data, setData] = useState(null);
  const [aiResult, setAiResult] = useState(null);
  const [dragging, setDragging] = useState(null);

  const load = () => enterpriseWorkflowApi.board().then(setData);

  useEffect(() => {
    load();
  }, []);

  if (!data) return <div className="text-slate-300">Loading workflow board...</div>;

  const move = async (lane, item, targetStatus) => {
    const field = laneMeta[lane].field;
    const list = laneMeta[lane].statuses;
    const next = targetStatus || list[(Math.max(list.indexOf(item[field]), 0) + 1) % list.length];
    if (item[field] === next) return;
    await updateItemStatus(lane, item.id, next);
    await load();
  };

  const updateItemStatus = async (lane, id, next) => {
    if (lane === "requirements") await enterpriseWorkflowApi.transitionRequirement(id, next);
    if (lane === "testCases") await enterpriseWorkflowApi.reviewTestCase(id, next);
    if (lane === "bugs") await enterpriseWorkflowApi.transitionBug(id, next);
  };

  const groupedLanes = useMemo(() => {
    if (!data) return {};
    return Object.fromEntries(
      Object.entries(data.lanes).map(([lane, items]) => {
        const meta = laneMeta[lane];
        const groups = Object.fromEntries(meta.statuses.map((status) => [status, []]));
        for (const item of items) {
          const status = item[meta.field] || "未设置";
          if (!groups[status]) groups[status] = [];
          groups[status].push(item);
        }
        return [lane, groups];
      })
    );
  }, [data]);

  const onDrop = async (event, targetLane, targetStatus) => {
    event.preventDefault();
    const raw = event.dataTransfer.getData("application/json");
    setDragging(null);
    if (!raw) return;
    const payload = JSON.parse(raw);
    if (payload.lane !== targetLane) return;
    await move(payload.lane, payload.item, targetStatus);
  };

  const legacyMove = async (lane, item) => {
    const field = laneMeta[lane].field;
    const list = laneMeta[lane].statuses;
    const next = list[(Math.max(list.indexOf(item[field]), 0) + 1) % list.length];
    await move(lane, item, next);
  };

  const releaseRisk = async () => {
    const result = await aiApi.releaseRisk(`${data.iteration.name} ${data.release.aiSummary}`);
    setAiResult(result);
  };

  return (
    <div>
      <PageHeader
        eyebrow="Workflow Board"
        title="研发测试工作流看板"
        description="按需求、用例、缺陷三条泳道串起当前迭代；卡片可直接拖拽到目标状态列，备用流转按钮仍保留。"
        action={
          <button onClick={releaseRisk} className="flex items-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950">
            <Bot size={17} />
            AI 发布风险
          </button>
        }
      />

      <section className="glass mb-6 rounded-[2rem] p-5">
        <div className="grid gap-4 md:grid-cols-4">
          <div>
            <div className="text-sm text-slate-400">当前迭代</div>
            <div className="mt-2 text-2xl font-semibold">{data.iteration.name}</div>
          </div>
          <Quality label="需求完成率" value={`${data.release.requirementCompletion}%`} />
          <Quality label="用例评审率" value={`${data.release.caseReviewRate}%`} />
          <div className="rounded-3xl border border-white/10 bg-white/[0.04] p-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-slate-400">发布判断</span>
              <ShieldCheck className={data.release.canRelease ? "text-emerald-300" : "text-rose-300"} size={18} />
            </div>
            <div className="mt-3 text-lg font-semibold">{data.release.canRelease ? "可进入评审" : "暂不建议发布"}</div>
          </div>
        </div>
        <p className="mt-4 text-sm leading-6 text-slate-400">{data.release.aiSummary}</p>
      </section>

      <div className="space-y-6">
        {Object.entries(groupedLanes).map(([lane, groups]) => {
          const meta = laneMeta[lane];
          const total = data.lanes[lane]?.length || 0;
          return (
            <section key={lane} className="glass rounded-[2rem] p-4">
              <div className="mb-4 flex items-center justify-between gap-4">
                <div>
                  <h2 className="text-lg font-semibold">{meta.title}</h2>
                  <p className="mt-1 text-sm text-slate-400">拖拽卡片到目标状态列即可更新状态。</p>
                </div>
                <span className="rounded-full bg-white/10 px-3 py-1 text-xs text-slate-300">{total}</span>
              </div>

              <div className="thin-scrollbar grid gap-3 overflow-x-auto pb-2 xl:grid-cols-6">
                {Object.entries(groups).map(([status, items]) => (
                  <div
                    key={`${lane}-${status}`}
                    onDragOver={(event) => event.preventDefault()}
                    onDrop={(event) => onDrop(event, lane, status)}
                    className={`min-h-56 min-w-[230px] rounded-3xl border p-3 transition ${dragging?.lane === lane ? "border-cyan-300/30 bg-cyan-300/5" : "border-white/10 bg-black/20"}`}
                  >
                    <div className="mb-3 flex items-center justify-between gap-3">
                      <StatusBadge value={status} />
                      <span className="text-xs text-slate-500">{items.length}</span>
                    </div>
                    <div className="space-y-3">
                      {items.map((item) => (
                        <article
                          key={item.id}
                          draggable
                          onDragStart={(event) => {
                            const payload = { lane, item };
                            event.dataTransfer.setData("application/json", JSON.stringify(payload));
                            setDragging(payload);
                          }}
                          onDragEnd={() => setDragging(null)}
                          className="rounded-3xl border border-white/10 bg-slate-950/70 p-4 transition hover:-translate-y-1 hover:bg-white/[0.06]"
                        >
                          <div className="flex items-start gap-3">
                            <GripVertical className="mt-0.5 shrink-0 text-slate-500" size={16} />
                            <div className="min-w-0 flex-1">
                              <h3 className="line-clamp-2 text-sm font-semibold">{item.title}</h3>
                              <p className="mt-3 line-clamp-3 text-xs leading-5 text-slate-400">{item.description || item.expected_result || item.steps}</p>
                            </div>
                          </div>
                          <button onClick={() => legacyMove(lane, item)} className="mt-4 flex items-center gap-2 rounded-2xl border border-white/10 px-3 py-2 text-xs text-slate-300 hover:bg-white/10">
                            <GitBranch size={14} />
                            流转下一步
                          </button>
                        </article>
                      ))}
                      {!items.length && <div className="rounded-2xl border border-dashed border-white/10 p-4 text-center text-xs text-slate-500">拖到这里</div>}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          );
        })}
      </div>

      {aiResult && (
        <Modal title={aiResult.title} onClose={() => setAiResult(null)}>
          <div className="space-y-4">
            <p className="text-slate-300">{aiResult.summary}</p>
            <div className="markdown rounded-2xl border border-white/10 bg-black/30 p-4 text-sm leading-6">
              <ReactMarkdown>{aiResult.markdown}</ReactMarkdown>
            </div>
          </div>
        </Modal>
      )}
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

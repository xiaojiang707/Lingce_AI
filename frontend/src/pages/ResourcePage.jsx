import { useEffect, useMemo, useState } from "react";
import ReactMarkdown from "react-markdown";
import { Bot, ClipboardPlus, Eye, GitBranch, MessageSquarePlus, Pencil, Plus, Trash2, X } from "lucide-react";
import AttachmentPanel from "../components/AttachmentPanel.jsx";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import ResourceForm from "../components/ResourceForm.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { aiApi, enterpriseWorkflowApi, productOpsApi } from "../api/client.js";
import { resourceConfigs } from "../config/resources.js";

const transitions = {
  requirements: ["评审中", "已确认", "开发中", "待测试", "测试中", "已完成", "已关闭"],
  testCases: ["草稿", "待评审", "已通过", "需修改", "废弃"],
  bugs: ["已确认", "修复中", "待回归", "已解决", "已关闭", "重新打开"],
};

const emptyBug = {
  title: "",
  description: "",
  severity: "High",
  status: "新建",
  assignee: "Mia",
  environment: "staging",
  fix_version: "Sprint 12",
  reopen_count: 0,
};

export default function ResourcePage({ type }) {
  const config = resourceConfigs[type];
  const [items, setItems] = useState([]);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState(config.empty);
  const [aiResult, setAiResult] = useState(null);
  const [loadingAi, setLoadingAi] = useState(false);
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("全部");
  const [detail, setDetail] = useState(null);
  const [detailType, setDetailType] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailAi, setDetailAi] = useState(null);
  const [bugForm, setBugForm] = useState(emptyBug);
  const [comment, setComment] = useState("");

  const load = () => config.api.list().then(setItems);

  useEffect(() => {
    load();
    setDetail(null);
    setDetailType(null);
    setStatusFilter("全部");
  }, [type]);

  const title = useMemo(() => (editing?.id ? `编辑 ${config.title}` : `创建 ${config.title}`), [editing, config.title]);
  const statusOptions = useMemo(() => ["全部", ...new Set(items.map((item) => item.status).filter(Boolean))], [items]);
  const filteredItems = useMemo(
    () =>
      items.filter((item) => {
        const text = Object.values(item).join(" ").toLowerCase();
        const matchQuery = text.includes(query.trim().toLowerCase());
        const matchStatus = statusFilter === "全部" || item.status === statusFilter;
        return matchQuery && matchStatus;
      }),
    [items, query, statusFilter],
  );

  const currentDetailId = () => detail?.requirement?.id || detail?.bug?.id || detail?.testCase?.id;

  const refreshDetail = async (id = currentDetailId(), nextType = detailType) => {
    if (!id || !nextType) return;
    setDetailLoading(true);
    try {
      const loaders = {
        requirements: enterpriseWorkflowApi.requirementDetail,
        bugs: enterpriseWorkflowApi.bugDetail,
        testCases: enterpriseWorkflowApi.testCaseDetail,
      };
      setDetail(await loaders[nextType](id));
      setDetailType(nextType);
    } finally {
      setDetailLoading(false);
    }
  };

  const openDetail = async (item) => {
    setDetailAi(null);
    setComment("");
    if (type === "requirements") {
      setBugForm({ ...emptyBug, title: `${item.title} 缺陷`, fix_version: "Sprint 12" });
    }
    await refreshDetail(item.id, type);
  };

  const openCreate = () => {
    setForm(config.empty);
    setEditing({});
  };

  const openEdit = (item) => {
    setForm(item);
    setEditing(item);
  };

  const submit = async (event) => {
    event.preventDefault();
    if (editing?.id) {
      await config.api.update(editing.id, form);
    } else {
      await config.api.create(form);
    }
    setEditing(null);
    await load();
    await refreshDetail();
  };

  const remove = async (id) => {
    await config.api.remove(id);
    if (currentDetailId() === id) setDetail(null);
    await load();
  };

  const flow = async (item) => {
    const options = transitions[type] || [];
    const current = type === "testCases" ? item.review_status : item.status;
    const next = options[(Math.max(options.indexOf(current), 0) + 1) % options.length];
    if (type === "requirements") await enterpriseWorkflowApi.transitionRequirement(item.id, next);
    if (type === "testCases") await enterpriseWorkflowApi.reviewTestCase(item.id, next);
    if (type === "bugs") await enterpriseWorkflowApi.transitionBug(item.id, next);
    await load();
    await refreshDetail(item.id, type);
  };

  const generateCases = async (item) => {
    setLoadingAi(true);
    try {
      const cases = await enterpriseWorkflowApi.generateRequirementCases(item.id);
      setAiResult({
        title: "已生成关联测试用例",
        summary: `已为需求「${item.title}」生成或读取 ${cases.length} 条关联测试用例。`,
        suggestions: cases.map((testCase) => `${testCase.case_type}：${testCase.title}`),
        markdown: `### 生成结果\n\n${cases.map((testCase) => `- **${testCase.case_type}**：${testCase.title}`).join("\n")}\n\n这些用例已经写入测试用例库，并与当前需求建立关联。`,
      });
      await refreshDetail(item.id, "requirements");
    } finally {
      setLoadingAi(false);
    }
  };

  const runAi = async (item) => {
    setLoadingAi(true);
    try {
      setAiResult(await config.aiAction(item));
    } finally {
      setLoadingAi(false);
    }
  };

  const runDetailAi = async () => {
    if (detailType === "requirements" && detail?.requirement) {
      const requirement = detail.requirement;
      setDetailAi(await aiApi.requirementQuality(`${requirement.title}\n${requirement.description}\n${requirement.acceptance_criteria}`));
    }
    if (detailType === "bugs" && detail?.bug) {
      const bug = detail.bug;
      setDetailAi(await aiApi.analyzeBug(`${bug.title}\n${bug.description}`));
    }
    if (detailType === "testCases" && detail?.testCase) {
      const testCase = detail.testCase;
      setDetailAi(await aiApi.generateCases(`${testCase.title}\n${testCase.steps}\n${testCase.expected_result}`));
    }
  };

  const submitRequirementBug = async (event) => {
    event.preventDefault();
    if (!detail?.requirement) return;
    await enterpriseWorkflowApi.createRequirementBug(detail.requirement.id, bugForm);
    setBugForm({ ...emptyBug, title: `${detail.requirement.title} 缺陷` });
    await refreshDetail(detail.requirement.id, "requirements");
    await load();
  };

  const generateRegressionCase = async () => {
    if (!detail?.bug) return;
    await enterpriseWorkflowApi.generateBugRegressionCase(detail.bug.id);
    await refreshDetail(detail.bug.id, "bugs");
    await load();
  };

  const runRegression = async () => {
    if (!detail?.bug) return;
    await enterpriseWorkflowApi.runBugRegression(detail.bug.id);
    await refreshDetail(detail.bug.id, "bugs");
    await load();
  };

  const submitComment = async (event) => {
    event.preventDefault();
    if (!detail || !comment.trim()) return;
    const entityType = detailType === "bugs" ? "bug" : detailType === "testCases" ? "test_case" : "requirement";
    await productOpsApi.createComment(entityType, currentDetailId(), { content: comment.trim() });
    setComment("");
    await refreshDetail();
  };

  return (
    <div>
      <PageHeader
        eyebrow={config.eyebrow}
        title={config.title}
        description={config.description}
        action={
          <button onClick={openCreate} className="flex items-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950 hover:bg-slate-200">
            <Plus size={17} />
            新建
          </button>
        }
      />

      <section className="glass mb-5 rounded-[2rem] p-4">
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="搜索标题、负责人、模块、状态..."
            className="min-h-11 flex-1 rounded-2xl border border-white/10 bg-black/25 px-4 text-sm text-white outline-none transition focus:border-white/30"
          />
          <select
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
            className="min-h-11 rounded-2xl border border-white/10 bg-black/25 px-4 text-sm text-white outline-none transition focus:border-white/30"
          >
            {statusOptions.map((status) => (
              <option key={status} value={status}>
                {status}
              </option>
            ))}
          </select>
          <div className="rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-sm text-slate-400">
            共 {filteredItems.length} 条
          </div>
        </div>
      </section>

      <section className="glass overflow-hidden rounded-[2rem]">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[920px] text-left text-sm">
            <thead className="border-b border-white/10 text-slate-400">
              <tr>
                {config.columns.map((column) => (
                  <th key={column.key} className="px-5 py-4 font-medium">
                    {column.label}
                  </th>
                ))}
                <th className="px-5 py-4 font-medium">操作</th>
              </tr>
            </thead>
            <tbody>
              {filteredItems.map((item) => (
                <tr key={item.id} className="border-b border-white/5 text-slate-200 last:border-0">
                  {config.columns.map((column) => (
                    <td key={column.key} className="max-w-sm px-5 py-4">
                      {column.badge ? <StatusBadge value={item[column.key]} /> : <span className="line-clamp-2">{item[column.key]}</span>}
                    </td>
                  ))}
                  <td className="px-5 py-4">
                    <div className="flex flex-wrap gap-2">
                      {(type === "requirements" || type === "bugs" || type === "testCases") && (
                        <button onClick={() => openDetail(item)} className="rounded-xl border border-white/10 bg-white/[0.04] p-2 text-slate-200 transition hover:bg-white/10" title="查看详情">
                          <Eye size={16} />
                        </button>
                      )}
                      {transitions[type] && (
                        <button onClick={() => flow(item)} className="rounded-xl border border-violet-300/20 bg-violet-300/10 p-2 text-violet-200 transition hover:bg-violet-300/20" title="状态流转">
                          <GitBranch size={16} />
                        </button>
                      )}
                      {type === "requirements" && (
                        <button onClick={() => generateCases(item)} className="rounded-xl border border-emerald-300/20 bg-emerald-300/10 p-2 text-emerald-200 transition hover:bg-emerald-300/20" title="生成关联用例">
                          <ClipboardPlus size={16} />
                        </button>
                      )}
                      {config.aiAction && (
                        <button onClick={() => runAi(item)} className="rounded-xl border border-cyan-300/20 bg-cyan-300/10 p-2 text-cyan-200 transition hover:bg-cyan-300/20" title={config.aiLabel}>
                          <Bot size={16} />
                        </button>
                      )}
                      <button onClick={() => openEdit(item)} className="rounded-xl border border-white/10 p-2 text-slate-300 hover:bg-white/10" title="编辑">
                        <Pencil size={16} />
                      </button>
                      <button onClick={() => remove(item.id)} className="rounded-xl border border-rose-300/20 p-2 text-rose-200 hover:bg-rose-300/10" title="删除">
                        <Trash2 size={16} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {detail && detailType === "requirements" && (
        <RequirementDrawer
          detail={detail}
          loading={detailLoading}
          aiResult={detailAi}
          bugForm={bugForm}
          setBugForm={setBugForm}
          comment={comment}
          setComment={setComment}
          onClose={() => setDetail(null)}
          onGenerateCases={() => generateCases(detail.requirement)}
          onTransition={() => flow(detail.requirement)}
          onRunAi={runDetailAi}
          onSubmitBug={submitRequirementBug}
          onSubmitComment={submitComment}
          onAttachmentsChanged={() => refreshDetail(detail.requirement.id, "requirements")}
        />
      )}

      {detail && detailType === "bugs" && (
        <BugDrawer
          detail={detail}
          loading={detailLoading}
          aiResult={detailAi}
          comment={comment}
          setComment={setComment}
          onClose={() => setDetail(null)}
          onTransition={() => flow(detail.bug)}
          onRunAi={runDetailAi}
          onGenerateRegressionCase={generateRegressionCase}
          onRunRegression={runRegression}
          onSubmitComment={submitComment}
          onAttachmentsChanged={() => refreshDetail(detail.bug.id, "bugs")}
        />
      )}

      {detail && detailType === "testCases" && (
        <TestCaseDrawer
          detail={detail}
          loading={detailLoading}
          aiResult={detailAi}
          comment={comment}
          setComment={setComment}
          onClose={() => setDetail(null)}
          onTransition={() => flow(detail.testCase)}
          onRunAi={runDetailAi}
          onSubmitComment={submitComment}
          onAttachmentsChanged={() => refreshDetail(detail.testCase.id, "testCases")}
        />
      )}

      {editing && (
        <Modal title={title} onClose={() => setEditing(null)}>
          <ResourceForm fields={config.fields} form={form} setForm={setForm} onSubmit={submit} onCancel={() => setEditing(null)} />
        </Modal>
      )}

      {(aiResult || loadingAi) && (
        <Modal title={loadingAi ? "AI 正在处理" : aiResult.title} onClose={() => setAiResult(null)}>
          {loadingAi ? <div className="py-10 text-center text-slate-300">AI 正在分析...</div> : <AiResult result={aiResult} />}
        </Modal>
      )}
    </div>
  );
}

function RequirementDrawer({ detail, loading, aiResult, bugForm, setBugForm, comment, setComment, onClose, onGenerateCases, onTransition, onRunAi, onSubmitBug, onSubmitComment, onAttachmentsChanged }) {
  const requirement = detail.requirement;
  return (
    <Drawer title={requirement.title} eyebrow="Requirement Detail" onClose={onClose}>
      <ActionBar>
        <ActionButton onClick={onTransition} tone="violet">状态流转</ActionButton>
        <ActionButton onClick={onGenerateCases} tone="emerald">生成关联用例</ActionButton>
        <ActionButton onClick={onRunAi} tone="cyan">AI 质量评分</ActionButton>
      </ActionBar>
      {loading ? <Loading /> : (
        <div className="space-y-5 py-5">
          <div className="grid gap-3 sm:grid-cols-5">
            <Stat label="关联用例" value={detail.stats.caseCount} />
            <Stat label="评审通过" value={detail.stats.approvedCaseCount} />
            <Stat label="关联 Bug" value={detail.stats.bugCount} />
            <Stat label="开放 Bug" value={detail.stats.openBugCount} tone="rose" />
            <Stat label="附件" value={detail.stats.attachmentCount} />
          </div>
          <InfoCard title="需求说明">
            <p className="text-sm leading-6 text-slate-300">{requirement.description}</p>
            <div className="mt-4 rounded-2xl border border-white/10 bg-black/20 p-4">
              <div className="text-sm font-medium text-slate-200">验收标准</div>
              <p className="mt-2 text-sm leading-6 text-slate-400">{requirement.acceptance_criteria}</p>
            </div>
          </InfoCard>
          <AttachmentPanel entityType="requirement" entityId={requirement.id} attachments={detail.attachments} onChanged={onAttachmentsChanged} />
          {aiResult && <InfoCard title="AI 质量评分"><AiResult result={aiResult} /></InfoCard>}
          <InfoCard title="关联测试用例">
            <CardList items={detail.testCases} empty="暂无关联用例，可以点击上方生成。" render={(testCase) => (
              <LinkedCard key={testCase.id} title={testCase.title} subtitle={testCase.expected_result} badges={[testCase.case_type, testCase.review_status]} />
            )} />
          </InfoCard>
          <InfoCard title="关联 Bug">
            <CardList items={detail.bugs} empty="暂无关联 Bug。" render={(bug) => (
              <LinkedCard key={bug.id} title={bug.title} subtitle={`${bug.assignee} · ${bug.environment} · ${bug.fix_version}`} description={bug.description} badges={[bug.severity, bug.status]} />
            )} />
            <form onSubmit={onSubmitBug} className="mt-4 grid gap-3 rounded-2xl border border-white/10 bg-black/20 p-3 sm:grid-cols-2">
              <input value={bugForm.title} onChange={(event) => setBugForm((current) => ({ ...current, title: event.target.value }))} placeholder="Bug 标题" className="rounded-xl border border-white/10 bg-black/30 px-3 py-2 text-sm outline-none focus:border-white/30" required />
              <select value={bugForm.severity} onChange={(event) => setBugForm((current) => ({ ...current, severity: event.target.value }))} className="rounded-xl border border-white/10 bg-black/30 px-3 py-2 text-sm outline-none focus:border-white/30">
                {["Critical", "High", "Medium", "Low"].map((item) => <option key={item}>{item}</option>)}
              </select>
              <input value={bugForm.assignee} onChange={(event) => setBugForm((current) => ({ ...current, assignee: event.target.value }))} placeholder="指派人" className="rounded-xl border border-white/10 bg-black/30 px-3 py-2 text-sm outline-none focus:border-white/30" required />
              <input value={bugForm.environment} onChange={(event) => setBugForm((current) => ({ ...current, environment: event.target.value }))} placeholder="环境" className="rounded-xl border border-white/10 bg-black/30 px-3 py-2 text-sm outline-none focus:border-white/30" required />
              <textarea value={bugForm.description} onChange={(event) => setBugForm((current) => ({ ...current, description: event.target.value }))} placeholder="Bug 描述 / 复现信息" rows={3} className="rounded-xl border border-white/10 bg-black/30 px-3 py-2 text-sm outline-none focus:border-white/30 sm:col-span-2" required />
              <button className="rounded-xl bg-white px-3 py-2 text-sm font-medium text-slate-950 sm:col-span-2">提交关联 Bug</button>
            </form>
          </InfoCard>
          <Comments comments={detail.comments} comment={comment} setComment={setComment} onSubmit={onSubmitComment} />
        </div>
      )}
    </Drawer>
  );
}

function BugDrawer({ detail, loading, aiResult, comment, setComment, onClose, onTransition, onRunAi, onGenerateRegressionCase, onRunRegression, onSubmitComment, onAttachmentsChanged }) {
  const bug = detail.bug;
  return (
    <Drawer title={bug.title} eyebrow="Bug Regression Detail" onClose={onClose}>
      <ActionBar>
        <ActionButton onClick={onTransition} tone="violet">状态流转</ActionButton>
        <ActionButton onClick={onGenerateRegressionCase} tone="emerald">生成回归用例</ActionButton>
        <ActionButton onClick={onRunRegression} tone="rose">发起回归验证</ActionButton>
        <ActionButton onClick={onRunAi} tone="cyan">AI 分析</ActionButton>
      </ActionBar>
      {loading ? <Loading /> : (
        <div className="space-y-5 py-5">
          <div className="grid gap-3 sm:grid-cols-5">
            <Stat label="回归次数" value={detail.stats.runCount} />
            <Stat label="最近结果" value={detail.stats.lastStatus} />
            <Stat label="通过次数" value={detail.stats.passCount} />
            <Stat label="重开次数" value={detail.stats.reopenCount} tone="rose" />
            <Stat label="附件" value={detail.stats.attachmentCount} />
          </div>
          <InfoCard title="缺陷信息">
            <div className="flex flex-wrap gap-2">
              <StatusBadge value={bug.severity} />
              <StatusBadge value={bug.status} />
              <span className="rounded-full border border-white/10 bg-white/[0.06] px-3 py-1 text-xs text-slate-300">{bug.assignee} · {bug.environment} · {bug.fix_version}</span>
            </div>
            <p className="mt-3 text-sm leading-6 text-slate-300">{bug.description}</p>
          </InfoCard>
          <AttachmentPanel entityType="bug" entityId={bug.id} attachments={detail.attachments} onChanged={onAttachmentsChanged} title="附件与日志证据" />
          {detail.requirement && (
            <InfoCard title="关联需求">
              <LinkedCard title={detail.requirement.title} subtitle={detail.requirement.description} badges={[detail.requirement.priority, detail.requirement.status]} />
            </InfoCard>
          )}
          <InfoCard title="回归用例">
            {detail.testCase ? (
              <LinkedCard title={detail.testCase.title} subtitle={detail.testCase.expected_result} description={detail.testCase.steps} badges={[detail.testCase.case_type, detail.testCase.status]} />
            ) : (
              <p className="text-sm text-slate-400">暂无回归用例，可以点击上方生成。</p>
            )}
          </InfoCard>
          <InfoCard title="回归历史">
            <CardList items={detail.regressionRuns} empty="暂无回归记录。" render={(run) => (
              <div key={run.id} className="rounded-2xl border border-white/10 bg-black/20 p-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="text-sm font-medium">{run.executor} · {run.created_at}</div>
                    <p className="mt-1 text-xs leading-5 text-slate-400">{run.ai_summary}</p>
                  </div>
                  <StatusBadge value={run.status === "passed" ? "通过" : "失败"} />
                </div>
                <pre className="thin-scrollbar mt-3 max-h-32 overflow-auto rounded-xl bg-black/30 p-3 text-xs leading-5 text-emerald-200">{run.log}</pre>
              </div>
            )} />
          </InfoCard>
          {aiResult && <InfoCard title="AI Bug 分析"><AiResult result={aiResult} /></InfoCard>}
          <Comments comments={detail.comments} comment={comment} setComment={setComment} onSubmit={onSubmitComment} />
        </div>
      )}
    </Drawer>
  );
}

function TestCaseDrawer({ detail, loading, aiResult, comment, setComment, onClose, onTransition, onRunAi, onSubmitComment, onAttachmentsChanged }) {
  const testCase = detail.testCase;
  return (
    <Drawer title={testCase.title} eyebrow="Test Case Detail" onClose={onClose}>
      <ActionBar>
        <ActionButton onClick={onTransition} tone="violet">评审流转</ActionButton>
        <ActionButton onClick={onRunAi} tone="cyan">AI 补充场景</ActionButton>
      </ActionBar>
      {loading ? <Loading /> : (
        <div className="space-y-5 py-5">
          <div className="grid gap-3 sm:grid-cols-4">
            <Stat label="关联 Bug" value={detail.stats.bugCount} />
            <Stat label="回归记录" value={detail.stats.regressionRunCount} />
            <Stat label="执行结果" value={detail.stats.executionResultCount} />
            <Stat label="附件" value={detail.stats.attachmentCount} />
          </div>
          <InfoCard title="用例信息">
            <div className="flex flex-wrap gap-2">
              <StatusBadge value={testCase.case_type} />
              <StatusBadge value={testCase.priority} />
              <StatusBadge value={testCase.review_status} />
              <StatusBadge value={testCase.status} />
            </div>
            <p className="mt-3 text-sm leading-6 text-slate-300">{testCase.precondition}</p>
            <pre className="thin-scrollbar mt-3 max-h-40 overflow-auto whitespace-pre-wrap rounded-2xl bg-black/25 p-3 text-xs leading-5 text-slate-300">{testCase.steps}</pre>
            <p className="mt-3 text-sm leading-6 text-slate-300">{testCase.expected_result}</p>
          </InfoCard>
          <AttachmentPanel entityType="test_case" entityId={testCase.id} attachments={detail.attachments} onChanged={onAttachmentsChanged} />
          {detail.requirement && (
            <InfoCard title="关联需求">
              <LinkedCard title={detail.requirement.title} subtitle={detail.requirement.description} badges={[detail.requirement.priority, detail.requirement.status]} />
            </InfoCard>
          )}
          <InfoCard title="关联 Bug 与执行证据">
            <CardList items={detail.bugs} empty="暂无关联 Bug。" render={(bug) => (
              <LinkedCard key={bug.id} title={bug.title} subtitle={bug.description} badges={[bug.severity, bug.status]} />
            )} />
          </InfoCard>
          {aiResult && <InfoCard title="AI 用例建议"><AiResult result={aiResult} /></InfoCard>}
          <Comments comments={detail.comments || []} comment={comment} setComment={setComment} onSubmit={onSubmitComment} />
        </div>
      )}
    </Drawer>
  );
}

function Drawer({ title, eyebrow, onClose, children }) {
  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-black/50 backdrop-blur-sm">
      <aside className="thin-scrollbar h-full w-full max-w-3xl overflow-y-auto border-l border-white/10 bg-surface-950/95 p-5 shadow-2xl">
        <div className="sticky top-0 z-10 -mx-5 -mt-5 border-b border-white/10 bg-surface-950/95 px-5 py-4 backdrop-blur-2xl">
          <div className="flex items-start justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.24em] text-slate-500">{eyebrow}</div>
              <h2 className="mt-2 text-2xl font-semibold">{title}</h2>
            </div>
            <button onClick={onClose} className="rounded-2xl border border-white/10 p-2 text-slate-300 hover:bg-white/10" aria-label="关闭详情">
              <X size={18} />
            </button>
          </div>
          {Array.isArray(children) ? children[0] : null}
        </div>
        {Array.isArray(children) ? children.slice(1) : children}
      </aside>
    </div>
  );
}

function ActionBar({ children }) {
  return <div className="mt-4 flex flex-wrap gap-2">{children}</div>;
}

function ActionButton({ children, onClick, tone }) {
  const tones = {
    violet: "border-violet-300/20 bg-violet-300/10 text-violet-200 hover:bg-violet-300/20",
    emerald: "border-emerald-300/20 bg-emerald-300/10 text-emerald-200 hover:bg-emerald-300/20",
    cyan: "border-cyan-300/20 bg-cyan-300/10 text-cyan-200 hover:bg-cyan-300/20",
    rose: "border-rose-300/20 bg-rose-300/10 text-rose-200 hover:bg-rose-300/20",
  };
  return <button onClick={onClick} className={`rounded-2xl border px-3 py-2 text-sm ${tones[tone]}`}>{children}</button>;
}

function Loading() {
  return <div className="py-12 text-center text-slate-400">正在刷新详情...</div>;
}

function InfoCard({ title, children }) {
  return (
    <section className="rounded-3xl border border-white/10 bg-white/[0.04] p-4">
      <h3 className="mb-3 font-semibold">{title}</h3>
      {children}
    </section>
  );
}

function CardList({ items, empty, render }) {
  if (!items?.length) return <p className="text-sm text-slate-400">{empty}</p>;
  return <div className="space-y-3">{items.map(render)}</div>;
}

function LinkedCard({ title, subtitle, description, badges = [] }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-black/20 p-3">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="text-sm font-medium">{title}</div>
          {subtitle && <p className="mt-1 line-clamp-2 text-xs leading-5 text-slate-400">{subtitle}</p>}
        </div>
        <div className="flex shrink-0 flex-wrap justify-end gap-2">
          {badges.filter(Boolean).map((badge) => <StatusBadge key={badge} value={badge} />)}
        </div>
      </div>
      {description && <p className="mt-2 line-clamp-2 text-xs leading-5 text-slate-500">{description}</p>}
    </div>
  );
}

function Comments({ comments, comment, setComment, onSubmit }) {
  return (
    <section className="rounded-3xl border border-white/10 bg-white/[0.04] p-4">
      <div className="mb-3 flex items-center gap-2">
        <MessageSquarePlus size={17} className="text-cyan-300" />
        <h3 className="font-semibold">协作评论</h3>
      </div>
      <form onSubmit={onSubmit} className="mb-4 flex gap-2">
        <input value={comment} onChange={(event) => setComment(event.target.value)} placeholder="补充评审意见、风险说明或测试结论..." className="min-h-11 flex-1 rounded-2xl border border-white/10 bg-black/25 px-4 text-sm outline-none focus:border-white/30" />
        <button className="rounded-2xl bg-white px-4 text-sm font-medium text-slate-950">发送</button>
      </form>
      <div className="space-y-2">
        {comments.map((item) => (
          <div key={item.id} className="rounded-2xl border border-white/10 bg-black/20 p-3">
            <div className="flex justify-between gap-3 text-xs text-slate-500">
              <span>{item.author}</span>
              <span>{item.created_at}</span>
            </div>
            <p className="mt-2 text-sm leading-6 text-slate-300">{item.content}</p>
          </div>
        ))}
        {!comments.length && <p className="text-sm text-slate-400">暂无评论。</p>}
      </div>
    </section>
  );
}

function Stat({ label, value, tone = "slate" }) {
  const toneClass = tone === "rose" ? "text-rose-200" : "text-white";
  return (
    <div className="rounded-3xl border border-white/10 bg-white/[0.04] p-4">
      <div className="text-xs text-slate-500">{label}</div>
      <div className={`mt-2 text-2xl font-semibold ${toneClass}`}>{value}</div>
    </div>
  );
}

function AiResult({ result }) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2 text-xs text-slate-400">
        <span className="rounded-full border border-white/10 bg-white/[0.05] px-3 py-1">
          {result.mode === "live" ? "真实模型" : "Mock 降级"}
        </span>
        <span className="rounded-full border border-white/10 bg-white/[0.05] px-3 py-1">
          {result.provider || "mock-local"} · {result.model || "mock"}
        </span>
        {result.fallback_reason && (
          <span className="rounded-full border border-amber-300/20 bg-amber-300/10 px-3 py-1 text-amber-200">
            {result.fallback_reason}
          </span>
        )}
      </div>
      <p className="rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-sm leading-6 text-slate-300">{result.summary}</p>
      <div className="grid gap-2 sm:grid-cols-3">
        {result.suggestions.map((item) => (
          <div key={item} className="line-clamp-3 rounded-2xl border border-white/10 bg-white/[0.04] p-3 text-xs leading-5 text-slate-200">
            {item}
          </div>
        ))}
      </div>
      <div className="markdown thin-scrollbar max-h-[48vh] overflow-y-auto rounded-2xl border border-white/10 bg-black/30 p-4 text-sm leading-6 text-slate-200">
        <ReactMarkdown>{result.markdown}</ReactMarkdown>
      </div>
    </div>
  );
}

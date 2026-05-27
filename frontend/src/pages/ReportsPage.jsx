import { useEffect, useState } from "react";
import { Download, FileText, MessageSquare, Plus, ShieldAlert } from "lucide-react";
import { productOpsApi, reportsApi } from "../api/client";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const exportFormats = [
  { key: "markdown", label: "Markdown", ext: "md" },
  { key: "html", label: "HTML", ext: "html" },
  { key: "pdf", label: "PDF", ext: "pdf" },
  { key: "docx", label: "Word", ext: "docx" },
];

const defaultGenerateForm = {
  title: "灵测AI 真实测试报告",
  scope_type: "all",
  scope_id: "",
};

const scopeOptions = [
  { value: "all", label: "全部数据" },
  { value: "iteration", label: "指定迭代" },
  { value: "requirement", label: "指定需求" },
  { value: "bug", label: "指定 Bug" },
  { value: "automation_run", label: "自动化执行记录" },
  { value: "execution_run", label: "执行中心记录" },
];

export default function ReportsPage() {
  const [reports, setReports] = useState([]);
  const [selected, setSelected] = useState(null);
  const [comments, setComments] = useState([]);
  const [comment, setComment] = useState("");
  const [format, setFormat] = useState("pdf");
  const [exporting, setExporting] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [generateForm, setGenerateForm] = useState(defaultGenerateForm);

  const loadComments = (id) => productOpsApi.comments("report", id).then(setComments);

  const load = async () => {
    const data = await reportsApi.list();
    setReports(data);
    if (data[0]) {
      const detail = await reportsApi.detail(data[0].id);
      setSelected(detail);
      await loadComments(detail.id);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const select = async (report) => {
    const detail = await reportsApi.detail(report.id);
    setSelected(detail);
    await loadComments(detail.id);
  };

  const exportReport = async () => {
    if (!selected) return;
    setExporting(true);
    try {
      const blob = await reportsApi.export(selected.id, format);
      const info = exportFormats.find((item) => item.key === format) || exportFormats[0];
      downloadBlob(blob, `${selected.title}.${info.ext}`);
    } finally {
      setExporting(false);
    }
  };

  const generateReport = async (event) => {
    event.preventDefault();
    const payload = {
      ...generateForm,
      scope_id: generateForm.scope_id === "" ? null : Number(generateForm.scope_id),
    };
    const created = await reportsApi.generate(payload);
    setGenerating(false);
    setGenerateForm(defaultGenerateForm);
    await load();
    setSelected(created);
    await loadComments(created.id);
  };

  const submitComment = async (event) => {
    event.preventDefault();
    if (!comment.trim() || !selected) return;
    await productOpsApi.createComment("report", selected.id, { content: comment });
    setComment("");
    await loadComments(selected.id);
  };

  return (
    <div>
      <PageHeader
        eyebrow="Reports"
        title="测试报告"
        description="从需求、用例、Bug、自动化执行、回归记录和附件证据中实时生成正式测试报告。"
        action={
          <button onClick={() => setGenerating(true)} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950">
            <Plus size={17} />
            生成真实报告
          </button>
        }
      />

      <div className="grid gap-6 xl:grid-cols-[0.78fr_1.22fr]">
        <section className="space-y-4">
          {reports.map((report) => (
            <button
              key={report.id}
              onClick={() => select(report)}
              className={`glass w-full rounded-[1.75rem] p-5 text-left transition ${selected?.id === report.id ? "border-white/30" : "hover:border-white/20"}`}
            >
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h2 className="font-semibold">{report.title}</h2>
                  <p className="mt-1 text-sm text-slate-400">{report.created_at}</p>
                </div>
                <StatusBadge value={report.risk_level} />
              </div>
              <div className="mt-5 grid grid-cols-3 gap-3">
                <Metric label="通过率" value={`${report.pass_rate}%`} />
                <Metric label="Bug" value={report.bug_count} />
                <Metric label="范围" value={scopeLabel(report.scope_type)} small />
              </div>
            </button>
          ))}
          {!reports.length && <p className="glass rounded-[1.5rem] p-5 text-sm text-slate-400">暂无报告，可以先生成一份全量真实报告。</p>}
        </section>

        <section className="space-y-6">
          <div className="glass rounded-[2rem] p-6">
            {selected ? (
              <>
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2 text-slate-400">
                      <FileText size={18} />
                      正式测试交付物
                    </div>
                    <h2 className="mt-2 text-2xl font-semibold">{selected.title}</h2>
                    <p className="mt-2 text-sm text-slate-400">报告范围：{scopeLabel(selected.scope_type)}{selected.scope_id ? ` #${selected.scope_id}` : ""}</p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <select value={format} onChange={(event) => setFormat(event.target.value)} className="rounded-2xl border border-white/10 bg-black/30 px-4 py-2 text-sm outline-none">
                      {exportFormats.map((item) => (
                        <option key={item.key} value={item.key}>{item.label}</option>
                      ))}
                    </select>
                    <button onClick={exportReport} disabled={exporting} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950 disabled:opacity-60">
                      <Download size={16} />
                      {exporting ? "导出中" : "下载报告"}
                    </button>
                  </div>
                </div>

                <div className="mt-6 grid gap-3 sm:grid-cols-4">
                  <Metric label="综合通过率" value={`${selected.pass_rate}%`} />
                  <Metric label="Bug 数量" value={selected.bug_count} />
                  <Metric label="附件证据" value={selected.metrics?.attachment_count ?? "-"} />
                  <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                    <div className="text-sm text-slate-400">风险等级</div>
                    <div className="mt-2 flex items-center gap-2 text-2xl font-semibold">
                      <ShieldAlert className="text-amber-300" size={22} />
                      {selected.risk_level}
                    </div>
                  </div>
                </div>

                <div className="mt-6 space-y-4">
                  {selected.sections?.map((section) => (
                    <div key={section.title} className="rounded-3xl border border-white/10 bg-black/25 p-5">
                      <h3 className="font-semibold">{section.title}</h3>
                      <p className="mt-3 text-sm leading-6 text-slate-300">{section.content}</p>
                    </div>
                  ))}
                </div>

                <EvidenceBlock title="自动化证据" items={selected.evidence?.automationRuns} render={(item) => `${item.task_name || item.schedule_name || `Run #${item.id}`} · ${item.status} · 通过率 ${item.pass_rate ?? "-"}%`} />
                <EvidenceBlock title="执行中心证据" items={selected.evidence?.testRuns} render={(item) => `${item.plan_name || `Run #${item.id}`} · ${item.status} · 通过率 ${item.pass_rate ?? "-"}%`} />
                <EvidenceBlock title="附件证据" items={selected.evidence?.attachments} render={(item) => `${item.category || "其他证据"} · ${item.original_name || item.name} · ${item.ai_summary || item.summary || item.parsed_status}`} />
              </>
            ) : (
              <p className="text-sm text-slate-400">选择或生成一份报告后，可以在这里查看正式报告详情。</p>
            )}
          </div>

          {selected && (
            <div className="glass rounded-[2rem] p-6">
              <div className="mb-4 flex items-center gap-2">
                <MessageSquare size={18} />
                <h2 className="text-lg font-semibold">评论与复盘</h2>
              </div>
              <form onSubmit={submitComment} className="mb-4 flex gap-3">
                <input value={comment} onChange={(event) => setComment(event.target.value)} placeholder="补充结论、风险或复盘意见..." className="flex-1 rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm outline-none" />
                <button className="rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950">发送</button>
              </form>
              <div className="space-y-3">
                {comments.map((item) => (
                  <div key={item.id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                    <div className="flex justify-between text-sm">
                      <span className="font-medium">{item.author}</span>
                      <span className="text-slate-400">{item.created_at}</span>
                    </div>
                    <p className="mt-2 text-sm text-slate-300">{item.content}</p>
                  </div>
                ))}
                {!comments.length && <p className="text-sm text-slate-400">暂无评论。</p>}
              </div>
            </div>
          )}
        </section>
      </div>

      {generating && (
        <Modal title="生成真实测试报告" onClose={() => setGenerating(false)}>
          <form onSubmit={generateReport} className="space-y-4">
            <Field label="报告标题" value={generateForm.title} onChange={(value) => setGenerateForm((current) => ({ ...current, title: value }))} />
            <label>
              <span className="mb-2 block text-sm text-slate-300">报告范围</span>
              <select value={generateForm.scope_type} onChange={(event) => setGenerateForm((current) => ({ ...current, scope_type: event.target.value, scope_id: event.target.value === "all" ? "" : current.scope_id }))} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm outline-none">
                {scopeOptions.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
              </select>
            </label>
            {generateForm.scope_type !== "all" && <Field label="范围 ID" type="number" value={generateForm.scope_id} onChange={(value) => setGenerateForm((current) => ({ ...current, scope_id: value }))} />}
            <div className="flex justify-end gap-3">
              <button type="button" onClick={() => setGenerating(false)} className="rounded-2xl border border-white/10 px-4 py-2 text-sm text-slate-300">取消</button>
              <button className="rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950">生成</button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}

function Metric({ label, value, small = false }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
      <div className="text-sm text-slate-400">{label}</div>
      <div className={`mt-2 font-semibold ${small ? "text-sm" : "text-2xl"}`}>{value}</div>
    </div>
  );
}

function EvidenceBlock({ title, items = [], render }) {
  if (!items?.length) return null;
  return (
    <div className="mt-6 rounded-3xl border border-white/10 bg-white/[0.04] p-5">
      <h3 className="font-semibold">{title}</h3>
      <div className="mt-3 space-y-3">
        {items.slice(0, 8).map((item) => (
          <div key={`${title}-${item.id}`} className="rounded-2xl border border-white/10 bg-black/20 p-3 text-sm leading-6 text-slate-300">
            {render(item)}
          </div>
        ))}
      </div>
    </div>
  );
}

function Field({ label, value, onChange, type = "text" }) {
  return (
    <label>
      <span className="mb-2 block text-sm text-slate-300">{label}</span>
      <input type={type} value={value} onChange={(event) => onChange(event.target.value)} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm outline-none" required />
    </label>
  );
}

function scopeLabel(scopeType) {
  return scopeOptions.find((item) => item.value === scopeType)?.label || "全部数据";
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

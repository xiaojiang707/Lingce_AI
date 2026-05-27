import { useEffect, useMemo, useState } from "react";
import { Bot, Boxes, Cloud, Download, FileSearch, Play, RefreshCw, ShieldCheck, Smartphone, Trash2, UploadCloud, Users } from "lucide-react";
import { phase2Api, productOpsApi } from "../api/client";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const fileCategories = ["需求文档", "失败日志", "接口响应", "截图说明", "测试数据", "执行报告", "其他证据"];

export default function PhaseTwoPage() {
  const [data, setData] = useState(null);
  const [agentResult, setAgentResult] = useState(null);
  const [integrationResult, setIntegrationResult] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [analyzingId, setAnalyzingId] = useState(null);
  const [uploadCategory, setUploadCategory] = useState(fileCategories[0]);
  const [entityType, setEntityType] = useState("");
  const [entityId, setEntityId] = useState("");
  const [preview, setPreview] = useState(null);

  const fileParams = useMemo(() => ({
    ...(entityType ? { entity_type: entityType } : {}),
    ...(entityId ? { entity_id: Number(entityId) } : {}),
  }), [entityType, entityId]);

  const load = async () => {
    const [integrations, agents, schedules, files, collaboration, permissions, devops, mobile] = await Promise.all([
      phase2Api.integrations(),
      phase2Api.agents(),
      phase2Api.schedules(),
      phase2Api.files(fileParams),
      phase2Api.collaboration(),
      phase2Api.permissions(),
      phase2Api.devops(),
      phase2Api.mobileAutomation(),
    ]);
    setData({ integrations, agents, schedules, files, collaboration, permissions, devops, mobile });
  };

  useEffect(() => {
    load();
  }, [entityType, entityId]);

  const runAgent = async (id) => {
    const result = await phase2Api.runAgent(id);
    setAgentResult(result);
  };

  const upload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("category", uploadCategory);
      if (entityType) formData.append("entity_type", entityType);
      if (entityId) formData.append("entity_id", entityId);
      await phase2Api.uploadFile(formData);
      await load();
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  };

  const download = async (file) => {
    const blob = await phase2Api.downloadFile(file.id);
    downloadBlob(blob, file.original_name || file.name);
  };

  const remove = async (file) => {
    await phase2Api.deleteFile(file.id);
    await load();
  };

  const reparse = async (file) => {
    const updated = await phase2Api.reparseFile(file.id);
    setPreview(updated);
    await load();
  };

  const summarize = async (file) => {
    setAnalyzingId(file.id);
    try {
      const updated = await phase2Api.fileAiSummary(file.id);
      setPreview(updated);
      await load();
    } finally {
      setAnalyzingId(null);
    }
  };

  const openPreview = async (file) => {
    setPreview(await phase2Api.filePreview(file.id));
  };

  const testIntegration = async (provider, model = "mock-gpt-4.1") => {
    const result = await productOpsApi.testIntegration(provider, { apiKeyConfigured: false, model });
    setIntegrationResult(result);
  };

  if (!data) return <div className="text-slate-300">Loading phase two...</div>;

  return (
    <div>
      <PageHeader
        eyebrow="Phase Two"
        title="二阶段能力中心"
        description="集中展示模型接入、自动化调度、真实文件上传解析、协作权限和后续 DevOps 扩展能力。"
      />

      <div className="grid gap-6 xl:grid-cols-3">
        <Panel title="AI 与集成" icon={Cloud}>
          <div className="rounded-3xl border border-white/10 bg-white/[0.04] p-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-semibold">{data.integrations.openai.model}</h3>
                <p className="mt-2 text-sm leading-6 text-slate-400">{data.integrations.openai.description}</p>
              </div>
              <StatusBadge value={data.integrations.openai.status} />
            </div>
            <button onClick={() => testIntegration("openai", data.integrations.openai.model)} className="hover-lift mt-4 w-full rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950">
              测试连接
            </button>
            {integrationResult && (
              <div className="mt-3 rounded-2xl border border-emerald-300/20 bg-emerald-300/10 p-3 text-sm text-emerald-200">
                {integrationResult.provider} · {integrationResult.status} · {integrationResult.latencyMs}ms
              </div>
            )}
          </div>
        </Panel>

        <Panel title="AI Agent" icon={Bot}>
          <div className="space-y-3">
            {data.agents.map((agent) => (
              <div key={agent.id} className="hover-lift rounded-2xl border border-white/10 bg-black/20 p-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="font-medium">{agent.name}</h3>
                    <p className="mt-2 text-sm leading-6 text-slate-400">{agent.goal}</p>
                  </div>
                  <button onClick={() => runAgent(agent.id)} className="rounded-xl bg-white p-2 text-slate-950" title="运行 Agent">
                    <Play size={16} />
                  </button>
                </div>
              </div>
            ))}
          </div>
          {agentResult && <div className="mt-3 rounded-2xl border border-emerald-300/20 bg-emerald-300/10 p-4 text-sm text-emerald-200">{agentResult.result}</div>}
        </Panel>

        <Panel title="自动化调度" icon={Boxes}>
          <div className="space-y-3">
            {data.schedules.map((item) => (
              <div key={item.id} className="hover-lift rounded-2xl border border-white/10 bg-black/20 p-4">
                <div className="flex items-center justify-between">
                  <span className="font-medium">{item.name}</span>
                  <StatusBadge value={item.status} />
                </div>
                <p className="mt-2 text-sm text-slate-400">{item.cron} · {item.target}</p>
              </div>
            ))}
            {!data.schedules.length && <p className="text-sm text-slate-400">暂无调度任务，可到自动化页面创建。</p>}
          </div>
        </Panel>

        <Panel title="文件上传与深度解析" icon={UploadCloud}>
          <div className="mb-4 rounded-3xl border border-white/10 bg-white/[0.04] p-4">
            <div className="grid gap-3 sm:grid-cols-2">
              <select value={uploadCategory} onChange={(event) => setUploadCategory(event.target.value)} className="rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm outline-none">
                {fileCategories.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <select value={entityType} onChange={(event) => setEntityType(event.target.value)} className="rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm outline-none">
                <option value="">全部/未关联</option>
                <option value="requirement">需求</option>
                <option value="bug">Bug</option>
                <option value="test_case">测试用例</option>
                <option value="report">报告</option>
              </select>
              <input value={entityId} onChange={(event) => setEntityId(event.target.value)} className="rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm outline-none" placeholder="关联对象 ID，可为空" />
              <label className="hover-lift flex cursor-pointer items-center justify-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950">
                <UploadCloud size={16} />
                {uploading ? "上传中" : "选择文件"}
                <input type="file" onChange={upload} disabled={uploading} className="hidden" />
              </label>
            </div>
          </div>
          <div className="space-y-3">
            {data.files.map((file) => (
              <div key={file.id} className="rounded-2xl border border-white/10 bg-black/20 p-4">
                <div className="flex justify-between gap-3">
                  <div>
                    <span className="font-medium">{file.original_name || file.name}</span>
                    <p className="mt-2 text-sm text-slate-400">{file.category} · {file.size} · {file.parsed_status || file.status}</p>
                    <p className="mt-1 text-xs text-slate-500">{file.entity_type || "未关联"} {file.entity_id ? `#${file.entity_id}` : ""} · {file.line_count || 0} 行</p>
                  </div>
                  <div className="flex shrink-0 gap-2">
                    <IconButton icon={FileSearch} title="预览" onClick={() => openPreview(file)} />
                    <IconButton icon={RefreshCw} title="重新解析" onClick={() => reparse(file)} />
                    <IconButton icon={Bot} title={analyzingId === file.id ? "分析中" : "AI 总结"} onClick={() => summarize(file)} disabled={analyzingId === file.id} />
                    <IconButton icon={Download} title="下载" onClick={() => download(file)} />
                    <IconButton icon={Trash2} title="删除" onClick={() => remove(file)} danger />
                  </div>
                </div>
                {(file.ai_summary || file.summary || file.preview) && <p className="mt-3 line-clamp-3 text-xs leading-5 text-slate-400">{file.ai_summary || file.summary || file.preview}</p>}
              </div>
            ))}
            {!data.files.length && <p className="text-sm text-slate-400">还没有上传文件。</p>}
          </div>
          {preview && (
            <div className="mt-4 rounded-2xl border border-emerald-300/20 bg-black/35 p-4">
              <div className="mb-2 flex items-start justify-between gap-3">
                <div>
                  <div className="font-medium">{preview.name || preview.original_name}</div>
                  <p className="mt-1 text-xs text-slate-400">{preview.ai_summary || preview.summary || preview.parse_error || preview.parsed_status}</p>
                </div>
                <button onClick={() => setPreview(null)} className="rounded-xl border border-white/10 px-3 py-1 text-xs text-slate-300">关闭</button>
              </div>
              {!!preview.ai_suggestions?.length && (
                <ul className="mb-3 list-disc rounded-xl border border-cyan-300/20 bg-cyan-300/10 p-3 pl-6 text-xs leading-5 text-cyan-100">
                  {preview.ai_suggestions.map((item) => <li key={item}>{item}</li>)}
                </ul>
              )}
              <pre className="thin-scrollbar max-h-64 overflow-auto whitespace-pre-wrap rounded-xl bg-black/50 p-3 text-xs leading-5 text-emerald-100">{preview.preview || "没有可预览文本。"}</pre>
            </div>
          )}
        </Panel>

        <Panel title="协作与权限" icon={Users}>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-1">
            {data.collaboration.members.map((member) => (
              <div key={member.name} className="hover-lift rounded-2xl border border-white/10 bg-black/20 p-4">
                <div className="flex justify-between">
                  <span className="font-medium">{member.name}</span>
                  <span className="text-sm text-slate-400">{member.status}</span>
                </div>
                <p className="mt-2 text-sm text-slate-400">{member.role}</p>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Web / Mobile 自动化" icon={Smartphone}>
          <div className="space-y-3">
            {data.integrations.automation.map((item) => (
              <div key={item.name} className="hover-lift rounded-2xl border border-white/10 bg-black/20 p-4">
                <div className="flex justify-between">
                  <span className="font-medium">{item.name}</span>
                  <span className="text-sm text-slate-400">{item.status}</span>
                </div>
                <p className="mt-2 text-sm text-slate-400">{item.capability}</p>
              </div>
            ))}
            <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
              <div className="mb-2 flex items-center gap-2 text-sm text-slate-400">
                <ShieldCheck size={16} />
                覆盖率趋势
              </div>
              <div className="flex items-end gap-2">
                {data.mobile.coverage.map((value) => (
                  <div key={value} className="flex-1 rounded-t-xl bg-gradient-to-t from-blue-500 to-emerald-300" style={{ height: `${value * 1.5}px` }} />
                ))}
              </div>
            </div>
          </div>
        </Panel>
      </div>
    </div>
  );
}

function Panel({ title, icon: Icon, children }) {
  return (
    <section className="glass rounded-[2rem] p-5">
      <div className="mb-4 flex items-center gap-3">
        <div className="rounded-2xl bg-white p-2 text-slate-950">
          <Icon size={19} />
        </div>
        <h2 className="text-lg font-semibold">{title}</h2>
      </div>
      {children}
    </section>
  );
}

function IconButton({ icon: Icon, title, onClick, danger = false, disabled = false }) {
  return (
    <button onClick={onClick} disabled={disabled} title={title} className={`rounded-xl border border-white/10 p-2 transition hover:bg-white/10 disabled:opacity-50 ${danger ? "text-rose-200" : "text-slate-200"}`}>
      <Icon size={15} />
    </button>
  );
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

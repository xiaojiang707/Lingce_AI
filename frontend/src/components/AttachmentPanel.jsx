import { useRef, useState } from "react";
import { Bot, Download, FileSearch, RefreshCw, Trash2, UploadCloud } from "lucide-react";
import { phase2Api } from "../api/client.js";
import StatusBadge from "./StatusBadge.jsx";

const attachmentCategories = ["需求文档", "失败日志", "接口响应", "截图说明", "测试数据", "执行报告", "其他证据"];

export default function AttachmentPanel({ entityType, entityId, attachments = [], onChanged, title = "附件与解析" }) {
  const inputRef = useRef(null);
  const [category, setCategory] = useState(attachmentCategories[0]);
  const [uploading, setUploading] = useState(false);
  const [preview, setPreview] = useState(null);
  const [analyzingId, setAnalyzingId] = useState(null);

  const upload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("category", category);
      formData.append("entity_type", entityType);
      formData.append("entity_id", entityId);
      await phase2Api.uploadFile(formData);
      await onChanged?.();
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
    if (preview?.id === file.id) setPreview(null);
    await onChanged?.();
  };

  const reparse = async (file) => {
    const updated = await phase2Api.reparseFile(file.id);
    setPreview(updated);
    await onChanged?.();
  };

  const summarize = async (file) => {
    setAnalyzingId(file.id);
    try {
      const updated = await phase2Api.fileAiSummary(file.id);
      setPreview(updated);
      await onChanged?.();
    } finally {
      setAnalyzingId(null);
    }
  };

  const openPreview = async (file) => {
    setPreview(await phase2Api.filePreview(file.id));
  };

  return (
    <section className="rounded-3xl border border-white/10 bg-white/[0.04] p-4">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="font-semibold">{title}</h3>
          <p className="mt-1 text-xs text-slate-500">支持日志、Markdown、JSON、CSV、Word、Excel、PDF 文本解析，并可沉淀为报告证据。</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select value={category} onChange={(event) => setCategory(event.target.value)} className="h-10 rounded-2xl border border-white/10 bg-black/30 px-3 text-sm outline-none">
            {attachmentCategories.map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
          <button onClick={() => inputRef.current?.click()} disabled={uploading} className="hover-lift flex h-10 items-center gap-2 rounded-2xl bg-white px-3 text-sm font-medium text-slate-950 disabled:opacity-60">
            <UploadCloud size={16} />
            {uploading ? "上传中" : "上传"}
          </button>
          <input ref={inputRef} type="file" className="hidden" onChange={upload} />
        </div>
      </div>

      <div className="space-y-3">
        {attachments.map((file) => (
          <div key={file.id} className="rounded-2xl border border-white/10 bg-black/20 p-3">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <div className="break-all text-sm font-medium">{file.original_name || file.name}</div>
                <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-400">
                  <span>{file.category}</span>
                  <span>{file.size}</span>
                  <span>{file.line_count || 0} 行</span>
                  {!!file.page_count && <span>{file.page_count} 页</span>}
                  {!!file.sheet_count && <span>{file.sheet_count} Sheet</span>}
                  <StatusBadge value={file.parsed_status || file.status} />
                  {file.ai_risk_level && <StatusBadge value={`AI风险${file.ai_risk_level}`} />}
                </div>
                {(file.ai_summary || file.summary || file.parse_error) && (
                  <p className="mt-2 line-clamp-2 text-xs leading-5 text-slate-400">{file.ai_summary || file.summary || file.parse_error}</p>
                )}
              </div>
              <div className="flex shrink-0 gap-2">
                <IconButton title="预览" onClick={() => openPreview(file)} icon={FileSearch} />
                <IconButton title="重新解析" onClick={() => reparse(file)} icon={RefreshCw} />
                <IconButton title={analyzingId === file.id ? "分析中" : "AI 总结"} onClick={() => summarize(file)} icon={Bot} disabled={analyzingId === file.id} />
                <IconButton title="下载" onClick={() => download(file)} icon={Download} />
                <IconButton title="删除" onClick={() => remove(file)} icon={Trash2} danger />
              </div>
            </div>
          </div>
        ))}
        {!attachments.length && <p className="rounded-2xl border border-dashed border-white/10 p-4 text-sm text-slate-400">暂无附件。可以上传需求文档、失败日志、接口响应、截图说明或测试数据。</p>}
      </div>

      {preview && (
        <div className="mt-4 rounded-2xl border border-emerald-300/20 bg-black/35 p-4">
          <div className="mb-3 flex items-start justify-between gap-3">
            <div>
              <div className="font-medium">{preview.name || preview.original_name}</div>
              <p className="mt-1 text-xs text-slate-400">{preview.summary || preview.parse_error || preview.parsed_status}</p>
            </div>
            <button onClick={() => setPreview(null)} className="rounded-xl border border-white/10 px-3 py-1 text-xs text-slate-300 hover:bg-white/10">关闭</button>
          </div>
          {preview.ai_summary && (
            <div className="mb-3 rounded-xl border border-cyan-300/20 bg-cyan-300/10 p-3 text-xs leading-5 text-cyan-100">
              <div className="font-semibold">AI 总结：{preview.ai_summary}</div>
              <div className="mt-1">风险等级：{preview.ai_risk_level || "中"}</div>
              {!!preview.ai_suggestions?.length && (
                <ul className="mt-2 list-disc pl-5">
                  {preview.ai_suggestions.map((item) => <li key={item}>{item}</li>)}
                </ul>
              )}
            </div>
          )}
          <pre className="thin-scrollbar max-h-80 overflow-auto whitespace-pre-wrap rounded-xl bg-black/50 p-3 text-xs leading-5 text-emerald-100">{preview.preview || "没有可预览文本。"}</pre>
        </div>
      )}
    </section>
  );
}

function IconButton({ title, onClick, icon: Icon, danger = false, disabled = false }) {
  return (
    <button onClick={onClick} disabled={disabled} className={`rounded-xl border border-white/10 p-2 transition hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50 ${danger ? "text-rose-200" : "text-slate-200"}`} title={title}>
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

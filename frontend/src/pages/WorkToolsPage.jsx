import { useEffect, useState } from "react";
import { CheckCircle2, DownloadCloud, PlugZap, Plus, RefreshCw } from "lucide-react";
import { workToolApi } from "../api/client";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const defaultForm = {
  provider: "jira",
  name: "公司 Jira",
  base_url: "https://jira.example.com",
  project_key: "QA",
  auth_type: "api_token",
  token: "mock-token",
};

export default function WorkToolsPage() {
  const [providers, setProviders] = useState([]);
  const [connections, setConnections] = useState([]);
  const [history, setHistory] = useState([]);
  const [selected, setSelected] = useState(null);
  const [items, setItems] = useState([]);
  const [result, setResult] = useState(null);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(defaultForm);

  const load = async () => {
    const [providerData, connectionData, historyData] = await Promise.all([
      workToolApi.providers(),
      workToolApi.connections(),
      workToolApi.syncHistory(),
    ]);
    setProviders(providerData);
    setConnections(connectionData);
    setHistory(historyData);
    if (!selected && connectionData[0]) {
      setSelected(connectionData[0]);
      setItems(await workToolApi.items(connectionData[0].id));
    }
  };

  useEffect(() => {
    load();
  }, []);

  const selectConnection = async (connection) => {
    setSelected(connection);
    setItems(await workToolApi.items(connection.id));
    setResult(null);
  };

  const create = async (event) => {
    event.preventDefault();
    const created = await workToolApi.createConnection(form);
    setOpen(false);
    setForm(defaultForm);
    await load();
    await selectConnection(created);
  };

  const test = async () => {
    const response = await workToolApi.testConnection(selected.id);
    setResult(`${selected.name} ${response.status}，延迟 ${response.latencyMs}ms`);
  };

  const sync = async () => {
    const response = await workToolApi.syncConnection(selected.id);
    setResult(`同步完成，可导入事项 ${response.importable_count} 条`);
    setItems(await workToolApi.items(selected.id));
    setHistory(await workToolApi.syncHistory());
  };

  const importItem = async (item) => {
    const response = await workToolApi.importItem(item.id);
    setResult(`${item.external_key} 已导入为 ${response.target_type === "bug" ? "Bug" : "需求"} #${response.target_id}`);
    setItems(await workToolApi.items(selected.id));
  };

  return (
    <div>
      <PageHeader
        eyebrow="Work Tool Integrations"
        title="企业工作工具集成"
        description="连接 Jira、禅道、TAPD、GitLab Issues，同步外部需求和缺陷，并导入到 灵测AI 的测试流程中。"
        action={
          <button onClick={() => setOpen(true)} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950">
            <Plus size={17} />
            新建连接
          </button>
        }
      />

      <div className="grid gap-6 xl:grid-cols-[0.78fr_1.22fr]">
        <section className="space-y-6">
          <div className="glass rounded-[2rem] p-6">
            <div className="mb-4 flex items-center gap-2">
              <PlugZap size={18} />
              <h2 className="text-lg font-semibold">连接列表</h2>
            </div>
            <div className="space-y-3">
              {connections.map((connection) => (
                <button
                  key={connection.id}
                  onClick={() => selectConnection(connection)}
                  className={`hover-lift w-full rounded-2xl border p-4 text-left ${
                    selected?.id === connection.id ? "border-white/30 bg-white/[0.08]" : "border-white/10 bg-white/[0.04]"
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="font-medium">{connection.name}</div>
                      <p className="mt-1 text-sm text-slate-400">{connection.provider} · {connection.project_key}</p>
                    </div>
                    <StatusBadge value={connection.status === "synced" ? "通过" : "待执行"} />
                  </div>
                </button>
              ))}
              {!connections.length && <p className="text-sm text-slate-400">还没有连接，先创建一个 Jira 或禅道连接。</p>}
            </div>
          </div>

          <div className="glass rounded-[2rem] p-6">
            <h2 className="mb-4 text-lg font-semibold">支持工具</h2>
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-1">
              {providers.map((provider) => (
                <div key={provider.key} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                  <div className="font-medium">{provider.name}</div>
                  <p className="mt-2 text-sm text-slate-400">需求：{provider.requirementType} · 缺陷：{provider.bugType}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="space-y-6">
          <div className="glass rounded-[2rem] p-6">
            {selected ? (
              <>
                <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                  <div>
                    <h2 className="text-2xl font-semibold">{selected.name}</h2>
                    <p className="mt-2 text-sm text-slate-400">{selected.base_url} · {selected.auth_type} · {selected.token_mask}</p>
                  </div>
                  <div className="flex gap-3">
                    <button onClick={test} className="hover-lift flex items-center gap-2 rounded-2xl border border-white/10 px-4 py-2 text-sm text-slate-200">
                      <CheckCircle2 size={16} />
                      测试连接
                    </button>
                    <button onClick={sync} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950">
                      <RefreshCw size={16} />
                      同步
                    </button>
                  </div>
                </div>
                {result && <div className="mt-4 rounded-2xl border border-emerald-300/20 bg-emerald-300/10 p-3 text-sm text-emerald-200">{result}</div>}
              </>
            ) : (
              <p className="text-sm text-slate-400">请选择或创建一个工作工具连接。</p>
            )}
          </div>

          <div className="glass rounded-[2rem] p-6">
            <h2 className="mb-4 text-lg font-semibold">外部事项</h2>
            <div className="space-y-3">
              {items.map((item) => (
                <div key={item.id} className="rounded-2xl border border-white/10 bg-black/20 p-4">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-medium">{item.external_key}</span>
                        <StatusBadge value={item.item_type === "bug" ? "高风险" : "进行中"} />
                        {item.imported ? <StatusBadge value="已完成" /> : null}
                      </div>
                      <h3 className="mt-2 font-semibold">{item.title}</h3>
                      <p className="mt-2 text-sm leading-6 text-slate-400">{item.description}</p>
                      <p className="mt-2 text-xs text-slate-500">{item.priority} · {item.status} · {item.assignee}</p>
                    </div>
                    <button
                      onClick={() => importItem(item)}
                      disabled={Boolean(item.imported)}
                      className="hover-lift flex items-center justify-center gap-2 rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      <DownloadCloud size={16} />
                      {item.imported ? "已导入" : "导入"}
                    </button>
                  </div>
                </div>
              ))}
              {!items.length && <p className="text-sm text-slate-400">还没有外部事项，点击同步后会生成可导入数据。</p>}
            </div>
          </div>

          <div className="glass rounded-[2rem] p-6">
            <h2 className="mb-4 text-lg font-semibold">同步历史</h2>
            <div className="space-y-3">
              {history.map((run) => (
                <div key={run.id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                  <div className="flex justify-between gap-3">
                    <span className="font-medium">{run.connection_name}</span>
                    <span className="text-sm text-slate-400">{run.created_at}</span>
                  </div>
                  <p className="mt-2 text-sm text-slate-400">{run.message}</p>
                </div>
              ))}
              {!history.length && <p className="text-sm text-slate-400">暂无同步历史。</p>}
            </div>
          </div>
        </section>
      </div>

      {open && (
        <Modal title="新建工作工具连接" onClose={() => setOpen(false)}>
          <form onSubmit={create} className="space-y-4">
            <Select label="工具类型" value={form.provider} onChange={(value) => setForm({ ...form, provider: value })} options={providers.map((item) => ({ label: item.name, value: item.key }))} />
            <Field label="连接名称" value={form.name} onChange={(value) => setForm({ ...form, name: value })} />
            <Field label="服务地址" value={form.base_url} onChange={(value) => setForm({ ...form, base_url: value })} />
            <Field label="项目 Key" value={form.project_key} onChange={(value) => setForm({ ...form, project_key: value })} />
            <Select label="认证方式" value={form.auth_type} onChange={(value) => setForm({ ...form, auth_type: value })} options={[{ label: "API Token", value: "api_token" }, { label: "Basic Auth", value: "basic" }, { label: "Personal Access Token", value: "pat" }]} />
            <Field label="Token" value={form.token} onChange={(value) => setForm({ ...form, token: value })} />
            <div className="flex justify-end gap-3">
              <button type="button" onClick={() => setOpen(false)} className="rounded-2xl border border-white/10 px-4 py-2 text-sm text-slate-300">取消</button>
              <button className="rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950">保存连接</button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}

function Field({ label, value, onChange }) {
  return (
    <label>
      <span className="mb-2 block text-sm text-slate-300">{label}</span>
      <input value={value} onChange={(event) => onChange(event.target.value)} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none" required />
    </label>
  );
}

function Select({ label, value, onChange, options }) {
  return (
    <label>
      <span className="mb-2 block text-sm text-slate-300">{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none">
        {options.map((option) => (
          <option key={option.value} value={option.value}>{option.label}</option>
        ))}
      </select>
    </label>
  );
}

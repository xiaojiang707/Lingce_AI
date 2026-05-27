import { useEffect, useState } from "react";
import { Bot, BrainCircuit, FileText, Gauge, Play, Plus, ShieldCheck } from "lucide-react";
import { enterpriseAiApi } from "../api/client";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const providerDefault = {
  name: "OpenAI 生产配置",
  provider_type: "openai",
  base_url: "https://api.openai.com/v1",
  model: "gpt-4.1",
  api_key: "mock-key",
  fallback_provider: "mock-local",
  status: "enabled",
};

const templateDefault = {
  name: "失败日志分析模板",
  scenario: "log_analysis",
  system_prompt: "你是企业级测试专家。",
  user_prompt: "请分析以下失败日志：{{log}}",
  version: "1.0.0",
};

export default function EnterpriseAIPage() {
  const [providers, setProviders] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [invocations, setInvocations] = useState([]);
  const [usage, setUsage] = useState({ total_calls: 0, total_tokens: 0, avg_latency: 0, by_scenario: [] });
  const [audit, setAudit] = useState([]);
  const [fallback, setFallback] = useState(null);
  const [result, setResult] = useState(null);
  const [providerOpen, setProviderOpen] = useState(false);
  const [templateOpen, setTemplateOpen] = useState(false);
  const [invokeOpen, setInvokeOpen] = useState(false);
  const [providerForm, setProviderForm] = useState(providerDefault);
  const [templateForm, setTemplateForm] = useState(templateDefault);
  const [invokeForm, setInvokeForm] = useState({ provider_id: "", template_id: "", scenario: "log_analysis", input_text: "AssertionError: duplicate callback changed status twice" });

  const load = async () => {
    const [providerData, templateData, invocationData, usageData, auditData, fallbackData] = await Promise.all([
      enterpriseAiApi.providers(),
      enterpriseAiApi.templates(),
      enterpriseAiApi.invocations(),
      enterpriseAiApi.usage(),
      enterpriseAiApi.audit(),
      enterpriseAiApi.fallbackPolicy(),
    ]);
    setProviders(providerData);
    setTemplates(templateData);
    setInvocations(invocationData);
    setUsage(usageData);
    setAudit(auditData);
    setFallback(fallbackData);
    if (providerData[0]) setInvokeForm((current) => ({ ...current, provider_id: current.provider_id || providerData[0].id }));
    if (templateData[0]) setInvokeForm((current) => ({ ...current, template_id: current.template_id || templateData[0].id, scenario: templateData[0].scenario }));
  };

  useEffect(() => {
    load();
  }, []);

  const createProvider = async (event) => {
    event.preventDefault();
    const created = await enterpriseAiApi.createProvider(providerForm);
    setProviderOpen(false);
    setInvokeForm((current) => ({ ...current, provider_id: created.id }));
    await load();
  };

  const createTemplate = async (event) => {
    event.preventDefault();
    const created = await enterpriseAiApi.createTemplate(templateForm);
    setTemplateOpen(false);
    setInvokeForm((current) => ({ ...current, template_id: created.id, scenario: created.scenario }));
    await load();
  };

  const testProvider = async (provider) => {
    const response = await enterpriseAiApi.testProvider(provider.id);
    setResult(`${provider.name} ${response.status} · ${response.model} · ${response.latencyMs}ms`);
    await load();
  };

  const invoke = async (event) => {
    event.preventDefault();
    const response = await enterpriseAiApi.invoke({
      ...invokeForm,
      provider_id: Number(invokeForm.provider_id),
      template_id: Number(invokeForm.template_id),
    });
    setResult(response.output);
    setInvokeOpen(false);
    await load();
  };

  return (
    <div>
      <PageHeader
        eyebrow="Enterprise AI"
        title="企业 AI 中心"
        description="统一管理 OpenAI、Azure OpenAI、私有大模型、Prompt 模板、调用日志、Token 用量、审计与降级策略。"
        action={
          <div className="flex flex-wrap gap-3">
            <button onClick={() => setTemplateOpen(true)} className="hover-lift rounded-2xl border border-white/10 px-4 py-3 text-sm text-slate-200">新建模板</button>
            <button onClick={() => setInvokeOpen(true)} className="hover-lift rounded-2xl border border-white/10 px-4 py-3 text-sm text-slate-200">试运行</button>
            <button onClick={() => setProviderOpen(true)} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950">
              <Plus size={17} />
              新建供应商
            </button>
          </div>
        }
      />

      {result && <div className="mb-6 rounded-2xl border border-cyan-300/20 bg-cyan-300/10 p-4 text-sm leading-6 text-cyan-200">{result}</div>}

      <div className="grid gap-6 xl:grid-cols-[0.78fr_1.22fr]">
        <section className="space-y-6">
          <Panel title="模型供应商" icon={BrainCircuit}>
            {providers.map((provider) => (
              <Card key={provider.id}>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="font-medium">{provider.name}</div>
                    <p className="mt-1 text-sm text-slate-400">{provider.provider_type} · {provider.model}</p>
                    <p className="mt-1 text-xs text-slate-500">{provider.base_url} · {provider.api_key_mask}</p>
                  </div>
                  <button onClick={() => testProvider(provider)} className="rounded-xl border border-white/10 px-3 py-2 text-xs text-slate-300 hover:bg-white/10">测试</button>
                </div>
              </Card>
            ))}
            {!providers.length && <Empty text="暂无模型供应商。" />}
          </Panel>

          <Panel title="Prompt 模板" icon={FileText}>
            {templates.map((template) => (
              <Card key={template.id}>
                <div className="flex justify-between gap-3">
                  <div>
                    <div className="font-medium">{template.name}</div>
                    <p className="mt-1 text-sm text-slate-400">{template.scenario} · v{template.version}</p>
                  </div>
                  <StatusBadge value={template.status === "active" ? "通过" : "待执行"} />
                </div>
                <p className="mt-2 line-clamp-2 text-sm text-slate-400">{template.user_prompt}</p>
              </Card>
            ))}
            {!templates.length && <Empty text="暂无 Prompt 模板。" />}
          </Panel>
        </section>

        <section className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-3">
            <Metric label="调用次数" value={usage.total_calls} />
            <Metric label="Token 用量" value={usage.total_tokens} />
            <Metric label="平均延迟" value={`${usage.avg_latency}ms`} />
          </div>

          <Panel title="调用日志" icon={Bot}>
            {invocations.map((item) => (
              <Card key={item.id}>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="font-medium">{item.scenario}</div>
                    <p className="mt-1 text-sm text-slate-400">{item.provider_name} · {item.template_name} · {item.actor}</p>
                  </div>
                  <StatusBadge value={item.status === "success" ? "通过" : "高风险"} />
                </div>
                <p className="mt-2 text-sm text-slate-400">tokens {item.total_tokens} · latency {item.latency_ms}ms</p>
              </Card>
            ))}
            {!invocations.length && <Empty text="暂无 AI 调用日志。" />}
          </Panel>

          <div className="grid gap-6 lg:grid-cols-2">
            <Panel title="降级策略" icon={ShieldCheck}>
              {fallback?.rules?.map((rule) => <Card key={rule}>{rule}</Card>)}
            </Panel>
            <Panel title="审计日志" icon={Gauge}>
              {audit.slice(0, 6).map((item) => (
                <Card key={item.id}>
                  <div className="font-medium">{item.action}</div>
                  <p className="mt-1 text-sm text-slate-400">{item.actor}</p>
                  <p className="mt-1 text-xs text-slate-500">{item.detail}</p>
                </Card>
              ))}
              {!audit.length && <Empty text="暂无审计日志。" />}
            </Panel>
          </div>
        </section>
      </div>

      {providerOpen && (
        <Modal title="新建 AI 供应商" onClose={() => setProviderOpen(false)}>
          <Form onSubmit={createProvider} onCancel={() => setProviderOpen(false)} submit="保存供应商">
            <Field label="名称" value={providerForm.name} onChange={(value) => setProviderForm({ ...providerForm, name: value })} />
            <Select label="类型" value={providerForm.provider_type} onChange={(value) => setProviderForm({ ...providerForm, provider_type: value })} options={["openai", "azure-openai", "private-llm", "mock-local"].map((value) => ({ label: value, value }))} />
            <Field label="Base URL" value={providerForm.base_url} onChange={(value) => setProviderForm({ ...providerForm, base_url: value })} />
            <Field label="模型" value={providerForm.model} onChange={(value) => setProviderForm({ ...providerForm, model: value })} />
            <Field label="API Key" value={providerForm.api_key} onChange={(value) => setProviderForm({ ...providerForm, api_key: value })} />
            <Field label="降级供应商" value={providerForm.fallback_provider} onChange={(value) => setProviderForm({ ...providerForm, fallback_provider: value })} />
          </Form>
        </Modal>
      )}

      {templateOpen && (
        <Modal title="新建 Prompt 模板" onClose={() => setTemplateOpen(false)}>
          <Form onSubmit={createTemplate} onCancel={() => setTemplateOpen(false)} submit="保存模板">
            <Field label="模板名称" value={templateForm.name} onChange={(value) => setTemplateForm({ ...templateForm, name: value })} />
            <Select label="场景" value={templateForm.scenario} onChange={(value) => setTemplateForm({ ...templateForm, scenario: value })} options={["log_analysis", "case_generation", "bug_analysis", "daily_report"].map((value) => ({ label: value, value }))} />
            <Field label="系统 Prompt" value={templateForm.system_prompt} onChange={(value) => setTemplateForm({ ...templateForm, system_prompt: value })} />
            <Field label="用户 Prompt" value={templateForm.user_prompt} onChange={(value) => setTemplateForm({ ...templateForm, user_prompt: value })} />
            <Field label="版本" value={templateForm.version} onChange={(value) => setTemplateForm({ ...templateForm, version: value })} />
          </Form>
        </Modal>
      )}

      {invokeOpen && (
        <Modal title="AI 试运行" onClose={() => setInvokeOpen(false)}>
          <Form onSubmit={invoke} onCancel={() => setInvokeOpen(false)} submit="执行调用">
            <Select label="供应商" value={invokeForm.provider_id} onChange={(value) => setInvokeForm({ ...invokeForm, provider_id: value })} options={providers.map((item) => ({ label: item.name, value: item.id }))} />
            <Select label="模板" value={invokeForm.template_id} onChange={(value) => {
              const template = templates.find((item) => String(item.id) === String(value));
              setInvokeForm({ ...invokeForm, template_id: value, scenario: template?.scenario || invokeForm.scenario });
            }} options={templates.map((item) => ({ label: item.name, value: item.id }))} />
            <label>
              <span className="mb-2 block text-sm text-slate-300">输入内容</span>
              <textarea value={invokeForm.input_text} onChange={(event) => setInvokeForm({ ...invokeForm, input_text: event.target.value })} rows={5} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none" />
            </label>
          </Form>
        </Modal>
      )}
    </div>
  );
}

function Panel({ title, icon: Icon, children }) {
  return (
    <section className="glass rounded-[2rem] p-6">
      <div className="mb-4 flex items-center gap-2">
        <Icon size={18} />
        <h2 className="text-lg font-semibold">{title}</h2>
      </div>
      <div className="space-y-3">{children}</div>
    </section>
  );
}

function Card({ children }) {
  return <div className="hover-lift rounded-2xl border border-white/10 bg-black/20 p-4 text-sm text-slate-300">{children}</div>;
}

function Empty({ text }) {
  return <p className="text-sm text-slate-400">{text}</p>;
}

function Metric({ label, value }) {
  return (
    <div className="glass rounded-[2rem] p-5">
      <div className="text-sm text-slate-400">{label}</div>
      <div className="mt-2 text-2xl font-semibold">{value}</div>
    </div>
  );
}

function Form({ children, onSubmit, onCancel, submit }) {
  return (
    <form onSubmit={onSubmit} className="space-y-4">
      {children}
      <div className="flex justify-end gap-3">
        <button type="button" onClick={onCancel} className="rounded-2xl border border-white/10 px-4 py-2 text-sm text-slate-300">取消</button>
        <button className="rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950">{submit}</button>
      </div>
    </form>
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
      <select value={value} onChange={(event) => onChange(event.target.value)} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none" required>
        {options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
      </select>
    </label>
  );
}

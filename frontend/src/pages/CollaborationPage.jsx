import { useEffect, useState } from "react";
import { BellRing, CheckCircle2, MessageSquareMore, Plus, Send, ShieldCheck } from "lucide-react";
import { collabApi } from "../api/client";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const channelDefault = {
  provider: "feishu",
  name: "测试团队飞书群",
  webhook_url: "https://open.feishu.cn/mock-webhook",
  secret: "mock-secret",
  status: "enabled",
};

const ruleDefault = {
  name: "自动化失败告警",
  event_type: "automation_failed",
  channel_id: "",
  severity: "high",
  enabled: true,
};

export default function CollaborationPage() {
  const [providers, setProviders] = useState([]);
  const [channels, setChannels] = useState([]);
  const [rules, setRules] = useState([]);
  const [messages, setMessages] = useState([]);
  const [approvals, setApprovals] = useState([]);
  const [result, setResult] = useState(null);
  const [channelOpen, setChannelOpen] = useState(false);
  const [ruleOpen, setRuleOpen] = useState(false);
  const [dailyOpen, setDailyOpen] = useState(false);
  const [approvalOpen, setApprovalOpen] = useState(false);
  const [channelForm, setChannelForm] = useState(channelDefault);
  const [ruleForm, setRuleForm] = useState(ruleDefault);
  const [dailyForm, setDailyForm] = useState({ channel_id: "", title: "今日测试日报", content: "通过率 94%，新增 Bug 3 个，高风险 1 个。" });
  const [approvalForm, setApprovalForm] = useState({ title: "灰度发布审批", description: "支付链路回归通过后申请灰度。", approver: "QA Lead", status: "pending" });

  const load = async () => {
    const [providerData, channelData, ruleData, messageData, approvalData] = await Promise.all([
      collabApi.providers(),
      collabApi.channels(),
      collabApi.alertRules(),
      collabApi.messages(),
      collabApi.approvals(),
    ]);
    setProviders(providerData);
    setChannels(channelData);
    setRules(ruleData);
    setMessages(messageData);
    setApprovals(approvalData);
    if (channelData[0]) {
      setRuleForm((current) => ({ ...current, channel_id: current.channel_id || channelData[0].id }));
      setDailyForm((current) => ({ ...current, channel_id: current.channel_id || channelData[0].id }));
    }
  };

  useEffect(() => {
    load();
  }, []);

  const createChannel = async (event) => {
    event.preventDefault();
    const created = await collabApi.createChannel(channelForm);
    setChannelOpen(false);
    setRuleForm((current) => ({ ...current, channel_id: created.id }));
    setDailyForm((current) => ({ ...current, channel_id: created.id }));
    await load();
  };

  const testChannel = async (channel) => {
    const response = await collabApi.testChannel(channel.id);
    setResult(`${channel.name} ${response.status} · ${response.mode}`);
    await load();
  };

  const createRule = async (event) => {
    event.preventDefault();
    await collabApi.createAlertRule({ ...ruleForm, channel_id: Number(ruleForm.channel_id) });
    setRuleOpen(false);
    await load();
  };

  const sendDaily = async (event) => {
    event.preventDefault();
    const response = await collabApi.sendDailyReport({ ...dailyForm, channel_id: Number(dailyForm.channel_id) });
    setResult(`日报${response.status} · message #${response.message_id}`);
    setDailyOpen(false);
    await load();
  };

  const createApproval = async (event) => {
    event.preventDefault();
    await collabApi.createApproval(approvalForm);
    setApprovalOpen(false);
    await load();
  };

  const decide = async (approval, decision) => {
    await collabApi.decideApproval(approval.id, decision);
    await load();
  };

  return (
    <div>
      <PageHeader
        eyebrow="Notifications & Collaboration"
        title="通知与协作"
        description="接入企业微信、飞书、钉钉、Slack、Teams，管理机器人通知、失败告警、日报推送和发布审批流。"
        action={
          <div className="flex flex-wrap gap-3">
            <button onClick={() => setRuleOpen(true)} className="hover-lift rounded-2xl border border-white/10 px-4 py-3 text-sm text-slate-200">新建告警</button>
            <button onClick={() => setDailyOpen(true)} className="hover-lift rounded-2xl border border-white/10 px-4 py-3 text-sm text-slate-200">发送日报</button>
            <button onClick={() => setApprovalOpen(true)} className="hover-lift rounded-2xl border border-white/10 px-4 py-3 text-sm text-slate-200">发起审批</button>
            <button onClick={() => setChannelOpen(true)} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950">
              <Plus size={17} />
              新建渠道
            </button>
          </div>
        }
      />

      {result && <div className="mb-6 rounded-2xl border border-emerald-300/20 bg-emerald-300/10 p-4 text-sm text-emerald-200">{result}</div>}

      <div className="grid gap-6 xl:grid-cols-[0.78fr_1.22fr]">
        <section className="space-y-6">
          <Panel title="通知渠道" icon={MessageSquareMore}>
            {channels.map((channel) => (
              <Card key={channel.id}>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="font-medium">{channel.name}</div>
                    <p className="mt-1 text-sm text-slate-400">{channel.provider} · {channel.status}</p>
                    <p className="mt-1 truncate text-xs text-slate-500">{channel.webhook_url}</p>
                  </div>
                  <button onClick={() => testChannel(channel)} className="rounded-xl border border-white/10 px-3 py-2 text-xs text-slate-300 hover:bg-white/10">测试</button>
                </div>
              </Card>
            ))}
            {!channels.length && <Empty text="暂无通知渠道。" />}
          </Panel>

          <Panel title="支持平台" icon={Send}>
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-1">
              {providers.map((provider) => (
                <Card key={provider.key}>
                  <div className="font-medium">{provider.name}</div>
                  <p className="mt-1 text-sm text-slate-400">{provider.key} · {provider.message_type}</p>
                </Card>
              ))}
            </div>
          </Panel>

          <Panel title="告警规则" icon={BellRing}>
            {rules.map((rule) => (
              <Card key={rule.id}>
                <div className="flex justify-between gap-3">
                  <div>
                    <div className="font-medium">{rule.name}</div>
                    <p className="mt-1 text-sm text-slate-400">{rule.event_type} · {rule.channel_name}</p>
                  </div>
                  <StatusBadge value={rule.enabled ? "通过" : "待执行"} />
                </div>
              </Card>
            ))}
            {!rules.length && <Empty text="暂无告警规则。" />}
          </Panel>
        </section>

        <section className="space-y-6">
          <Panel title="消息记录" icon={CheckCircle2}>
            {messages.map((message) => (
              <Card key={message.id}>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="font-medium">{message.title}</div>
                    <p className="mt-1 text-sm text-slate-400">{message.channel_name} · {message.provider} · {message.mode}</p>
                  </div>
                  <StatusBadge value={message.send_status === "success" ? "通过" : "高风险"} />
                </div>
                <p className="mt-2 text-sm text-slate-400">{message.content}</p>
              </Card>
            ))}
            {!messages.length && <Empty text="暂无消息记录。" />}
          </Panel>

          <Panel title="审批流" icon={ShieldCheck}>
            {approvals.map((approval) => (
              <Card key={approval.id}>
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div>
                    <div className="font-medium">{approval.title}</div>
                    <p className="mt-1 text-sm text-slate-400">{approval.description}</p>
                    <p className="mt-1 text-xs text-slate-500">申请人 {approval.requester} · 审批人 {approval.approver}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge value={approval.status === "approved" ? "通过" : approval.status === "rejected" ? "高风险" : "待执行"} />
                    {approval.status === "pending" && (
                      <>
                        <button onClick={() => decide(approval, "approved")} className="rounded-xl bg-white px-3 py-2 text-xs font-medium text-slate-950">通过</button>
                        <button onClick={() => decide(approval, "rejected")} className="rounded-xl border border-white/10 px-3 py-2 text-xs text-slate-300">拒绝</button>
                      </>
                    )}
                  </div>
                </div>
              </Card>
            ))}
            {!approvals.length && <Empty text="暂无审批。" />}
          </Panel>
        </section>
      </div>

      {channelOpen && (
        <Modal title="新建通知渠道" onClose={() => setChannelOpen(false)}>
          <Form onSubmit={createChannel} onCancel={() => setChannelOpen(false)} submit="保存渠道">
            <Select label="平台" value={channelForm.provider} onChange={(value) => setChannelForm({ ...channelForm, provider: value })} options={providers.map((item) => ({ label: item.name, value: item.key }))} />
            <Field label="渠道名称" value={channelForm.name} onChange={(value) => setChannelForm({ ...channelForm, name: value })} />
            <Field label="Webhook URL" value={channelForm.webhook_url} onChange={(value) => setChannelForm({ ...channelForm, webhook_url: value })} />
            <Field label="签名 Secret" value={channelForm.secret} onChange={(value) => setChannelForm({ ...channelForm, secret: value })} />
          </Form>
        </Modal>
      )}

      {ruleOpen && (
        <Modal title="新建告警规则" onClose={() => setRuleOpen(false)}>
          <Form onSubmit={createRule} onCancel={() => setRuleOpen(false)} submit="保存告警">
            <Field label="规则名称" value={ruleForm.name} onChange={(value) => setRuleForm({ ...ruleForm, name: value })} />
            <Select label="事件类型" value={ruleForm.event_type} onChange={(value) => setRuleForm({ ...ruleForm, event_type: value })} options={["automation_failed", "ci_failed", "release_risk", "bug_created", "daily_report"].map((value) => ({ label: value, value }))} />
            <Select label="通知渠道" value={ruleForm.channel_id} onChange={(value) => setRuleForm({ ...ruleForm, channel_id: value })} options={channels.map((item) => ({ label: item.name, value: item.id }))} />
            <Select label="严重级别" value={ruleForm.severity} onChange={(value) => setRuleForm({ ...ruleForm, severity: value })} options={["low", "medium", "high", "critical"].map((value) => ({ label: value, value }))} />
          </Form>
        </Modal>
      )}

      {dailyOpen && (
        <Modal title="发送测试日报" onClose={() => setDailyOpen(false)}>
          <Form onSubmit={sendDaily} onCancel={() => setDailyOpen(false)} submit="发送日报">
            <Select label="通知渠道" value={dailyForm.channel_id} onChange={(value) => setDailyForm({ ...dailyForm, channel_id: value })} options={channels.map((item) => ({ label: item.name, value: item.id }))} />
            <Field label="标题" value={dailyForm.title} onChange={(value) => setDailyForm({ ...dailyForm, title: value })} />
            <label>
              <span className="mb-2 block text-sm text-slate-300">内容</span>
              <textarea value={dailyForm.content} onChange={(event) => setDailyForm({ ...dailyForm, content: event.target.value })} rows={5} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none" />
            </label>
          </Form>
        </Modal>
      )}

      {approvalOpen && (
        <Modal title="发起审批" onClose={() => setApprovalOpen(false)}>
          <Form onSubmit={createApproval} onCancel={() => setApprovalOpen(false)} submit="提交审批">
            <Field label="标题" value={approvalForm.title} onChange={(value) => setApprovalForm({ ...approvalForm, title: value })} />
            <Field label="描述" value={approvalForm.description} onChange={(value) => setApprovalForm({ ...approvalForm, description: value })} />
            <Field label="审批人" value={approvalForm.approver} onChange={(value) => setApprovalForm({ ...approvalForm, approver: value })} />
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
  return <div className="hover-lift rounded-2xl border border-white/10 bg-black/20 p-4">{children}</div>;
}

function Empty({ text }) {
  return <p className="text-sm text-slate-400">{text}</p>;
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

import { useEffect, useState } from "react";
import { Bot, Camera, Cpu, FileText, Film, FlaskConical, GitBranch, MonitorSmartphone, PackageCheck, Play, Plus, Server, TimerReset } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { automationApi, executionApi, reportsApi } from "../api/client";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const envDefault = {
  name: "本机 Selenium 执行环境",
  runner_type: "selenium",
  base_url: "http://127.0.0.1:8000",
  capabilities: "python,pytest,selenium,chrome,local-mysql",
  status: "online",
};

const suiteDefault = {
  name: "本机 Selenium UI 套件",
  framework: "selenium",
  suite_type: "ui",
  command: "python -m pytest local_tests/ui -q",
  case_count: 3,
};

const runnerOptions = ["pytest", "selenium", "appium", "npm"];
const frameworkOptions = ["pytest", "selenium", "appium", "npm"];

export default function ExecutionCenterPage() {
  const navigate = useNavigate();
  const [environments, setEnvironments] = useState([]);
  const [suites, setSuites] = useState([]);
  const [plans, setPlans] = useState([]);
  const [runs, setRuns] = useState([]);
  const [schedules, setSchedules] = useState([]);
  const [scheduleRuns, setScheduleRuns] = useState([]);
  const [selectedRun, setSelectedRun] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [runningPlanId, setRunningPlanId] = useState(null);
  const [reporting, setReporting] = useState(false);
  const [envOpen, setEnvOpen] = useState(false);
  const [suiteOpen, setSuiteOpen] = useState(false);
  const [planOpen, setPlanOpen] = useState(false);
  const [concurrencyLimit] = useState(2);
  const [envForm, setEnvForm] = useState(envDefault);
  const [suiteForm, setSuiteForm] = useState(suiteDefault);
  const [planForm, setPlanForm] = useState({ name: "本机每日冒烟计划", environment_id: "", suite_id: "", schedule: "manual", owner: "我" });

  const load = async () => {
    const [envData, suiteData, planData, runData, scheduleData, scheduleRunData] = await Promise.all([
      executionApi.environments(),
      executionApi.suites(),
      executionApi.plans(),
      executionApi.runs(),
      automationApi.schedules(),
      automationApi.scheduleRuns(),
    ]);
    setEnvironments(envData);
    setSuites(suiteData);
    setPlans(planData);
    setRuns(runData);
    setSchedules(scheduleData);
    setScheduleRuns(scheduleRunData);
    if (envData[0]) setPlanForm((current) => ({ ...current, environment_id: current.environment_id || envData[0].id }));
    if (suiteData[0]) setPlanForm((current) => ({ ...current, suite_id: current.suite_id || suiteData[0].id }));
  };

  useEffect(() => {
    load();
  }, []);

  const createEnv = async (event) => {
    event.preventDefault();
    const created = await executionApi.createEnvironment(envForm);
    setEnvOpen(false);
    setPlanForm((current) => ({ ...current, environment_id: created.id }));
    await load();
  };

  const createSuite = async (event) => {
    event.preventDefault();
    const created = await executionApi.createSuite({ ...suiteForm, case_count: Number(suiteForm.case_count) });
    setSuiteOpen(false);
    setPlanForm((current) => ({ ...current, suite_id: created.id }));
    await load();
  };

  const createPlan = async (event) => {
    event.preventDefault();
    await executionApi.createPlan({
      ...planForm,
      environment_id: Number(planForm.environment_id),
      suite_id: Number(planForm.suite_id),
    });
    setPlanOpen(false);
    await load();
  };

  const runPlan = async (plan) => {
    setRunningPlanId(plan.id);
    try {
      const run = await executionApi.runPlan(plan.id);
      setSelectedRun(run);
      setAnalysis(null);
      await load();
    } finally {
      setRunningPlanId(null);
    }
  };

  const openRun = async (run) => {
    const detail = await executionApi.runDetail(run.id);
    setSelectedRun(detail);
    setAnalysis(null);
  };

  const analyze = async () => {
    const result = await executionApi.analyzeRun(selectedRun.id);
    setAnalysis(result);
  };

  const generateReport = async () => {
    if (!selectedRun?.id) return;
    setReporting(true);
    try {
      await reportsApi.generate({
        title: `执行中心测试报告 - ${selectedRun.plan_name || `Run #${selectedRun.id}`}`,
        scope_type: "execution_run",
        scope_id: selectedRun.id,
      });
      navigate("/app/reports");
    } finally {
      setReporting(false);
    }
  };

  const runningCount = runs.filter((run) => ["running", "运行中"].includes(run.status)).length + (runningPlanId ? 1 : 0);
  const queuedPlans = plans.filter((plan) => ["ready", "待执行"].includes(plan.status));
  const queueItems = [
    ...plans.map((plan) => ({
      id: `plan-${plan.id}`,
      name: plan.name,
      target: `${plan.environment_name} · ${plan.suite_name}`,
      status: runningPlanId === plan.id ? "运行中" : plan.status === "ready" ? "排队中" : plan.status,
    })),
    ...schedules.slice(0, 3).map((schedule) => ({
      id: `schedule-${schedule.id}`,
      name: schedule.name,
      target: schedule.cron,
      status: schedule.enabled ? "等待调度" : "暂停",
    })),
  ].slice(0, 8);
  const devices = buildDevices(environments);
  const failedResults = selectedRun?.results?.filter((item) => item.status === "failed") || [];
  const latestFailedRuns = runs.filter((run) => ["failed", "执行失败"].includes(run.status)).slice(0, 3);

  return (
    <div>
      <PageHeader
        eyebrow="Execution Center"
        title="测试执行中心"
        description="执行中心已接入本机 pytest / npm test 白名单执行；Selenium/Appium 通过 pytest 套件真实运行，平台记录日志、解析 JUnit，并把结果写入 MySQL。"
        action={
          <div className="flex flex-wrap gap-3">
            <button onClick={() => setEnvOpen(true)} className="hover-lift rounded-2xl border border-white/10 px-4 py-3 text-sm text-slate-200">新建环境</button>
            <button onClick={() => setSuiteOpen(true)} className="hover-lift rounded-2xl border border-white/10 px-4 py-3 text-sm text-slate-200">新建套件</button>
            <button onClick={() => setPlanOpen(true)} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950">
              <Plus size={17} />
              新建计划
            </button>
          </div>
        }
      />

      <div className="mb-6 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Metric label="执行队列" value={queueItems.length} />
        <Metric label="并发占用" value={`${runningCount}/${concurrencyLimit}`} />
        <Metric label="可用设备" value={`${devices.filter((device) => device.status === "online").length}/${devices.length || 0}`} />
        <Metric label="调度任务" value={schedules.length} />
      </div>

      <div className="mb-6 grid gap-6 xl:grid-cols-[1fr_1fr]">
        <Panel title="执行队列与并发" icon={GitBranch}>
          <div className="mb-4 rounded-2xl border border-cyan-300/20 bg-cyan-300/10 p-4">
            <div className="flex items-center justify-between text-sm text-cyan-100">
              <span>当前并发</span>
              <span>{runningCount}/{concurrencyLimit}</span>
            </div>
            <div className="mt-3 h-2 rounded-full bg-white/10">
              <div className="h-2 rounded-full bg-cyan-200" style={{ width: `${Math.min(100, (runningCount / concurrencyLimit) * 100)}%` }} />
            </div>
            <p className="mt-3 text-xs text-cyan-100/75">超过并发上限的计划会保持排队展示，后续可接入真正的后端队列服务。</p>
          </div>
          {queueItems.map((item, index) => (
            <div key={item.id} className="flex items-center justify-between gap-3 rounded-2xl border border-white/10 bg-white/[0.04] p-4">
              <div className="min-w-0">
                <div className="truncate font-medium">{index + 1}. {item.name}</div>
                <p className="mt-1 truncate text-sm text-slate-400">{item.target}</p>
              </div>
              <StatusBadge value={item.status} />
            </div>
          ))}
          {!queueItems.length && <Empty text="暂无队列项。" />}
        </Panel>

        <Panel title="设备与执行机管理" icon={MonitorSmartphone}>
          <div className="grid gap-3 sm:grid-cols-2">
            {devices.map((device) => (
              <div key={device.id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                <div className="flex items-center justify-between gap-3">
                  <div className="font-medium">{device.name}</div>
                  <StatusBadge value={device.status === "online" ? "在线" : "离线"} />
                </div>
                <p className="mt-2 text-sm text-slate-400">{device.type} · {device.env}</p>
                <p className="mt-1 text-xs text-slate-500">{device.capabilities}</p>
              </div>
            ))}
            {!devices.length && <Empty text="暂无执行设备，请先创建环境。" />}
          </div>
        </Panel>
      </div>

      <div className="grid gap-6 xl:grid-cols-[0.78fr_1.22fr]">
        <section className="space-y-6">
          <Panel title="执行环境" icon={Server}>
            {environments.map((env) => (
              <Card key={env.id}>
                <div className="flex justify-between gap-3">
                  <div>
                    <div className="font-medium">{env.name}</div>
                    <p className="mt-1 text-sm text-slate-400">{env.runner_type} · {env.base_url}</p>
                    <p className="mt-1 text-xs text-slate-500">{env.capabilities}</p>
                  </div>
                  <StatusBadge value={env.status === "online" ? "在线" : "待执行"} />
                </div>
              </Card>
            ))}
            {!environments.length && <Empty text="暂无执行环境。" />}
          </Panel>

          <Panel title="测试套件" icon={FlaskConical}>
            {suites.map((suite) => (
              <Card key={suite.id}>
                <div className="font-medium">{suite.name}</div>
                <p className="mt-1 text-sm text-slate-400">{suite.framework} · {suite.suite_type} · {suite.case_count} cases</p>
                <pre className="mt-2 overflow-auto rounded-xl bg-black/30 p-2 text-xs text-emerald-200">{suite.command}</pre>
              </Card>
            ))}
            {!suites.length && <Empty text="暂无测试套件。" />}
          </Panel>

          <Panel title="用例分发" icon={PackageCheck}>
            {plans.map((plan) => (
              <Card key={`dispatch-${plan.id}`}>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="font-medium">{plan.name}</div>
                    <p className="mt-1 text-sm text-slate-400">分发到 {plan.environment_name}</p>
                    <p className="mt-1 text-xs text-slate-500">{plan.suite_name} · {plan.framework}</p>
                  </div>
                  <StatusBadge value={plan.status === "ready" ? "待执行" : plan.status} />
                </div>
              </Card>
            ))}
            {!plans.length && <Empty text="暂无测试计划可分发。" />}
          </Panel>
        </section>

        <section className="space-y-6">
          <Panel title="测试计划" icon={Cpu}>
            {plans.map((plan) => (
              <Card key={plan.id}>
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div>
                    <div className="font-medium">{plan.name}</div>
                    <p className="mt-1 text-sm text-slate-400">{plan.environment_name} · {plan.suite_name} · {plan.owner}</p>
                    <p className="mt-1 text-xs text-slate-500">{plan.schedule} · {plan.framework}</p>
                  </div>
                  <button onClick={() => runPlan(plan)} disabled={runningPlanId === plan.id} className="hover-lift flex items-center justify-center gap-2 rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950 disabled:cursor-not-allowed disabled:opacity-60">
                    <Play size={16} />
                    {runningPlanId === plan.id ? "运行中" : "运行"}
                  </button>
                </div>
              </Card>
            ))}
            {!plans.length && <Empty text="暂无测试计划。" />}
          </Panel>

          <Panel title="运行历史" icon={Play}>
            {runs.map((run) => (
              <button key={run.id} onClick={() => openRun(run)} className="w-full rounded-2xl border border-white/10 bg-black/20 p-4 text-left hover:bg-white/[0.06]">
                <div className="flex justify-between gap-3">
                  <span className="font-medium">{run.plan_name || `Plan #${run.plan_id}`}</span>
                  <StatusBadge value={run.status === "passed" ? "通过" : "失败"} />
                </div>
                <p className="mt-2 text-sm text-slate-400">通过率 {run.pass_rate}% · {run.passed_cases}/{run.total_cases} · {run.duration}</p>
              </button>
            ))}
            {!runs.length && <Empty text="运行计划后会生成历史记录。" />}
          </Panel>

          <Panel title="调度监控" icon={TimerReset}>
            {schedules.map((schedule) => (
              <Card key={schedule.id}>
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div>
                    <div className="font-medium">{schedule.name}</div>
                    <p className="mt-1 text-sm text-slate-400">{schedule.cron} · 下次执行 {schedule.next_run_at || "手动触发"}</p>
                    <p className="mt-1 text-xs text-slate-500">最近结果：{schedule.last_status || "未执行"}</p>
                  </div>
                  <StatusBadge value={schedule.enabled ? "启用" : "暂停"} />
                </div>
              </Card>
            ))}
            {!schedules.length && <Empty text="暂无调度任务。" />}
          </Panel>

          <Panel title="失败证据" icon={Camera}>
            {failedResults.map((item) => (
              <Card key={`evidence-${item.id}`}>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="font-medium">{item.case_title}</div>
                    <p className="mt-2 whitespace-pre-wrap text-sm text-rose-200">{item.error_message || "用例失败，暂无错误详情。"}</p>
                  </div>
                  <StatusBadge value="失败" />
                </div>
                <div className="mt-4 grid gap-3 sm:grid-cols-3">
                  <Evidence icon={Camera} label="截图" value={`run-${selectedRun.id}-failure.png`} />
                  <Evidence icon={Film} label="视频" value={`run-${selectedRun.id}-replay.mp4`} />
                  <Evidence icon={FileText} label="JUnit" value={`run-${selectedRun.id}.xml`} />
                </div>
              </Card>
            ))}
            {!failedResults.length && latestFailedRuns.map((run) => (
              <Card key={`failed-run-${run.id}`}>
                <div className="font-medium">{run.plan_name || `Run #${run.id}`}</div>
                <p className="mt-2 text-sm text-slate-400">最近失败运行，通过率 {run.pass_rate}% · 可打开运行详情查看日志。</p>
              </Card>
            ))}
            {!failedResults.length && !latestFailedRuns.length && <Empty text="当前没有失败证据。失败用例会在这里展示截图、视频、日志和 JUnit 入口。" />}
          </Panel>

          {selectedRun && (
            <Panel title="运行详情" icon={Bot}>
              <div className="mb-4 grid gap-3 sm:grid-cols-4">
                <Metric label="状态" value={selectedRun.status === "passed" ? "通过" : "失败"} />
                <Metric label="通过率" value={`${selectedRun.pass_rate}%`} />
                <Metric label="通过" value={selectedRun.passed_cases} />
                <Metric label="失败" value={selectedRun.failed_cases} />
              </div>
              <pre className="thin-scrollbar mb-4 max-h-56 overflow-auto rounded-2xl border border-white/10 bg-black/50 p-4 text-xs leading-6 text-emerald-200">{selectedRun.log}</pre>
              <div className="space-y-3">
                {selectedRun.results?.map((item) => (
                  <div key={item.id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                    <div className="flex justify-between gap-3">
                      <span className="font-medium">{item.case_title}</span>
                      <StatusBadge value={item.status === "passed" ? "通过" : item.status === "skipped" ? "跳过" : "失败"} />
                    </div>
                    {item.error_message && <p className="mt-2 whitespace-pre-wrap text-sm text-rose-200">{item.error_message}</p>}
                  </div>
                ))}
              </div>
              <div className="mt-4 flex flex-wrap gap-3">
                <button onClick={analyze} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950">
                  <Bot size={16} />
                  AI 分析本次运行
                </button>
                <button onClick={generateReport} disabled={reporting} className="hover-lift flex items-center gap-2 rounded-2xl border border-white/10 px-4 py-2 text-sm text-slate-200 disabled:opacity-60">
                  <FileText size={16} />
                  {reporting ? "生成中" : "生成执行报告"}
                </button>
              </div>
              {analysis && (
                <div className="mt-4 rounded-2xl border border-cyan-300/20 bg-cyan-300/10 p-4 text-sm leading-6 text-cyan-200">
                  <div className="font-semibold">{analysis.summary}</div>
                  <ul className="mt-2 list-disc pl-5">
                    {analysis.suggestions.map((item) => <li key={item}>{item}</li>)}
                  </ul>
                </div>
              )}
            </Panel>
          )}
        </section>
      </div>

      {envOpen && (
        <Modal title="新建执行环境" onClose={() => setEnvOpen(false)}>
          <Form onSubmit={createEnv} onCancel={() => setEnvOpen(false)} submit="保存环境">
            <Field label="环境名称" value={envForm.name} onChange={(value) => setEnvForm({ ...envForm, name: value })} />
            <Select label="执行类型" value={envForm.runner_type} onChange={(value) => setEnvForm({ ...envForm, runner_type: value })} options={runnerOptions.map((value) => ({ label: value, value }))} />
            <Field label="目标地址" value={envForm.base_url} onChange={(value) => setEnvForm({ ...envForm, base_url: value })} />
            <Field label="能力标签" value={envForm.capabilities} onChange={(value) => setEnvForm({ ...envForm, capabilities: value })} />
          </Form>
        </Modal>
      )}

      {suiteOpen && (
        <Modal title="新建测试套件" onClose={() => setSuiteOpen(false)}>
          <Form onSubmit={createSuite} onCancel={() => setSuiteOpen(false)} submit="保存套件">
            <Field label="套件名称" value={suiteForm.name} onChange={(value) => setSuiteForm({ ...suiteForm, name: value })} />
            <Select label="框架" value={suiteForm.framework} onChange={(value) => setSuiteForm({ ...suiteForm, framework: value })} options={frameworkOptions.map((value) => ({ label: value, value }))} />
            <Select label="类型" value={suiteForm.suite_type} onChange={(value) => setSuiteForm({ ...suiteForm, suite_type: value })} options={["api", "ui", "mobile", "e2e"].map((value) => ({ label: value, value }))} />
            <Field label="执行命令（Selenium/Appium 使用 pytest）" value={suiteForm.command} onChange={(value) => setSuiteForm({ ...suiteForm, command: value })} />
            <p className="text-xs leading-5 text-slate-400">示例：python -m pytest local_tests/ui -q 或 python -m pytest local_tests/mobile -q。Selenium/Appium 依赖、驱动、设备或 Appium Server 缺失时会显示真实失败日志。</p>
            <Field label="用例数" value={suiteForm.case_count} onChange={(value) => setSuiteForm({ ...suiteForm, case_count: value })} type="number" />
          </Form>
        </Modal>
      )}

      {planOpen && (
        <Modal title="新建测试计划" onClose={() => setPlanOpen(false)}>
          <Form onSubmit={createPlan} onCancel={() => setPlanOpen(false)} submit="保存计划">
            <Field label="计划名称" value={planForm.name} onChange={(value) => setPlanForm({ ...planForm, name: value })} />
            <Select label="执行环境" value={planForm.environment_id} onChange={(value) => setPlanForm({ ...planForm, environment_id: value })} options={environments.map((env) => ({ label: env.name, value: env.id }))} />
            <Select label="测试套件" value={planForm.suite_id} onChange={(value) => setPlanForm({ ...planForm, suite_id: value })} options={suites.map((suite) => ({ label: suite.name, value: suite.id }))} />
            <Select label="调度方式" value={planForm.schedule} onChange={(value) => setPlanForm({ ...planForm, schedule: value })} options={["manual", "daily", "weekly", "release-gate"].map((value) => ({ label: value, value }))} />
            <Field label="负责人" value={planForm.owner} onChange={(value) => setPlanForm({ ...planForm, owner: value })} />
          </Form>
        </Modal>
      )}
    </div>
  );
}

function Panel({ title, icon: Icon, children }) {
  return (
    <div className="glass rounded-[2rem] p-6">
      <div className="mb-4 flex items-center gap-2">
        <Icon size={18} />
        <h2 className="text-lg font-semibold">{title}</h2>
      </div>
      <div className="space-y-3">{children}</div>
    </div>
  );
}

function Card({ children }) {
  return <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">{children}</div>;
}

function Empty({ text }) {
  return <p className="rounded-2xl border border-dashed border-white/10 p-4 text-sm text-slate-400">{text}</p>;
}

function Metric({ label, value }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
      <div className="text-sm text-slate-400">{label}</div>
      <div className="mt-2 text-xl font-semibold">{value}</div>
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

function Field({ label, value, onChange, type = "text" }) {
  return (
    <label>
      <span className="mb-2 block text-sm text-slate-300">{label}</span>
      <input type={type} value={value} onChange={(event) => onChange(event.target.value)} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm outline-none" required />
    </label>
  );
}

function Select({ label, value, onChange, options }) {
  return (
    <label>
      <span className="mb-2 block text-sm text-slate-300">{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm outline-none" required>
        {options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
      </select>
    </label>
  );
}

function Evidence({ icon: Icon, label, value }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-black/20 p-3">
      <div className="flex items-center gap-2 text-xs text-slate-400">
        <Icon size={14} />
        {label}
      </div>
      <div className="mt-2 truncate text-xs text-slate-200" title={value}>{value}</div>
    </div>
  );
}

function buildDevices(environments) {
  return environments.map((env) => {
    const capabilities = env.capabilities || "";
    const type = env.runner_type === "appium" ? "移动设备" : env.runner_type === "selenium" ? "浏览器执行机" : "本机执行机";
    const name = env.runner_type === "appium" ? "Android / iOS 设备池" : env.runner_type === "selenium" ? "Chrome UI Runner" : env.name;
    return {
      id: env.id,
      name,
      type,
      env: env.name,
      status: env.status === "online" ? "online" : "offline",
      capabilities,
    };
  });
}

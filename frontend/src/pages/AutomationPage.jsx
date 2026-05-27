import { useEffect, useState } from "react";
import { AlertTriangle, CalendarClock, FileText, History, Pause, Play, Plus, RotateCcw, Square, TerminalSquare, Trash2 } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { automationApi, reportsApi } from "../api/client";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const emptyTask = {
  name: "本机自动化冒烟",
  target: "python -m pytest local_tests -q",
  status: "待执行",
  pass_rate: 0,
  duration: "-",
  last_run: "未执行",
  logs: "[READY] 等待本机执行",
};

const emptySchedule = {
  task_id: "",
  name: "每日自动化冒烟",
  mode: "daily",
  interval_minutes: 1440,
  weekday: 0,
  run_time: "09:00",
  enabled: true,
  retry_limit: 1,
  retry_delay_minutes: 5,
};

const commandLabels = {
  pytest: "Pytest",
  npm: "NPM Test",
  unsupported: "不支持",
};

function isSupportedTask(task) {
  return task?.command_supported !== false;
}

function displayStatus(task) {
  return task?.display_status ?? task?.status ?? "-";
}

function displayPassRate(task) {
  return task?.display_pass_rate ?? task?.pass_rate ?? null;
}

function displayDuration(task) {
  return task?.display_duration ?? task?.duration ?? "-";
}

function displayLastRun(task) {
  return task?.display_last_run ?? task?.last_run ?? "-";
}

function displayLogs(task) {
  return task?.display_logs ?? task?.logs ?? "";
}

export default function AutomationPage() {
  const navigate = useNavigate();
  const [tasks, setTasks] = useState([]);
  const [runs, setRuns] = useState([]);
  const [schedules, setSchedules] = useState([]);
  const [scheduleRuns, setScheduleRuns] = useState([]);
  const [selected, setSelected] = useState(null);
  const [creating, setCreating] = useState(false);
  const [creatingSchedule, setCreatingSchedule] = useState(false);
  const [runningId, setRunningId] = useState(null);
  const [reportingId, setReportingId] = useState(null);
  const [error, setError] = useState("");
  const [form, setForm] = useState(emptyTask);
  const [scheduleForm, setScheduleForm] = useState(emptySchedule);

  const load = async () => {
    const [taskData, runData, scheduleData, scheduleRunData] = await Promise.all([
      automationApi.tasks(),
      automationApi.runs(),
      automationApi.schedules(),
      automationApi.scheduleRuns(),
    ]);
    setTasks(taskData);
    setRuns(runData);
    setSchedules(scheduleData);
    setScheduleRuns(scheduleRunData);
    setSelected((current) => taskData.find((task) => task.id === current?.id) || taskData[0] || null);
    setScheduleForm((current) => ({ ...current, task_id: current.task_id || taskData.find(isSupportedTask)?.id || "" }));
  };

  useEffect(() => {
    load();
  }, []);

  const run = async (task) => {
    if (!isSupportedTask(task)) return;
    setError("");
    setRunningId(task.id);
    try {
      const result = await automationApi.run(task.id);
      setSelected(result);
      await load();
    } catch (err) {
      setError(err?.response?.data?.detail || "任务运行失败，请检查命令是否在白名单内。");
    } finally {
      setRunningId(null);
    }
  };

  const create = async (event) => {
    event.preventDefault();
    setError("");
    try {
      const created = await automationApi.create(form);
      setCreating(false);
      setForm(emptyTask);
      await load();
      setSelected(created);
    } catch (err) {
      setError(err?.response?.data?.detail || "任务创建失败，请使用 pytest 或 npm test 命令。");
    }
  };

  const createSchedule = async (event) => {
    event.preventDefault();
    setError("");
    try {
      await automationApi.createSchedule({ ...scheduleForm, task_id: Number(scheduleForm.task_id) });
      setCreatingSchedule(false);
      setScheduleForm({ ...emptySchedule, task_id: tasks.find(isSupportedTask)?.id || "" });
      await load();
    } catch (err) {
      setError(err?.response?.data?.detail || "调度创建失败，请选择可执行任务。");
    }
  };

  const toggleSchedule = async (schedule) => {
    if (schedule.enabled) await automationApi.pauseSchedule(schedule.id);
    else await automationApi.resumeSchedule(schedule.id);
    await load();
  };

  const runScheduleNow = async (schedule) => {
    setRunningId(`schedule-${schedule.id}`);
    try {
      await automationApi.runScheduleNow(schedule.id);
      await load();
    } finally {
      setRunningId(null);
    }
  };

  const cancelLatestRun = async () => {
    const running = runs.find((item) => item.status === "运行中" || item.status === "running");
    if (!running) return;
    await automationApi.cancelRun(running.id);
    await load();
  };

  const generateRunReport = async (runItem) => {
    if (!runItem?.id) return;
    setReportingId(runItem.id);
    try {
      await reportsApi.generate({
        title: `自动化执行报告 - ${runItem.task_name || runItem.schedule_name || `Run #${runItem.id}`}`,
        scope_type: "automation_run",
        scope_id: runItem.id,
      });
      navigate("/app/reports");
    } finally {
      setReportingId(null);
    }
  };

  return (
    <div>
      {error && (
        <div className="mb-4 flex gap-3 rounded-2xl border border-rose-300/20 bg-rose-300/10 p-4 text-sm text-rose-100">
          <AlertTriangle className="mt-0.5 shrink-0" size={18} />
          <span>{error}</span>
        </div>
      )}
      <PageHeader
        eyebrow="Local Automation"
        title="本机自动化执行"
        description="在你的电脑上真实调用白名单自动化命令，支持 pytest / npm test，以及由 pytest 承载的 Selenium/Appium 套件；运行结果会写入报告链路。"
        action={
          <div className="flex flex-wrap gap-2">
            <button onClick={() => setCreatingSchedule(true)} className="hover-lift flex items-center gap-2 rounded-2xl border border-white/10 px-4 py-3 text-sm font-medium text-slate-200">
              <CalendarClock size={17} />
              新建调度
            </button>
            <button onClick={() => setCreating(true)} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950">
              <Plus size={17} />
              新建任务
            </button>
          </div>
        }
      />

      <div className="grid min-w-0 gap-6 xl:grid-cols-[minmax(360px,0.8fr)_minmax(0,1.2fr)]">
        <section className="min-w-0 space-y-4">
          {tasks.map((task) => (
            <button key={task.id} onClick={() => setSelected(task)} className={`glass w-full min-w-0 rounded-[1.25rem] p-4 text-left transition ${selected?.id === task.id ? "border-white/30" : "hover:border-white/20"}`}>
              <div className="flex min-w-0 items-start justify-between gap-4">
                <div className="min-w-0 flex-1">
                  <div className="flex min-w-0 flex-wrap items-center gap-2">
                    <h2 className="min-w-0 truncate font-semibold">{task.name}</h2>
                    <span className={`shrink-0 rounded-full border px-2.5 py-1 text-xs ${isSupportedTask(task) ? "border-emerald-300/25 bg-emerald-300/10 text-emerald-200" : "border-amber-300/25 bg-amber-300/10 text-amber-200"}`}>
                      {commandLabels[task.command_kind] || commandLabels.unsupported}
                    </span>
                  </div>
                  <p className="mt-2 overflow-hidden text-ellipsis whitespace-nowrap rounded-xl bg-black/25 px-3 py-2 font-mono text-xs text-slate-400">{task.target}</p>
                  {!isSupportedTask(task) && <p className="mt-2 text-xs text-amber-200">历史任务命令已不在白名单内，请改为 pytest 或 npm test。</p>}
                </div>
                <StatusBadge value={displayStatus(task)} />
              </div>
              <div className="mt-5 h-2 rounded-full bg-white/10">
                <div className="h-2 rounded-full bg-gradient-to-r from-cyan-300 to-emerald-300" style={{ width: `${displayPassRate(task) || 0}%` }} />
              </div>
              <div className="mt-3 flex justify-between text-sm text-slate-400">
                <span>{displayPassRate(task) === null ? "通过率 -" : `通过率 ${displayPassRate(task)}%`}</span>
                <span>{displayDuration(task)}</span>
              </div>
            </button>
          ))}
          {!tasks.length && <p className="glass rounded-[1.5rem] p-5 text-sm text-slate-400">还没有自动化任务，先创建一个本机 pytest 或 npm 冒烟任务。</p>}
        </section>

        <section className="min-w-0 space-y-6">
          <div className="glass min-w-0 rounded-[2rem] p-6">
            {selected ? (
              <>
                <div className="mb-5 flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-2 text-slate-400">
                      <TerminalSquare size={18} />
                      真实执行日志
                    </div>
                    <h2 className="mt-2 text-2xl font-semibold">{selected.name}</h2>
                    <p className="mt-2 max-w-full overflow-hidden text-ellipsis whitespace-nowrap rounded-xl bg-black/25 px-3 py-2 font-mono text-xs text-slate-400">{selected.target}</p>
                  </div>
                  <div className="flex gap-2">
                    <button onClick={() => run(selected)} disabled={runningId === selected.id || !isSupportedTask(selected)} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950 disabled:cursor-not-allowed disabled:opacity-60" title={isSupportedTask(selected) ? "运行任务" : "该命令不在白名单内"}>
                      <Play size={16} />
                      {runningId === selected.id ? "运行中" : "运行"}
                    </button>
                    <button onClick={cancelLatestRun} className="hover-lift flex items-center gap-2 rounded-2xl border border-white/10 px-4 py-2 text-sm text-slate-200">
                      <Square size={16} />
                      取消
                    </button>
                  </div>
                </div>
                {!isSupportedTask(selected) && (
                  <div className="mb-5 flex gap-3 rounded-2xl border border-amber-300/20 bg-amber-300/10 p-4 text-sm text-amber-100">
                    <AlertTriangle className="mt-0.5 shrink-0" size={18} />
                    <div>
                      <div className="font-medium">这个历史任务暂不能执行</div>
                      <p className="mt-1 text-amber-100/80">当前本机自动化允许 pytest、npm test，以及 pytest 承载的 Selenium/Appium 套件。请新建任务，或把命令改为 `python -m pytest ...`、`pytest ...`、`npm test`、`npm run test`。</p>
                    </div>
                  </div>
                )}
                <div className="grid gap-3 sm:grid-cols-3">
                  <Metric label="状态" value={displayStatus(selected)} />
                  <Metric label="通过率" value={displayPassRate(selected) === null ? "-" : `${displayPassRate(selected)}%`} />
                  <Metric label="最近执行" value={displayLastRun(selected)} />
                </div>
                <pre className="thin-scrollbar mt-5 max-h-[420px] max-w-full overflow-auto whitespace-pre-wrap break-words rounded-3xl border border-white/10 bg-black/50 p-5 text-sm leading-7 text-emerald-200">{displayLogs(selected)}</pre>
              </>
            ) : (
              <p className="text-sm text-slate-400">选择或创建一个任务后，可以在这里发起本机执行。</p>
            )}
          </div>

          <Panel title="调度任务" icon={CalendarClock}>
            {schedules.map((schedule) => (
              <div key={schedule.id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h3 className="font-medium">{schedule.name}</h3>
                    <p className="mt-1 text-sm text-slate-400">{schedule.cron} · 下次执行 {schedule.next_run_at || "手动触发"}</p>
                    <p className="mt-1 text-sm text-slate-500">最近结果：{schedule.last_status}</p>
                  </div>
                  <div className="flex gap-2">
                    <IconButton title="立即运行" onClick={() => runScheduleNow(schedule)} icon={RotateCcw} />
                    <IconButton title={schedule.enabled ? "暂停" : "恢复"} onClick={() => toggleSchedule(schedule)} icon={schedule.enabled ? Pause : Play} />
                    <IconButton title="删除" onClick={async () => { await automationApi.deleteSchedule(schedule.id); await load(); }} icon={Trash2} />
                  </div>
                </div>
              </div>
            ))}
            {!schedules.length && <p className="text-sm text-slate-400">暂无调度任务。</p>}
          </Panel>

          <Panel title="运行历史" icon={History}>
            {[...runs.slice(0, 5), ...scheduleRuns.slice(0, 3)].map((runItem, index) => (
              <div key={`${runItem.id}-${index}`} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="font-medium">{runItem.task_name || runItem.schedule_name}</div>
                    <p className="mt-2 text-sm text-slate-400">{runItem.status} · 通过率 {runItem.pass_rate ?? "-"}% · {runItem.duration || `第 ${runItem.attempt || 1} 次`}</p>
                    <p className="mt-1 text-xs text-slate-500">{runItem.created_at || runItem.started_at}</p>
                  </div>
                  <button onClick={() => generateRunReport(runItem)} disabled={reportingId === runItem.id} className="hover-lift flex items-center gap-2 rounded-2xl border border-white/10 px-3 py-2 text-sm text-slate-200 disabled:opacity-60">
                    <FileText size={15} />
                    {reportingId === runItem.id ? "生成中" : "生成报告"}
                  </button>
                </div>
              </div>
            ))}
            {!runs.length && !scheduleRuns.length && <p className="text-sm text-slate-400">运行任务后会自动生成历史记录。</p>}
          </Panel>
        </section>
      </div>

      {creating && (
        <Modal title="新建本机自动化任务" onClose={() => setCreating(false)}>
          <form onSubmit={create} className="space-y-4">
            <Field label="任务名称" value={form.name} onChange={(value) => setForm({ ...form, name: value })} />
            <Field label="执行命令（pytest / npm test / Selenium-Appium pytest）" value={form.target} onChange={(value) => setForm({ ...form, target: value })} />
            <div className="flex justify-end gap-3">
              <button type="button" onClick={() => setCreating(false)} className="rounded-2xl border border-white/10 px-4 py-2 text-sm text-slate-300">取消</button>
              <button className="rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950">保存任务</button>
            </div>
          </form>
        </Modal>
      )}

      {creatingSchedule && (
        <Modal title="新建调度任务" onClose={() => setCreatingSchedule(false)}>
          <form onSubmit={createSchedule} className="space-y-4">
            <Field label="调度名称" value={scheduleForm.name} onChange={(value) => setScheduleForm({ ...scheduleForm, name: value })} />
            <label>
              <span className="mb-2 block text-sm text-slate-300">自动化任务</span>
              <select value={scheduleForm.task_id} onChange={(event) => setScheduleForm({ ...scheduleForm, task_id: event.target.value })} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm outline-none">
                {tasks.map((task) => <option key={task.id} value={task.id} disabled={!isSupportedTask(task)}>{task.name}{isSupportedTask(task) ? "" : "（命令不支持）"}</option>)}
              </select>
            </label>
            <label>
              <span className="mb-2 block text-sm text-slate-300">调度模式</span>
              <select value={scheduleForm.mode} onChange={(event) => setScheduleForm({ ...scheduleForm, mode: event.target.value })} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm outline-none">
                <option value="manual">手动执行</option>
                <option value="daily">每日执行</option>
                <option value="weekly">每周执行</option>
                <option value="interval">间隔执行</option>
              </select>
            </label>
            <Field label="执行时间 HH:MM" value={scheduleForm.run_time} onChange={(value) => setScheduleForm({ ...scheduleForm, run_time: value })} />
            <Field label="失败重试次数" type="number" value={scheduleForm.retry_limit} onChange={(value) => setScheduleForm({ ...scheduleForm, retry_limit: Number(value) })} />
            <div className="flex justify-end gap-3">
              <button type="button" onClick={() => setCreatingSchedule(false)} className="rounded-2xl border border-white/10 px-4 py-2 text-sm text-slate-300">取消</button>
              <button className="rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950">保存调度</button>
            </div>
          </form>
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

function Metric({ label, value }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
      <div className="text-sm text-slate-400">{label}</div>
      <div className="mt-2 text-xl font-semibold">{value}</div>
    </div>
  );
}

function IconButton({ title, onClick, icon: Icon }) {
  return (
    <button onClick={onClick} className="rounded-xl border border-white/10 p-2 text-slate-200 hover:bg-white/10" title={title}>
      <Icon size={16} />
    </button>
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

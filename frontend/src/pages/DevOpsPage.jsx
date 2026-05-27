import { useEffect, useState } from "react";
import { Bot, GitBranch, Play, Plus, ServerCog, ShieldAlert } from "lucide-react";
import { devopsApi } from "../api/client";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const repoDefault = {
  provider: "gitlab",
  name: "payment-service",
  repo_url: "https://gitlab.example.com/qa/payment-service",
  default_branch: "main",
  token: "mock-token",
};

const pipelineDefault = {
  repository_id: "",
  name: "Nightly Regression",
  provider: "jenkins",
  trigger_type: "manual",
  config_ref: "nightly-regression",
};

export default function DevOpsPage() {
  const [repositories, setRepositories] = useState([]);
  const [pipelines, setPipelines] = useState([]);
  const [builds, setBuilds] = useState([]);
  const [result, setResult] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [repoOpen, setRepoOpen] = useState(false);
  const [pipelineOpen, setPipelineOpen] = useState(false);
  const [repoForm, setRepoForm] = useState(repoDefault);
  const [pipelineForm, setPipelineForm] = useState(pipelineDefault);

  const load = async () => {
    const [repoData, pipelineData, buildData] = await Promise.all([
      devopsApi.repositories(),
      devopsApi.pipelines(),
      devopsApi.builds(),
    ]);
    setRepositories(repoData);
    setPipelines(pipelineData);
    setBuilds(buildData);
    if (repoData[0]) setPipelineForm((current) => ({ ...current, repository_id: current.repository_id || repoData[0].id }));
  };

  useEffect(() => {
    load();
  }, []);

  const createRepository = async (event) => {
    event.preventDefault();
    const created = await devopsApi.createRepository(repoForm);
    setRepoOpen(false);
    setRepoForm(repoDefault);
    setPipelineForm((current) => ({ ...current, repository_id: created.id }));
    await load();
  };

  const createPipeline = async (event) => {
    event.preventDefault();
    await devopsApi.createPipeline({ ...pipelineForm, repository_id: Number(pipelineForm.repository_id) });
    setPipelineOpen(false);
    await load();
  };

  const testRepo = async (repo) => {
    const response = await devopsApi.testRepository(repo.id);
    setResult(`${repo.name} ${response.status} · ${response.default_branch}`);
  };

  const trigger = async (pipeline) => {
    try {
      const build = await devopsApi.triggerPipeline(pipeline.id);
      setResult(`${pipeline.name} 构建完成：${build.status}，通过率 ${build.pass_rate}%`);
      await load();
    } catch (err) {
      setResult(err?.response?.data?.detail || `${pipeline.name} 触发失败，请检查流水线配置。`);
    }
  };

  const analyze = async (build) => {
    const response = await devopsApi.analyzeBuildLog(build.id);
    setAnalysis(response);
  };

  return (
    <div>
      <PageHeader
        eyebrow="Code & CI/CD"
        title="代码仓库与 CI/CD"
        description="连接 GitHub/GitLab 仓库和 CI/CD 流水线。Jenkins 在本机未配置时会明确提示，不再生成随机构建结果。"
        action={
          <div className="flex flex-wrap gap-3">
            <button onClick={() => setPipelineOpen(true)} className="hover-lift flex items-center gap-2 rounded-2xl border border-white/10 px-4 py-3 text-sm text-slate-200">
              <ServerCog size={17} />
              新建流水线
            </button>
            <button onClick={() => setRepoOpen(true)} className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950">
              <Plus size={17} />
              新建仓库
            </button>
          </div>
        }
      />

      {result && <div className="mb-6 rounded-2xl border border-emerald-300/20 bg-emerald-300/10 p-4 text-sm text-emerald-200">{result}</div>}

      <div className="grid gap-6 xl:grid-cols-[0.78fr_1.22fr]">
        <section className="space-y-6">
          <div className="glass rounded-[2rem] p-6">
            <div className="mb-4 flex items-center gap-2">
              <GitBranch size={18} />
              <h2 className="text-lg font-semibold">代码仓库</h2>
            </div>
            <div className="space-y-3">
              {repositories.map((repo) => (
                <div key={repo.id} className="hover-lift rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="font-medium">{repo.name}</div>
                      <p className="mt-1 text-sm text-slate-400">{repo.provider} · {repo.default_branch}</p>
                      <p className="mt-1 truncate text-xs text-slate-500">{repo.repo_url}</p>
                    </div>
                    <button onClick={() => testRepo(repo)} className="rounded-xl border border-white/10 px-3 py-2 text-xs text-slate-300 hover:bg-white/10">
                      测试
                    </button>
                  </div>
                </div>
              ))}
              {!repositories.length && <p className="text-sm text-slate-400">还没有仓库连接。</p>}
            </div>
          </div>

          <div className="glass rounded-[2rem] p-6">
            <h2 className="mb-4 text-lg font-semibold">流水线</h2>
            <div className="space-y-3">
              {pipelines.map((pipeline) => (
                <div key={pipeline.id} className="rounded-2xl border border-white/10 bg-black/20 p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="font-medium">{pipeline.name}</div>
                      <p className="mt-1 text-sm text-slate-400">{pipeline.provider} · {pipeline.config_ref}</p>
                    </div>
                    <button onClick={() => trigger(pipeline)} className="hover-lift rounded-xl bg-white p-2 text-slate-950" title="触发构建">
                      <Play size={16} />
                    </button>
                  </div>
                </div>
              ))}
              {!pipelines.length && <p className="text-sm text-slate-400">还没有流水线，先新建仓库再创建流水线。</p>}
            </div>
          </div>
        </section>

        <section className="space-y-6">
          <div className="glass rounded-[2rem] p-6">
            <h2 className="mb-4 text-lg font-semibold">构建历史</h2>
            <div className="space-y-3">
              {builds.map((build) => (
                <div key={build.id} className="rounded-2xl border border-white/10 bg-black/20 p-4">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-medium">#{build.build_number} {build.pipeline_name || `Pipeline ${build.pipeline_id}`}</span>
                        <StatusBadge value={build.status === "success" ? "通过" : build.status === "failed" ? "高风险" : "进行中"} />
                      </div>
                      <p className="mt-2 text-sm text-slate-400">{build.branch} · {build.commit_sha} · {build.duration} · 通过率 {build.pass_rate}%</p>
                      <pre className="thin-scrollbar mt-3 max-h-32 overflow-auto rounded-2xl border border-white/10 bg-black/40 p-3 text-xs leading-5 text-emerald-200">{build.log}</pre>
                    </div>
                    <button onClick={() => analyze(build)} className="hover-lift flex items-center justify-center gap-2 rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950">
                      <Bot size={16} />
                      AI 分析
                    </button>
                  </div>
                </div>
              ))}
              {!builds.length && <p className="text-sm text-slate-400">触发流水线后会生成构建历史。</p>}
            </div>
          </div>

          {analysis && (
            <div className="glass rounded-[2rem] p-6">
              <div className="mb-4 flex items-center gap-2">
                <ShieldAlert size={18} />
                <h2 className="text-lg font-semibold">AI 失败日志分析</h2>
              </div>
              <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                <div className="mb-2"><StatusBadge value={analysis.risk_level === "高" ? "高风险" : "已完成"} /></div>
                <p className="text-sm leading-6 text-slate-300">{analysis.summary}</p>
              </div>
              <div className="mt-4 grid gap-3 sm:grid-cols-2">
                {analysis.suggestions.map((item) => (
                  <div key={item} className="rounded-2xl border border-white/10 bg-black/20 p-4 text-sm text-slate-300">{item}</div>
                ))}
              </div>
            </div>
          )}
        </section>
      </div>

      {repoOpen && (
        <Modal title="新建代码仓库" onClose={() => setRepoOpen(false)}>
          <form onSubmit={createRepository} className="space-y-4">
            <Select label="仓库平台" value={repoForm.provider} onChange={(value) => setRepoForm({ ...repoForm, provider: value })} options={["gitlab", "github", "github-enterprise", "gitee"].map((value) => ({ label: value, value }))} />
            <Field label="仓库名称" value={repoForm.name} onChange={(value) => setRepoForm({ ...repoForm, name: value })} />
            <Field label="仓库地址" value={repoForm.repo_url} onChange={(value) => setRepoForm({ ...repoForm, repo_url: value })} />
            <Field label="默认分支" value={repoForm.default_branch} onChange={(value) => setRepoForm({ ...repoForm, default_branch: value })} />
            <Field label="Token" value={repoForm.token} onChange={(value) => setRepoForm({ ...repoForm, token: value })} />
            <Actions onCancel={() => setRepoOpen(false)} submit="保存仓库" />
          </form>
        </Modal>
      )}

      {pipelineOpen && (
        <Modal title="新建流水线" onClose={() => setPipelineOpen(false)}>
          <form onSubmit={createPipeline} className="space-y-4">
            <Select label="代码仓库" value={pipelineForm.repository_id} onChange={(value) => setPipelineForm({ ...pipelineForm, repository_id: value })} options={repositories.map((repo) => ({ label: repo.name, value: repo.id }))} />
            <Field label="流水线名称" value={pipelineForm.name} onChange={(value) => setPipelineForm({ ...pipelineForm, name: value })} />
            <Select label="CI/CD 平台" value={pipelineForm.provider} onChange={(value) => setPipelineForm({ ...pipelineForm, provider: value })} options={["jenkins", "github-actions", "gitlab-ci"].map((value) => ({ label: value, value }))} />
            <Select label="触发方式" value={pipelineForm.trigger_type} onChange={(value) => setPipelineForm({ ...pipelineForm, trigger_type: value })} options={["manual", "push", "schedule", "pull_request"].map((value) => ({ label: value, value }))} />
            <Field label="配置引用" value={pipelineForm.config_ref} onChange={(value) => setPipelineForm({ ...pipelineForm, config_ref: value })} />
            <Actions onCancel={() => setPipelineOpen(false)} submit="保存流水线" />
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
      <select value={value} onChange={(event) => onChange(event.target.value)} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none" required>
        {options.map((option) => (
          <option key={option.value} value={option.value}>{option.label}</option>
        ))}
      </select>
    </label>
  );
}

function Actions({ onCancel, submit }) {
  return (
    <div className="flex justify-end gap-3">
      <button type="button" onClick={onCancel} className="rounded-2xl border border-white/10 px-4 py-2 text-sm text-slate-300">取消</button>
      <button className="rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950">{submit}</button>
    </div>
  );
}

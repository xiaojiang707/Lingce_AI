import { useEffect, useState } from "react";
import { Layers3, Plus, Rocket } from "lucide-react";
import { enterpriseWorkflowApi } from "../api/client.js";
import Modal from "../components/Modal.jsx";
import PageHeader from "../components/PageHeader.jsx";
import ResourceForm from "../components/ResourceForm.jsx";
import StatusBadge from "../components/StatusBadge.jsx";

const forms = {
  product: {
    title: "新建产品",
    api: enterpriseWorkflowApi.products,
    empty: { name: "", version: "v1.0", owner: "Alex Chen", status: "进行中", description: "" },
    fields: [
      { name: "name", label: "产品名称" },
      { name: "version", label: "当前版本" },
      { name: "owner", label: "负责人" },
      { name: "status", label: "状态", options: ["规划中", "进行中", "测试中", "已发布", "高风险"] },
      { name: "description", label: "产品描述", type: "textarea" },
    ],
  },
  iteration: {
    title: "新建迭代",
    api: enterpriseWorkflowApi.iterations,
    empty: { product_id: 1, name: "", version: "v1.0.0", owner: "Alex Chen", start_date: "2026-05-20", end_date: "2026-06-02", status: "测试中", goal: "" },
    fields: [
      { name: "product_id", label: "产品 ID", type: "number" },
      { name: "name", label: "迭代名称" },
      { name: "version", label: "发布版本" },
      { name: "owner", label: "负责人" },
      { name: "start_date", label: "开始日期" },
      { name: "end_date", label: "结束日期" },
      { name: "status", label: "状态", options: ["规划中", "开发中", "测试中", "发布评审", "已发布"] },
      { name: "goal", label: "迭代目标", type: "textarea" },
    ],
  },
  module: {
    title: "新建模块",
    api: enterpriseWorkflowApi.modules,
    empty: { product_id: 1, name: "", owner: "Mia", status: "活跃", description: "" },
    fields: [
      { name: "product_id", label: "产品 ID", type: "number" },
      { name: "name", label: "模块名称" },
      { name: "owner", label: "负责人" },
      { name: "status", label: "状态", options: ["规划中", "活跃", "高风险", "归档"] },
      { name: "description", label: "模块描述", type: "textarea" },
    ],
  },
};

export default function ProductIterationPage() {
  const [data, setData] = useState({ products: [], iterations: [], modules: [] });
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({});

  const load = async () => {
    const [products, iterations, modules] = await Promise.all([
      enterpriseWorkflowApi.products.list(),
      enterpriseWorkflowApi.iterations.list(),
      enterpriseWorkflowApi.modules.list(),
    ]);
    setData({ products, iterations, modules });
  };

  useEffect(() => {
    load();
  }, []);

  const open = (kind) => {
    setEditing(kind);
    setForm(forms[kind].empty);
  };

  const submit = async (event) => {
    event.preventDefault();
    await forms[editing].api.create(form);
    setEditing(null);
    await load();
  };

  return (
    <div>
      <PageHeader
        eyebrow="Product Delivery"
        title="产品 / 版本 / 迭代"
        description="把 灵测AI 从测试工具升级为内生研发测试平台，统一管理产品、模块、版本目标和当前迭代质量边界。"
        action={
          <div className="flex flex-wrap gap-2">
            <button onClick={() => open("product")} className="rounded-2xl bg-white px-4 py-3 text-sm font-medium text-slate-950">新建产品</button>
            <button onClick={() => open("iteration")} className="rounded-2xl border border-white/10 px-4 py-3 text-sm text-slate-200 hover:bg-white/10">新建迭代</button>
            <button onClick={() => open("module")} className="rounded-2xl border border-white/10 px-4 py-3 text-sm text-slate-200 hover:bg-white/10">新建模块</button>
          </div>
        }
      />

      <div className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
        <section className="glass rounded-[2rem] p-6">
          <div className="mb-5 flex items-center gap-3">
            <Rocket className="text-cyan-300" />
            <h2 className="text-xl font-semibold">产品线</h2>
          </div>
          <div className="space-y-3">
            {data.products.map((product) => (
              <div key={product.id} className="rounded-3xl border border-white/10 bg-white/[0.04] p-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="font-semibold">{product.name}</h3>
                    <p className="mt-1 text-sm text-slate-400">{product.description}</p>
                  </div>
                  <StatusBadge value={product.status} />
                </div>
                <div className="mt-4 flex justify-between text-sm text-slate-400">
                  <span>{product.version}</span>
                  <span>{product.owner}</span>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="glass rounded-[2rem] p-6">
          <div className="mb-5 flex items-center gap-3">
            <Layers3 className="text-violet-300" />
            <h2 className="text-xl font-semibold">当前迭代与模块</h2>
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            {data.iterations.map((iteration) => (
              <div key={iteration.id} className="rounded-3xl border border-white/10 bg-black/20 p-4">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-semibold">{iteration.name}</h3>
                  <StatusBadge value={iteration.status} />
                </div>
                <p className="mt-3 text-sm leading-6 text-slate-400">{iteration.goal}</p>
                <div className="mt-4 text-xs text-slate-500">{iteration.start_date} - {iteration.end_date} · {iteration.version}</div>
              </div>
            ))}
            {data.modules.map((module) => (
              <div key={module.id} className="rounded-3xl border border-white/10 bg-black/20 p-4">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-semibold">{module.name}</h3>
                  <StatusBadge value={module.status} />
                </div>
                <p className="mt-3 text-sm leading-6 text-slate-400">{module.description}</p>
                <div className="mt-4 text-xs text-slate-500">Owner · {module.owner}</div>
              </div>
            ))}
          </div>
        </section>
      </div>

      {editing && (
        <Modal title={forms[editing].title} onClose={() => setEditing(null)}>
          <ResourceForm fields={forms[editing].fields} form={form} setForm={setForm} onSubmit={submit} onCancel={() => setEditing(null)} />
        </Modal>
      )}
    </div>
  );
}

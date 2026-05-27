import { useState } from "react";
import { BrainCircuit, ChevronDown, GitBranch, MessageSquareMore, PlugZap, Smartphone, Workflow } from "lucide-react";
import { Link } from "react-router-dom";
import PageHeader from "../components/PageHeader.jsx";

const groups = [
  {
    title: "外部工作工具",
    icon: Workflow,
    status: "后续真实接入",
    links: [
      { label: "工作工具", path: "/app/work-tools", desc: "Jira、禅道、TAPD、GitLab Issues。当前可本地保存连接和导入模拟事项，真实外部同步后续接入。" },
    ],
  },
  {
    title: "代码与 CI/CD",
    icon: GitBranch,
    status: "Jenkins 未配置不可触发",
    links: [
      { label: "代码与 CI/CD", path: "/app/devops", desc: "GitHub Actions、GitLab CI 保留本地演示链路；Jenkins 需要本机配置后再接入真实触发，未配置时不会生成假构建。" },
    ],
  },
  {
    title: "企业 AI 管理",
    icon: BrainCircuit,
    status: "后续增强",
    links: [
      { label: "企业 AI 中心", path: "/app/enterprise-ai", desc: "Provider、Prompt、调用审计和用量统计。当前管理数据落库，统一真实调用链路后续增强。" },
    ],
  },
  {
    title: "通知与协作",
    icon: MessageSquareMore,
    status: "后续真实发送",
    links: [
      { label: "通知与协作", path: "/app/collaboration", desc: "企业微信、飞书、钉钉、Slack、Teams。当前本地记录消息和审批，真实 webhook 后续接入。" },
    ],
  },
  {
    title: "Web / Mobile 自动化",
    icon: Smartphone,
    status: "已接入 pytest 承载执行",
    links: [
      { label: "Selenium / Appium", path: "/app/execution", desc: "通过本机 pytest 套件承载 Selenium/Appium 用例，执行日志、JUnit 结果和报告回写已接入执行中心。" },
    ],
  },
  {
    title: "二阶段能力总览",
    icon: PlugZap,
    status: "收纳页",
    links: [
      { label: "第二阶段", path: "/app/phase-two", desc: "集中展示模型接入、文件解析、调度和扩展能力。已真实落地部分继续保留，未落地部分后续开发。" },
    ],
  },
];

export default function FutureFeaturesPage() {
  const [open, setOpen] = useState(() => new Set());

  const toggle = (title) => {
    setOpen((current) => {
      const next = new Set(current);
      if (next.has(title)) next.delete(title);
      else next.add(title);
      return next;
    });
  };

  return (
    <div>
      <PageHeader
        eyebrow="Future Backlog"
        title="后续功能"
        description="这些模块先从主工作流里收起，保留入口和说明，等核心已落地功能打磨稳定后再逐个真实接入。"
      />

      <div className="grid gap-4">
        {groups.map((group) => {
          const Icon = group.icon;
          const expanded = open.has(group.title);
          return (
            <section key={group.title} className="glass overflow-hidden rounded-[1.75rem]">
              <button onClick={() => toggle(group.title)} className="flex w-full items-center justify-between gap-4 p-5 text-left">
                <div className="flex items-center gap-4">
                  <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white text-slate-950">
                    <Icon size={20} />
                  </div>
                  <div>
                    <h2 className="font-semibold">{group.title}</h2>
                    <p className="mt-1 text-sm text-slate-400">{group.status}</p>
                  </div>
                </div>
                <ChevronDown className={`text-slate-400 transition ${expanded ? "rotate-180" : ""}`} size={20} />
              </button>

              {expanded && (
                <div className="border-t border-white/10 p-5 pt-4">
                  <div className="grid gap-3 md:grid-cols-2">
                    {group.links.map((item) => (
                      <Link key={item.path} to={item.path} className="hover-lift rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                        <div className="font-medium">{item.label}</div>
                        <p className="mt-2 text-sm leading-6 text-slate-400">{item.desc}</p>
                      </Link>
                    ))}
                  </div>
                </div>
              )}
            </section>
          );
        })}
      </div>
    </div>
  );
}

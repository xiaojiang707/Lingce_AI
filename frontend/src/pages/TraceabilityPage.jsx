import { useEffect, useState } from "react";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { enterpriseWorkflowApi } from "../api/client.js";

export default function TraceabilityPage() {
  const [data, setData] = useState(null);

  useEffect(() => {
    enterpriseWorkflowApi.traceability().then(setData);
  }, []);

  if (!data) return <div className="text-slate-300">Loading traceability...</div>;

  return (
    <div>
      <PageHeader
        eyebrow="Traceability"
        title="需求追踪矩阵"
        description="把需求、用例和缺陷串成发布评审可读的追踪矩阵，帮助测试负责人判断覆盖率、遗留风险和准入条件。"
      />
      <section className="glass overflow-hidden rounded-[2rem]">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[860px] text-left text-sm">
            <thead className="border-b border-white/10 text-slate-400">
              <tr>
                <th className="px-5 py-4 font-medium">需求</th>
                <th className="px-5 py-4 font-medium">优先级</th>
                <th className="px-5 py-4 font-medium">状态</th>
                <th className="px-5 py-4 font-medium">风险</th>
                <th className="px-5 py-4 font-medium">关联用例</th>
                <th className="px-5 py-4 font-medium">关联 Bug</th>
                <th className="px-5 py-4 font-medium">开放 Bug</th>
              </tr>
            </thead>
            <tbody>
              {data.matrix.map((row) => (
                <tr key={row.requirement_id} className="border-b border-white/5 last:border-0">
                  <td className="max-w-sm px-5 py-4 font-medium text-slate-100">{row.requirement_title}</td>
                  <td className="px-5 py-4"><StatusBadge value={row.priority} /></td>
                  <td className="px-5 py-4"><StatusBadge value={row.requirement_status} /></td>
                  <td className="px-5 py-4">
                    <div className="h-2 w-28 rounded-full bg-white/10">
                      <div className="h-2 rounded-full bg-gradient-to-r from-cyan-300 to-rose-300" style={{ width: `${Math.min(row.risk_score, 100)}%` }} />
                    </div>
                    <div className="mt-1 text-xs text-slate-400">{row.risk_score}</div>
                  </td>
                  <td className="px-5 py-4">{row.case_count}</td>
                  <td className="px-5 py-4">{row.bug_count}</td>
                  <td className="px-5 py-4 text-rose-200">{row.open_bug_count || 0}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

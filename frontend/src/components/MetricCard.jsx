const tones = {
  blue: "from-blue-400/20 to-cyan-400/5 text-blue-200",
  emerald: "from-emerald-400/20 to-teal-400/5 text-emerald-200",
  rose: "from-rose-400/20 to-orange-400/5 text-rose-200",
  violet: "from-violet-400/20 to-fuchsia-400/5 text-violet-200",
};

export default function MetricCard({ metric }) {
  return (
    <div className={`glass rounded-[1.75rem] bg-gradient-to-br p-5 ${tones[metric.tone] || tones.blue}`}>
      <div className="text-sm text-slate-400">{metric.label}</div>
      <div className="mt-4 flex items-end justify-between">
        <div className="text-3xl font-semibold text-white">{metric.value}</div>
        <div className="rounded-full bg-white/10 px-3 py-1 text-xs">{metric.trend}</div>
      </div>
    </div>
  );
}


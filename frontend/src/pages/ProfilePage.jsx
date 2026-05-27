import { useEffect, useState } from "react";
import { KeyRound, Save, ShieldCheck, UserCircle } from "lucide-react";
import { authApi, phase2Api } from "../api/client";
import PageHeader from "../components/PageHeader.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useTheme } from "../context/ThemeContext.jsx";

export default function ProfilePage() {
  const { theme, setTheme } = useTheme();
  const { user } = useAuth();
  const [profile, setProfile] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);
  const [passwordForm, setPasswordForm] = useState({ old_password: "", new_password: "" });
  const [message, setMessage] = useState("");

  const load = async () => {
    const [profileData, logs] = await Promise.all([phase2Api.profile(), authApi.auditLogs()]);
    setProfile({ ...profileData, theme, permissions: user?.permissions || [], organization_role: user?.organization_role || "viewer" });
    setAuditLogs(logs);
  };

  useEffect(() => {
    load();
  }, []);

  const update = (key, value) => {
    setProfile((current) => ({ ...current, [key]: value }));
    if (key === "theme") setTheme(value);
  };

  const submit = async (event) => {
    event.preventDefault();
    const updated = await phase2Api.updateProfile(profile);
    setProfile({ ...updated, permissions: profile.permissions, organization_role: profile.organization_role });
    setTheme(updated.theme);
    flash("资料已保存");
  };

  const changePassword = async (event) => {
    event.preventDefault();
    try {
      await authApi.changePassword(passwordForm);
      setPasswordForm({ old_password: "", new_password: "" });
      flash("密码已更新");
      await load();
    } catch (error) {
      flash(error.response?.data?.detail || "密码更新失败");
    }
  };

  const flash = (text) => {
    setMessage(text);
    setTimeout(() => setMessage(""), 2200);
  };

  if (!profile) return <div className="text-slate-300">正在加载个人中心...</div>;

  return (
    <div>
      <PageHeader
        eyebrow="Profile & Security"
        title="个人中心与账号安全"
        description="管理个人资料、主题偏好、组织角色、权限、密码和登录审计记录。"
      />

      <div className="grid gap-6 xl:grid-cols-[0.78fr_0.22fr]">
        <section className="space-y-6">
          <form onSubmit={submit} className="glass rounded-[2rem] p-6">
            <div className="mb-6 flex items-center gap-4">
              <div className="flex h-16 w-16 items-center justify-center rounded-3xl bg-white text-slate-950">
                <UserCircle size={34} />
              </div>
              <div>
                <h2 className="text-2xl font-semibold text-white">{profile.name}</h2>
                <p className="text-sm text-slate-400">{profile.email}</p>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="姓名" value={profile.name} onChange={(value) => update("name", value)} />
              <Field label="职位/身份" value={profile.role} onChange={(value) => update("role", value)} />
              <label>
                <span className="mb-2 block text-sm text-slate-300">时区</span>
                <select value={profile.timezone} onChange={(event) => update("timezone", event.target.value)} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none">
                  <option>Asia/Shanghai</option>
                  <option>UTC</option>
                  <option>America/Los_Angeles</option>
                </select>
              </label>
              <label>
                <span className="mb-2 block text-sm text-slate-300">主题</span>
                <select value={profile.theme} onChange={(event) => update("theme", event.target.value)} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none">
                  <option value="dark">黑夜模式</option>
                  <option value="light">白天模式</option>
                  <option value="system">跟随系统</option>
                </select>
              </label>
              <label className="sm:col-span-2">
                <span className="mb-2 block text-sm text-slate-300">个人简介</span>
                <textarea value={profile.bio} onChange={(event) => update("bio", event.target.value)} rows={5} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none" />
              </label>
            </div>

            <div className="mt-6 flex items-center justify-end gap-3">
              {message && <span className="text-sm text-emerald-300">{message}</span>}
              <button className="hover-lift flex items-center gap-2 rounded-2xl bg-white px-5 py-3 text-sm font-medium text-slate-950">
                <Save size={17} />
                保存资料
              </button>
            </div>
          </form>

          <div className="glass rounded-[2rem] p-6">
            <div className="mb-4 flex items-center gap-2">
              <KeyRound size={18} />
              <h2 className="text-lg font-semibold text-white">修改密码</h2>
            </div>
            <form onSubmit={changePassword} className="grid gap-4 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
              <Field label="旧密码" type="password" value={passwordForm.old_password} onChange={(value) => setPasswordForm({ ...passwordForm, old_password: value })} />
              <Field label="新密码" type="password" value={passwordForm.new_password} onChange={(value) => setPasswordForm({ ...passwordForm, new_password: value })} />
              <button className="rounded-2xl bg-white px-5 py-3 text-sm font-medium text-slate-950">更新密码</button>
            </form>
            <p className="mt-3 text-sm text-slate-400">新密码至少 8 位。更新后会写入登录审计。</p>
          </div>

          <div className="glass rounded-[2rem] p-6">
            <h2 className="mb-4 text-lg font-semibold text-white">登录审计</h2>
            <div className="space-y-3">
              {auditLogs.slice(0, 8).map((log) => (
                <div key={log.id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="font-medium text-white">{log.event} · {log.email}</div>
                    <StatusBadge value={log.success ? "通过" : "失败"} />
                  </div>
                  <p className="mt-2 text-sm text-slate-400">{log.created_at} · {log.ip_address}</p>
                  {log.detail && <p className="mt-2 text-sm text-slate-300">{log.detail}</p>}
                </div>
              ))}
              {!auditLogs.length && <p className="text-sm text-slate-400">暂无登录审计记录。</p>}
            </div>
          </div>
        </section>

        <aside className="space-y-4">
          <div className="glass rounded-[2rem] p-5">
            <div className="mb-4 flex items-center gap-2">
              <ShieldCheck size={18} />
              <h2 className="text-lg font-semibold text-white">当前权限</h2>
            </div>
            <StatusBadge value={profile.organization_role} />
            <div className="mt-4 flex flex-wrap gap-2">
              {profile.permissions.map((permission) => (
                <span key={permission} className="rounded-full border border-cyan-300/20 bg-cyan-300/10 px-3 py-1 text-sm text-cyan-200">
                  {permission}
                </span>
              ))}
            </div>
          </div>
          <div className="glass rounded-[2rem] p-5">
            <h2 className="text-lg font-semibold text-white">作品集指标</h2>
            <div className="mt-4 space-y-3">
              {Object.entries(profile.metrics).map(([key, value]) => (
                <div key={key} className="hover-lift rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                  <div className="text-xs text-slate-500">{key}</div>
                  <div className="mt-1 text-2xl font-semibold text-white">{value}</div>
                </div>
              ))}
            </div>
          </div>
          <div className="glass rounded-[2rem] p-5">
            <h2 className="text-lg font-semibold text-white">能力标签</h2>
            <div className="mt-4 flex flex-wrap gap-2">
              {profile.skills.map((skill) => (
                <span key={skill} className="rounded-full border border-cyan-300/20 bg-cyan-300/10 px-3 py-1 text-sm text-cyan-200">
                  {skill}
                </span>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}

function Field({ label, value, onChange, type = "text" }) {
  return (
    <label>
      <span className="mb-2 block text-sm text-slate-300">{label}</span>
      <input type={type} value={value} onChange={(event) => onChange(event.target.value)} className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none" required />
    </label>
  );
}

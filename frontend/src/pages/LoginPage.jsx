import { useEffect, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { ArrowRight, MessageCircle, ShieldCheck, Sparkles } from "lucide-react";
import { authApi } from "../api/client";
import { useAuth } from "../context/AuthContext.jsx";

export default function LoginPage() {
  const { user, login, register, wechatMockLogin } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [remember, setRemember] = useState(true);
  const [error, setError] = useState("");
  const [wechatConfig, setWechatConfig] = useState({ enabled: false, mode: "mock" });
  const [form, setForm] = useState({
    name: "Alex Chen",
    email: "demo@aitestflow.local",
    password: "demo",
  });

  useEffect(() => {
    authApi.wechatConfig().then(setWechatConfig).catch(() => setWechatConfig({ enabled: false, mode: "mock" }));
  }, []);

  if (user) {
    return <Navigate to="/app/dashboard" replace />;
  }

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    try {
      if (mode === "login") {
        await login({ email: form.email, password: form.password }, remember);
      } else {
        await register(form, remember);
      }
      navigate("/app/dashboard");
    } catch (err) {
      setError(err?.response?.data?.detail || "登录失败，请确认邮箱和密码是否正确。");
    }
  };

  const loginWithWechat = async () => {
    setError("");
    try {
      if (wechatConfig.enabled && wechatConfig.authorizeUrl) {
        window.location.href = wechatConfig.authorizeUrl;
        return;
      }
      await wechatMockLogin(remember);
      navigate("/app/dashboard");
    } catch (err) {
      setError(err?.response?.data?.detail || "微信登录失败，请检查后端配置。");
    }
  };

  return (
    <div className="min-h-screen overflow-hidden px-4 py-8 text-white">
      <div className="mx-auto grid min-h-[calc(100vh-4rem)] max-w-6xl items-center gap-10 lg:grid-cols-[1.08fr_0.92fr]">
        <section>
          <div className="mb-8 inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/8 px-4 py-2 text-sm text-slate-300">
            <Sparkles size={16} />
            Enterprise AI testing platform
          </div>
          <h1 className="max-w-3xl text-5xl font-semibold tracking-tight sm:text-7xl">灵测AI</h1>
          <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-300">
            面向企业研发团队的 AI 测试管理平台，连接需求、用例、缺陷、自动化、报告和 AI 分析工作流。
          </p>
          <div className="mt-10 grid gap-3 sm:grid-cols-3">
            {["真实账号体系", "微信登录预留", "企业权限扩展"].map((item) => (
              <div key={item} className="glass rounded-3xl p-4 text-sm text-slate-200">
                <ShieldCheck className="mb-3 text-emerald-300" size={20} />
                {item}
              </div>
            ))}
          </div>
        </section>

        <section className="glass rounded-[2rem] p-6 sm:p-8">
          <div className="mb-6 flex rounded-2xl bg-black/30 p-1">
            {["login", "register"].map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => setMode(item)}
                className={`flex-1 rounded-xl px-4 py-2 text-sm transition ${
                  mode === item ? "bg-white text-slate-950" : "text-slate-400 hover:text-white"
                }`}
              >
                {item === "login" ? "登录" : "注册"}
              </button>
            ))}
          </div>
          <form onSubmit={submit} className="space-y-4">
            {mode === "register" && (
              <label>
                <span className="mb-2 block text-sm text-slate-300">姓名</span>
                <input
                  value={form.name}
                  onChange={(event) => setForm({ ...form, name: event.target.value })}
                  className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none transition focus:border-white/30"
                />
              </label>
            )}
            <label>
              <span className="mb-2 block text-sm text-slate-300">账号 / 邮箱</span>
              <input
                type="email"
                value={form.email}
                onChange={(event) => setForm({ ...form, email: event.target.value })}
                className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none transition focus:border-white/30"
              />
            </label>
            <label>
              <span className="mb-2 block text-sm text-slate-300">密码</span>
              <input
                type="password"
                value={form.password}
                onChange={(event) => setForm({ ...form, password: event.target.value })}
                className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 outline-none transition focus:border-white/30"
              />
            </label>
            <label className="flex items-center gap-3 text-sm text-slate-300">
              <input type="checkbox" checked={remember} onChange={(event) => setRemember(event.target.checked)} />
              记住登录状态
            </label>
            {error && <div className="rounded-2xl border border-rose-400/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-200">{error}</div>}
            <button className="flex w-full items-center justify-center gap-2 rounded-2xl bg-white px-5 py-3 font-medium text-slate-950 transition hover:bg-slate-200">
              进入工作台
              <ArrowRight size={18} />
            </button>
          </form>

          <div className="my-5 flex items-center gap-3 text-xs text-slate-500">
            <div className="h-px flex-1 bg-white/10" />
            或
            <div className="h-px flex-1 bg-white/10" />
          </div>

          <button
            type="button"
            onClick={loginWithWechat}
            className="hover-lift flex w-full items-center justify-center gap-2 rounded-2xl border border-emerald-400/20 bg-emerald-400/10 px-5 py-3 font-medium text-emerald-200 transition hover:bg-emerald-400/15"
          >
            <MessageCircle size={18} />
            {wechatConfig.enabled ? "使用微信扫码登录" : "微信登录 Demo"}
          </button>
          <p className="mt-3 text-center text-xs text-slate-500">
            {wechatConfig.enabled ? "已读取微信开放平台配置" : "当前未配置微信 AppID，使用 mock 登录用于开发演示"}
          </p>
        </section>
      </div>
    </div>
  );
}

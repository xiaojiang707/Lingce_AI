import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { Bot, Send, Sparkles } from "lucide-react";
import { aiApi } from "../api/client";
import PageHeader from "../components/PageHeader.jsx";

const quickPrompts = [
  "根据登录需求生成测试点",
  "分析失败日志里的风险",
  "生成今日测试日报",
  "给接口自动化补充异常场景",
];

function modelLabel(result) {
  if (!result) return "";
  if (result.mode === "live") return `真实模型 · ${result.provider || "AI"} · ${result.model || "unknown"}`;
  return `Mock 降级 · ${result.fallback_reason || "未配置真实模型"}`;
}

export default function AssistantPage() {
  const [input, setInput] = useState("请根据支付失败重试需求生成测试点和接口测试建议");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: "你好，我是 灵测AI 助手。现在会优先调用智谱 GLM，失败时自动降级到本地 mock。",
      meta: "Zhipu GLM Ready",
    },
  ]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const send = async (text = input) => {
    const value = text.trim();
    if (!value || loading) return;
    const nextMessages = [...messages, { role: "user", content: value }];
    setMessages(nextMessages);
    setInput("");
    setError("");
    setLoading(true);
    try {
      const response = await aiApi.chat(value, nextMessages);
      setMessages([...nextMessages, { role: "assistant", content: response.markdown, meta: modelLabel(response) }]);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || "AI 请求失败，请稍后重试。");
      setMessages(nextMessages);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <PageHeader
        eyebrow="AI Assistant"
        title="AI 测试助手"
        description="优先调用智谱 GLM 真实模型，失败时自动回退本地 mock，让测试点、用例、日报和日志分析保持可用。"
      />

      <div className="grid gap-6 xl:grid-cols-[minmax(0,0.72fr)_minmax(280px,0.28fr)]">
        <section className="glass flex h-[calc(100vh-210px)] min-h-[560px] flex-col rounded-[2rem] p-4">
          <div className="thin-scrollbar flex-1 space-y-4 overflow-y-auto p-2">
            {messages.map((message, index) => (
              <div key={`${message.role}-${index}`} className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-[86%] rounded-[1.5rem] px-4 py-3 text-sm leading-6 ${
                    message.role === "user" ? "bg-white text-slate-950" : "border border-white/10 bg-black/30 text-slate-200"
                  }`}
                >
                  {message.role === "assistant" ? <ReactMarkdown className="markdown">{message.content}</ReactMarkdown> : message.content}
                  {message.meta && <div className="mt-3 rounded-full border border-white/10 bg-white/[0.05] px-3 py-1 text-xs text-slate-400">{message.meta}</div>}
                </div>
              </div>
            ))}
            {loading && <div className="text-sm text-slate-400">AI 正在分析，真实模型可能需要几十秒...</div>}
            {error && <div className="rounded-2xl border border-rose-300/20 bg-rose-300/10 p-3 text-sm text-rose-200">{error}</div>}
          </div>

          <form
            onSubmit={(event) => {
              event.preventDefault();
              send();
            }}
            className="mt-4 flex gap-3 rounded-3xl border border-white/10 bg-black/30 p-3"
          >
            <input
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="输入测试问题、需求或失败日志..."
              className="min-w-0 flex-1 bg-transparent px-2 text-sm text-white outline-none"
            />
            <button disabled={loading || !input.trim()} className="rounded-2xl bg-white p-3 text-slate-950 hover:bg-slate-200 disabled:cursor-not-allowed disabled:opacity-50" aria-label="发送">
              <Send size={18} />
            </button>
          </form>
        </section>

        <aside className="space-y-4">
          <div className="glass rounded-[2rem] p-5">
            <Bot className="mb-4 text-cyan-300" size={24} />
            <h2 className="text-lg font-semibold">快捷提示</h2>
            <div className="mt-4 space-y-2">
              {quickPrompts.map((prompt) => (
                <button
                  key={prompt}
                  onClick={() => send(prompt)}
                  disabled={loading}
                  className="w-full rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 text-left text-sm text-slate-300 transition hover:bg-white/10 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
          <div className="glass rounded-[2rem] p-5">
            <Sparkles className="mb-4 text-emerald-300" size={24} />
            <h2 className="text-lg font-semibold">模型接入</h2>
            <p className="mt-3 text-sm leading-6 text-slate-400">
              当前使用智谱 `glm-4-flash`。如果模型超时，后端会自动回退 mock，并在结果里显示降级原因。
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}

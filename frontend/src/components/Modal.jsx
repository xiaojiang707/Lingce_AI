import { X } from "lucide-react";
import { useEffect } from "react";

export default function Modal({ title, children, onClose }) {
  useEffect(() => {
    const handleKeyDown = (event) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onClose]);

  return (
    <div onMouseDown={onClose} className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div onMouseDown={(event) => event.stopPropagation()} className="glass flex max-h-[88vh] w-full max-w-2xl flex-col overflow-hidden rounded-[2rem]">
        <div className="flex shrink-0 items-center justify-between border-b border-white/10 px-5 py-4">
          <h2 className="pr-4 text-lg font-semibold leading-6">{title}</h2>
          <button onClick={onClose} className="shrink-0 rounded-full p-2 text-slate-400 transition hover:bg-white/10 hover:text-white" aria-label="关闭弹窗">
            <X size={18} />
          </button>
        </div>
        <div className="thin-scrollbar overflow-y-auto px-5 py-4">
          {children}
        </div>
      </div>
    </div>
  );
}

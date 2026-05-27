export default function ResourceForm({ fields, form, setForm, onSubmit, onCancel, submitLabel = "保存" }) {
  return (
    <form onSubmit={onSubmit} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        {fields.map((field) => (
          <label key={field.name} className={field.type === "textarea" ? "sm:col-span-2" : ""}>
            <span className="mb-2 block text-sm text-slate-300">{field.label}</span>
            {field.type === "textarea" ? (
              <textarea
                value={form[field.name] ?? ""}
                onChange={(event) => setForm((current) => ({ ...current, [field.name]: event.target.value }))}
                rows={4}
                className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm text-white outline-none transition focus:border-white/30"
                required
              />
            ) : field.options ? (
              <select
                value={form[field.name] ?? field.options[0]}
                onChange={(event) => setForm((current) => ({ ...current, [field.name]: event.target.value }))}
                className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm text-white outline-none transition focus:border-white/30"
              >
                {field.options.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            ) : (
              <input
                type={field.type === "number" ? "number" : "text"}
                value={form[field.name] ?? ""}
                onChange={(event) => setForm((current) => ({ ...current, [field.name]: field.type === "number" ? Number(event.target.value) : event.target.value }))}
                className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm text-white outline-none transition focus:border-white/30"
                required
              />
            )}
          </label>
        ))}
      </div>
      <div className="flex justify-end gap-3">
        <button type="button" onClick={onCancel} className="rounded-2xl border border-white/10 px-4 py-2 text-sm text-slate-300 hover:bg-white/10">
          取消
        </button>
        <button type="submit" className="rounded-2xl bg-white px-4 py-2 text-sm font-medium text-slate-950 hover:bg-slate-200">
          {submitLabel}
        </button>
      </div>
    </form>
  );
}

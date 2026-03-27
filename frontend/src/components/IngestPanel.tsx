import { useState } from "react";
import { apiFetch, getSessionKey } from "../api";
import type { SkillOut } from "../types";

type Props = {
  onIngested: () => void;
};

export function IngestPanel({ onIngested }: Props) {
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [skills, setSkills] = useState<SkillOut[]>([]);

  async function submitText() {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch("/ingest/text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, session_key: getSessionKey() }),
      });
      if (!res.ok) {
        const j = await res.json().catch(() => ({}));
        setError((j as { detail?: string }).detail ?? res.statusText);
        return;
      }
      const sk = await apiFetch("/graph/skills");
      if (sk.ok) setSkills(await sk.json());
      onIngested();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      setLoading(false);
    }
  }

  async function onFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    setError(null);
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await apiFetch("/ingest/file", { method: "POST", body: fd });
      if (!res.ok) {
        const j = await res.json().catch(() => ({}));
        setError((j as { detail?: string }).detail ?? res.statusText);
        return;
      }
      const sk = await apiFetch("/graph/skills");
      if (sk.ok) setSkills(await sk.json());
      onIngested();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setLoading(false);
      e.target.value = "";
    }
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <label className="block text-sm font-medium text-slate-400 mb-2">Paste resume or profile</label>
        <textarea
          className="w-full min-h-[220px] rounded-lg border border-slate-800 bg-slate-900/80 px-4 py-3 text-slate-100 placeholder:text-slate-600 focus:outline-none focus:ring-2 focus:ring-emerald-500/40 font-mono text-sm"
          placeholder="Paste your resume text here (at least 20 characters)…"
          value={text}
          onChange={(ev) => setText(ev.target.value)}
        />
      </div>
      <div className="flex flex-wrap gap-3 items-center">
        <button
          type="button"
          disabled={loading || text.trim().length < 20}
          onClick={submitText}
          className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-500 disabled:opacity-40 disabled:pointer-events-none"
        >
          {loading ? "Processing…" : "Extract with AI"}
        </button>
        <label className="rounded-lg border border-slate-700 px-4 py-2 text-sm cursor-pointer hover:bg-slate-800/80">
          Upload PDF
          <input type="file" accept=".pdf,.txt" className="hidden" onChange={onFile} disabled={loading} />
        </label>
      </div>
      {error && <p className="text-sm text-rose-400">{error}</p>}
      {skills.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold text-slate-300 mb-2">Extracted skills</h3>
          <ul className="flex flex-wrap gap-2">
            {skills.map((s) => (
              <li
                key={s.id}
                className="rounded-md bg-slate-800/90 border border-slate-700 px-2.5 py-1 text-xs text-slate-200"
              >
                {s.canonical_name}
                {s.years_inferred != null && (
                  <span className="text-slate-500 ml-1">~{s.years_inferred}y</span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

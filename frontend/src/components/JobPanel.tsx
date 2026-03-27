import { useState } from "react";
import { apiFetch, getSessionKey } from "../api";

export function JobPanel() {
  const [jd, setJd] = useState("");
  const [target, setTarget] = useState("");
  const [match, setMatch] = useState<number | null>(null);
  const [overlap, setOverlap] = useState<string[]>([]);
  const [missing, setMissing] = useState<string[]>([]);
  const [rationale, setRationale] = useState("");
  const [recs, setRecs] = useState<{ skill: string; rationale: string; unlocks: string[] }[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function analyze() {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch("/jobs/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ job_description: jd, session_key: getSessionKey() }),
      });
      if (!res.ok) {
        const j = await res.json().catch(() => ({}));
        setError((j as { detail?: string }).detail ?? res.statusText);
        return;
      }
      const data = await res.json();
      setMatch(data.match_percent);
      setOverlap(data.overlapping_skills ?? []);
      setMissing(data.missing_skills ?? []);
      setRationale(data.rationale ?? "");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setLoading(false);
    }
  }

  async function recommend() {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch("/recommendations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ target_role_or_text: target, session_key: getSessionKey() }),
      });
      if (!res.ok) {
        const j = await res.json().catch(() => ({}));
        setError((j as { detail?: string }).detail ?? res.statusText);
        return;
      }
      const data = await res.json();
      setRecs(data.items ?? []);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-8 max-w-4xl lg:grid-cols-2">
      <div className="space-y-3">
        <h3 className="text-sm font-semibold text-slate-300">Job description</h3>
        <textarea
          className="w-full min-h-[180px] rounded-lg border border-slate-800 bg-slate-900/80 px-3 py-2 text-sm"
          placeholder="Paste a job description…"
          value={jd}
          onChange={(e) => setJd(e.target.value)}
        />
        <button
          type="button"
          disabled={loading || jd.trim().length < 30}
          onClick={analyze}
          className="rounded-lg bg-violet-600 px-4 py-2 text-sm font-semibold text-white hover:bg-violet-500 disabled:opacity-40"
        >
          {loading ? "…" : "Analyze fit"}
        </button>
        {match != null && (
          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 text-sm space-y-2">
            <div className="text-2xl font-bold text-emerald-400">{match.toFixed(0)}%</div>
            <div className="text-slate-500 text-xs">{rationale}</div>
            <div>
              <div className="text-xs uppercase text-slate-500 mb-1">Overlap</div>
              <div className="flex flex-wrap gap-1">
                {overlap.map((s) => (
                  <span key={s} className="rounded bg-emerald-950/80 px-2 py-0.5 text-xs text-emerald-200">
                    {s}
                  </span>
                ))}
              </div>
            </div>
            <div>
              <div className="text-xs uppercase text-slate-500 mb-1">Gaps</div>
              <div className="flex flex-wrap gap-1">
                {missing.map((s) => (
                  <span key={s} className="rounded bg-rose-950/50 px-2 py-0.5 text-xs text-rose-200">
                    {s}
                  </span>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
      <div className="space-y-3">
        <h3 className="text-sm font-semibold text-slate-300">Target role or focus</h3>
        <textarea
          className="w-full min-h-[120px] rounded-lg border border-slate-800 bg-slate-900/80 px-3 py-2 text-sm"
          placeholder="e.g. Senior full-stack engineer, or paste a short role summary…"
          value={target}
          onChange={(e) => setTarget(e.target.value)}
        />
        <button
          type="button"
          disabled={loading || target.trim().length < 10}
          onClick={recommend}
          className="rounded-lg bg-amber-600/90 px-4 py-2 text-sm font-semibold text-white hover:bg-amber-500 disabled:opacity-40"
        >
          {loading ? "…" : "Get recommendations"}
        </button>
        {recs.length > 0 && (
          <ul className="space-y-3">
            {recs.map((r, i) => (
              <li key={i} className="rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-sm">
                <div className="font-semibold text-amber-200">{r.skill}</div>
                <p className="text-slate-400 text-xs mt-1">{r.rationale}</p>
                {r.unlocks?.length ? (
                  <div className="mt-2 text-[10px] text-slate-500">
                    Unlocks: {r.unlocks.join(", ")}
                  </div>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </div>
      {error && <p className="text-sm text-rose-400 col-span-full">{error}</p>}
    </div>
  );
}

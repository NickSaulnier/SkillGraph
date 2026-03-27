import { useEffect, useState } from "react";
import { ReactFlowProvider } from "reactflow";
import { apiFetch } from "./api";
import { GraphView } from "./components/GraphView";
import { IngestPanel } from "./components/IngestPanel";
import { JobPanel } from "./components/JobPanel";

type Tab = "ingest" | "graph" | "intel";

export default function App() {
  const [tab, setTab] = useState<Tab>("ingest");
  const [graphRefresh, setGraphRefresh] = useState(0);
  const [health, setHealth] = useState<{
    status: string;
    prompt_version: string;
    openai_configured?: boolean;
  } | null>(null);

  useEffect(() => {
    void apiFetch("/health").then(async (r) => {
      if (r.ok) setHealth(await r.json());
    });
  }, []);

  async function exportJson() {
    const res = await apiFetch("/export/graph.json");
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "skill-graph.json";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-800/80 bg-slate-950/80 backdrop-blur sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-5 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-white">Personal Skill Graph</h1>
            <p className="text-sm text-slate-500 mt-0.5">
              Ingest your resume, explore skills, compare roles.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {(["ingest", "graph", "intel"] as const).map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => setTab(t)}
                className={`rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                  tab === t
                    ? "bg-slate-100 text-slate-900"
                    : "text-slate-400 hover:text-white hover:bg-slate-800"
                }`}
              >
                {t === "ingest" ? "Ingest" : t === "graph" ? "Graph" : "Intelligence"}
              </button>
            ))}
            <button
              type="button"
              onClick={() => void exportJson()}
              className="rounded-lg border border-slate-700 px-3 py-1.5 text-sm text-slate-300 hover:bg-slate-800"
            >
              Export JSON
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 py-8">
        {tab === "ingest" && (
          <IngestPanel
            onIngested={() => {
              setGraphRefresh((x) => x + 1);
            }}
          />
        )}
        {tab === "graph" && (
          <ReactFlowProvider>
            <GraphView refreshToken={graphRefresh} />
          </ReactFlowProvider>
        )}
        {tab === "intel" && <JobPanel />}
      </main>

      <footer className="border-t border-slate-800/80 py-6 text-center text-xs text-slate-600">
        {health ? (
          <span>
            API {health.status} · prompt v{health.prompt_version}
            {health.openai_configured === false && (
              <span className="text-amber-500"> · OpenAI key missing (check backend/.env)</span>
            )}
          </span>
        ) : (
          <span>API not reachable — start backend on port 8000</span>
        )}
      </footer>
    </div>
  );
}

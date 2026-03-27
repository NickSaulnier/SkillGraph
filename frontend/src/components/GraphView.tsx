import { useCallback, useEffect, useMemo, useState } from "react";
import ReactFlow, {
  Background,
  Controls,
  Edge,
  MarkerType,
  Node,
  Panel,
  useEdgesState,
  useNodesState,
} from "reactflow";
import "reactflow/dist/style.css";
import { apiFetch } from "../api";
import type { GraphEdge, GraphNode, GraphResponse } from "../types";

type Props = {
  refreshToken: number;
};

function toFlowNodes(gn: GraphNode[]): Node[] {
  return gn.map((n) => ({
    id: n.id,
    position: { x: 0, y: 0 },
    data: { label: n.label, type: n.type, ...n.data },
    type: n.type === "experience" ? "experience" : "skill",
  }));
}

function toFlowEdges(ge: GraphEdge[]): Edge[] {
  return ge.map((e) => ({
    id: e.id,
    source: e.source,
    target: e.target,
    label: e.label ?? undefined,
    markerEnd: { type: MarkerType.ArrowClosed, width: 12, height: 12 },
    style: { stroke: "#64748b", strokeWidth: 1.2 },
    labelStyle: { fill: "#94a3b8", fontSize: 10 },
  }));
}

function SkillNode({ data }: { data: { label: string } }) {
  return (
    <div className="rounded-lg border border-emerald-600/50 bg-emerald-950/90 px-3 py-2 shadow-lg min-w-[120px] text-center">
      <div className="text-xs font-semibold text-emerald-200">{data.label}</div>
    </div>
  );
}

function ExperienceNode({ data }: { data: { label: string; org?: string | null } }) {
  return (
    <div className="rounded-lg border border-sky-600/50 bg-sky-950/90 px-3 py-2 shadow-lg min-w-[140px]">
      <div className="text-xs font-semibold text-sky-200">{data.label}</div>
      {data.org && <div className="text-[10px] text-slate-400 mt-0.5">{String(data.org)}</div>}
    </div>
  );
}

export function GraphView({ refreshToken }: Props) {
  const [raw, setRaw] = useState<GraphResponse | null>(null);
  const [yearFrom, setYearFrom] = useState<string>("");
  const [yearTo, setYearTo] = useState<string>("");
  const [category, setCategory] = useState("");
  const [selected, setSelected] = useState<GraphNode | null>(null);
  const [loading, setLoading] = useState(false);

  const nodeTypes = useMemo(() => ({ skill: SkillNode, experience: ExperienceNode }), []);

  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (yearFrom) params.set("year_from", yearFrom);
      if (yearTo) params.set("year_to", yearTo);
      if (category.trim()) params.set("category", category.trim());
      const res = await apiFetch(`/graph?${params.toString()}`);
      if (!res.ok) return;
      const data: GraphResponse = await res.json();
      setRaw(data);
      const n = toFlowNodes(data.nodes);
      const e = toFlowEdges(data.edges);
      const spread = simpleLayout(n, e);
      setNodes(spread);
      setEdges(e);
    } finally {
      setLoading(false);
    }
  }, [yearFrom, yearTo, category, setNodes, setEdges]);

  useEffect(() => {
    void load();
  }, [load, refreshToken]);

  const onNodeClick = useCallback(
    (_: React.MouseEvent, node: Node) => {
      const gn = raw?.nodes.find((x) => x.id === node.id);
      setSelected(gn ?? null);
    },
    [raw]
  );

  return (
    <div className="relative h-[560px] w-full rounded-xl border border-slate-800 overflow-hidden bg-slate-900/50">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeClick={onNodeClick}
        nodeTypes={nodeTypes}
        fitView
        minZoom={0.2}
        maxZoom={1.5}
        proOptions={{ hideAttribution: true }}
      >
        <Background color="#334155" gap={20} />
        <Controls className="!bg-slate-800 !border-slate-700" />
        <Panel position="top-left" className="flex flex-wrap gap-2 items-end bg-slate-900/90 p-2 rounded-lg border border-slate-800">
          <div>
            <label className="text-[10px] text-slate-500 uppercase">From year</label>
            <input
              className="block w-20 rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs"
              value={yearFrom}
              onChange={(e) => setYearFrom(e.target.value)}
              placeholder="e.g. 2018"
            />
          </div>
          <div>
            <label className="text-[10px] text-slate-500 uppercase">To year</label>
            <input
              className="block w-20 rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs"
              value={yearTo}
              onChange={(e) => setYearTo(e.target.value)}
              placeholder="e.g. 2025"
            />
          </div>
          <div>
            <label className="text-[10px] text-slate-500 uppercase">Filter</label>
            <input
              className="block w-28 rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              placeholder="substring"
            />
          </div>
          <button
            type="button"
            onClick={() => void load()}
            className="rounded bg-slate-700 px-3 py-1.5 text-xs font-medium hover:bg-slate-600"
          >
            {loading ? "…" : "Apply"}
          </button>
        </Panel>
      </ReactFlow>
      {selected && (
        <div className="absolute bottom-4 right-4 max-w-sm rounded-lg border border-slate-700 bg-slate-900/95 p-4 text-xs shadow-xl pointer-events-none">
          <div className="font-semibold text-slate-200 mb-1">{selected.label}</div>
          <div className="text-slate-500 mb-2">{selected.type}</div>
          <pre className="text-[10px] text-slate-400 overflow-auto max-h-32 font-mono">
            {JSON.stringify(selected.data, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

function simpleLayout(nodes: Node[], edges: Edge[]): Node[] {
  const skills = nodes.filter((n) => n.type === "skill");
  const exps = nodes.filter((n) => n.type === "experience");
  const colW = 220;
  const rowH = 90;
  skills.forEach((n, i) => {
    n.position = { x: (i % 4) * colW, y: Math.floor(i / 4) * rowH };
  });
  exps.forEach((n, i) => {
    n.position = { x: (i % 3) * colW + 40, y: Math.ceil(skills.length / 4) * rowH + 80 + (Math.floor(i / 3) * rowH) };
  });
  return [...nodes];
}

export type GraphNode = {
  id: string;
  type: string;
  label: string;
  data: Record<string, unknown>;
};

export type GraphEdge = {
  id: string;
  source: string;
  target: string;
  label?: string | null;
  data: Record<string, unknown>;
};

export type GraphResponse = {
  nodes: GraphNode[];
  edges: GraphEdge[];
};

export type SkillOut = {
  id: string;
  canonical_name: string;
  aliases: string[] | null;
  years_inferred: number | null;
  confidence: number | null;
  contexts: string[] | null;
};

export type ExperienceOut = {
  id: string;
  title: string;
  org: string | null;
  start_date: string | null;
  end_date: string | null;
};

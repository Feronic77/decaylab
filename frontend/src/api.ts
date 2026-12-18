export function packageQuery(value: string) {
  return value
    .trim()
    .toLowerCase()
    .replace(/[-_.]+/g, "-");
}

export type Package = {
  id: string;
  name: string;
  version: string;
  summary: string;
  requires_python: string | null;
  runtime_match: boolean | null;
  direct: boolean;
  path: string[];
  dependents: string[];
};
export type RecordInfo = { id: number; sample: string; created: string };
export type Analysis = Partial<RecordInfo> & {
  sample: string;
  manifest: string;
  content: string;
  nodes: Package[];
  edges: {
    source: string;
    target: string;
    requirement: string;
    matches: boolean;
  }[];
  provenance: {
    captured: string;
    pip: string;
    environment: { python_full_version: string; platform_system: string };
  };
  requires_python: string | null;
};
export async function api<T>(path: string, sample?: string): Promise<T> {
  const response = await fetch(
    "/api/" + path,
    sample
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ sample }),
        }
      : {},
  );
  if (!response.ok)
    throw Error((await response.json()).detail || "Analysis unavailable");
  return response.json();
}

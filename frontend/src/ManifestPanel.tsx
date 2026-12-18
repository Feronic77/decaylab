import { useState } from "react";
import { Search, Download } from "lucide-react";
import { RuntimeCheck } from "./RuntimeCheck";
import { packageQuery } from "./api";
type Declaration = {
  position: number;
  constraint: string | null;
  marker: string | null;
  extras: string[];
};
export type Manifest = {
  manifest: string;
  sha256: string;
  requires_python: string | null;
  packages: { id: string; declarations: Declaration[] }[];
};

export function ManifestPanel({
  data,
  source,
}: {
  data: Manifest;
  source?: object;
}) {
  const [query, search] = useState("");
  const normalized = packageQuery(query);
  const matches = data.packages.filter((p) => p.id.includes(normalized));
  return (
    <article>
      <div className="bar">
        <h2 aria-live="polite">
          {data.manifest} · {data.packages.length} direct{" "}
          {data.packages.length === 1 ? "package" : "packages"}
        </h2>
        <label>
          <Search />
          <input
            aria-label="Filter declarations"
            placeholder="Find package"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <a
          download={data.manifest + ".analysis.json"}
          href={
            "data:application/json;charset=utf-8," +
            encodeURIComponent(JSON.stringify({ ...data, source }, null, 2))
          }
        >
          <Download />
          Export JSON
        </a>
      </div>
      <div className="evidence">
        Declared only · Python {data.requires_python ?? "requirement unknown"} ·
        Resolved versions and transitive dependencies unknown · Untested
      </div>
      <div
        className="declarations"
        role="region"
        aria-label="Dependency declarations"
        tabIndex={0}
      >
        {matches?.map((p) => (
          <div className="package" key={p.id}>
            <div>
              <strong>{p.id}</strong>
              {source && (
                <RuntimeCheck
                  name={p.id}
                  projectPython={data.requires_python}
                  origin={{
                    ...source,
                    manifest: data.manifest,
                    sha256: data.sha256,
                  }}
                  requirements={p.declarations.map(
                    (d) =>
                      p.id +
                      (d.extras.length ? "[" + d.extras.join(",") + "]" : "") +
                      (d.constraint ?? "") +
                      (d.marker ? " ; " + d.marker : ""),
                  )}
                />
              )}
            </div>
            <div>
              {p.declarations.map((d) => (
                <div key={d.position} className="declaration">
                  <code>{d.constraint ?? "Any version"}</code>
                  {d.extras.length > 0 && (
                    <span>Extras · {d.extras.join(", ")}</span>
                  )}
                  {d.marker && (
                    <span>
                      When <code>{d.marker}</code>
                    </span>
                  )}
                  <small>
                    {data.manifest === "requirements.txt" ? "Line" : "Entry"}{" "}
                    {d.position}
                  </small>
                </div>
              ))}
            </div>
          </div>
        ))}
        {!matches.length && (
          <p role="status">
            {data.packages.length
              ? "No matching package"
              : "This file declares no direct dependencies."}
          </p>
        )}
      </div>
      <footer>
        SHA-256 <code>{data.sha256}</code>
      </footer>
    </article>
  );
}

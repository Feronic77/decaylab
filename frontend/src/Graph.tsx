import { useState, useRef, useLayoutEffect } from "react";
import {
  Box,
  CornerDownRight,
  FolderGit2,
  Maximize,
  Minus,
  Plus,
} from "lucide-react";
import type { Analysis, Package } from "./api";

type Point = { x: number; y: number };
type Props = {
  data: Analysis;
  selected: Package;
  choose: (id: string) => void;
  query: string;
  manifest: () => void;
};
export function Graph({ data, selected, choose, query, manifest }: Props) {
  const canvas = useRef<HTMLDivElement>(null);
  const drag = useRef<Point | null>(null);
  const [size, setSize] = useState({ w: 0, h: 0 });
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  useLayoutEffect(() => {
    const observer = new ResizeObserver(([entry]) =>
      setSize({ w: entry.contentRect.width, h: entry.contentRect.height }),
    );
    observer.observe(canvas.current!);
    return () => observer.disconnect();
  }, []);
  const positions: Record<string, Point> = {};
  const layers = Math.max(...data.nodes.map((n) => n.path.length));
  const width = (layers - 1) * 274 + 208;
  const height = 480;
  positions[data.sample] = { x: 0, y: height / 2 };
  for (let i = 2; i <= layers; i++) {
    const row = data.nodes.filter((n) => n.path.length === i);
    row.forEach((n, j) => {
      const gap = Math.min(178, height / row.length);
      positions[n.id] = {
        x: (i - 1) * 274,
        y: height / 2 + (j - (row.length - 1) / 2) * gap,
      };
    });
  }
  const scale =
    Math.max(0, Math.min((size.w - 54) / width, (size.h - 32) / height, 1.25)) *
    zoom;
  function reset() {
    setZoom(1);
    setPan({ x: 0, y: 0 });
  }
  return (
    <div
      className="stage"
      role="group"
      aria-label="Dependency graph"
      aria-describedby="graph-help"
      onKeyDown={(event) => {
        if (event.ctrlKey || event.altKey || event.metaKey) return;
        const target = event.target as HTMLElement;
        const view = target.closest(".canvas, .tree");
        if (!view) return;
        const buttons = Array.from(view.querySelectorAll("button"));
        const index = buttons.findIndex((button) => button === target);
        const moves: Record<string, number> = {
          Home: 0,
          End: buttons.length - 1,
          ArrowDown: index + 1,
          ArrowRight: index + 1,
          ArrowUp: index - 1,
          ArrowLeft: index - 1,
        };
        if (!(event.key in moves)) return;
        event.preventDefault();
        buttons[moves[event.key]]?.focus();
      }}
    >
      <span id="graph-help" className="srOnly">
        Use the arrow keys to browse nodes, Home or End to jump, and Enter to
        open details or the project manifest.
      </span>
      <div className="tree">
        <button className="project" onClick={manifest}>
          <FolderGit2 />
          {data.sample}
        </button>
        {[...data.nodes]
          .sort((a, b) => a.path.join("/").localeCompare(b.path.join("/")))
          .map((n) => (
            <button
              key={n.id}
              aria-pressed={n.id === selected.id}
              aria-description={
                n.direct ? "Direct dependency" : "Transitive dependency"
              }
              className={
                (n.direct ? "direct" : "transitive") +
                (query && n.id.includes(query) ? " searchHit" : "")
              }
              style={{
                marginLeft: (n.path.length - 1) * 12,
              }}
              onClick={() => choose(n.id)}
            >
              <CornerDownRight />
              {n.id}
              <small>{n.version}</small>
            </button>
          ))}
      </div>
      <div
        className="canvas"
        ref={canvas}
        onPointerDown={(e) => {
          if ((e.target as Element).closest("button")) return;
          drag.current = { x: e.clientX - pan.x, y: e.clientY - pan.y };
          e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerMove={(e) => {
          if (drag.current)
            setPan({
              x: e.clientX - drag.current.x,
              y: e.clientY - drag.current.y,
            });
        }}
        onLostPointerCapture={() => (drag.current = null)}
      >
        <div
          style={{
            position: "absolute",
            width,
            height,
            left: (size.w - width) / 2 + pan.x,
            top: (size.h - height) / 2 + pan.y,
            transform: "scale(" + scale + ")",
          }}
        >
          <svg width={width} height={height} aria-hidden="true">
            <defs>
              {["#63748c", "#52dabe", "#ff856e"].map((color, i) => (
                <marker
                  key={i}
                  id={"end" + i}
                  markerWidth="7"
                  markerHeight="7"
                  refX="6"
                  refY="3.5"
                  orient="auto"
                >
                  <path d="M0 0 L7 3.5 L0 7Z" fill={color} />
                </marker>
              ))}
            </defs>
            {data.edges.map((e) => {
              const a = positions[e.source],
                b = positions[e.target];
              const active =
                selected.path.includes(e.target) || e.source === selected.id;
              const color = !e.matches ? 2 : active ? 1 : 0;
              return (
                <path
                  key={e.source + e.target}
                  d={`M${a.x + 208} ${a.y} C${a.x + 244} ${a.y} ${b.x - 38} ${b.y} ${b.x - 3} ${b.y}`}
                  fill="none"
                  stroke={["#47546a", "#49bca9", "#ff856e"][color]}
                  strokeWidth="1.7"
                  markerEnd={`url(#end${color})`}
                />
              );
            })}
          </svg>
          {[data.sample, ...data.nodes.map((n) => n.id)].map((id) => {
            const n = data.nodes.find((p) => p.id === id);
            return (
              <button
                key={id}
                className={
                  "node " +
                  (!n ? "project" : n.direct ? "direct" : "transitive") +
                  (id === selected.id ? " selected" : "") +
                  (query && n && id.includes(query) ? " searchHit" : "")
                }
                style={{
                  left: positions[id].x,
                  top: positions[id].y - 33,
                }}
                aria-pressed={n ? id === selected.id : undefined}
                aria-description={
                  n
                    ? n.direct
                      ? "Direct dependency"
                      : "Transitive dependency"
                    : "Open project manifest"
                }
                onFocus={(event) => {
                  const button = event.currentTarget;
                  if (!button.matches(":focus-visible")) return;
                  const box = button.getBoundingClientRect();
                  const bounds = canvas.current!.getBoundingClientRect();
                  if (
                    box.left < bounds.left + 8 ||
                    box.right > bounds.right - 8 ||
                    box.top < bounds.top + 8 ||
                    box.bottom > bounds.bottom - 58
                  ) {
                    setPan({
                      x: (width / 2 - positions[id].x - 104) * scale,
                      y: (height / 2 - positions[id].y) * scale,
                    });
                  }
                }}
                onClick={() => (n ? choose(id) : manifest())}
              >
                <span className="tile">{n ? <Box /> : <FolderGit2 />}</span>
                <span>
                  {id}
                  <small>{n ? n.version : "Project"}</small>
                </span>
              </button>
            );
          })}
        </div>
      </div>
      <div className="controls" role="group" aria-label="Graph zoom">
        <span aria-live="polite" aria-atomic="true">
          {Math.round(zoom * 100)}%
        </span>
        <button
          title="Zoom out"
          onClick={() => setZoom(Math.max(0.6, zoom - 0.2))}
        >
          <Minus />
        </button>
        <button
          title="Zoom in"
          onClick={() => setZoom(Math.min(3, zoom + 0.2))}
        >
          <Plus />
        </button>
        <button title="Fit graph" onClick={reset}>
          <Maximize />
        </button>
      </div>
    </div>
  );
}

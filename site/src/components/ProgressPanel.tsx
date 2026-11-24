import { useEffect, useRef, useState } from "react";
import type { Core } from "cytoscape";
import {
  ApiClient,
  ApiError,
  browserStorage,
  type ConceptProgress,
  type Graph,
  type Recommendation,
} from "../lib/api/client";
import { KIND_LABELS } from "../lib/recommendation";
import RecommendationCard from "./RecommendationCard";
import { DEFAULT_API_URL } from "../lib/lab/api";
import { buildElements, hitRate, LEVEL_LABELS, LEVELS, levelCounts } from "../lib/progress/graph";
import { loginHref } from "../lib/session";

const API_URL = import.meta.env.PUBLIC_API_URL || DEFAULT_API_URL;
const MIN_READABLE_ZOOM = 0.75;

/** Cores do tema atual (tokens do global.css), lidas na hora de desenhar. */
function themeColors() {
  const css = getComputedStyle(document.documentElement);
  const v = (name: string) => css.getPropertyValue(name).trim();
  return {
    text: v("--text"),
    muted: v("--muted"),
    border: v("--border"),
    surface: v("--surface"),
    level: {
      dominado: [v("--lvl-dominado"), v("--lvl-dominado-bg")],
      em_progresso: [v("--lvl-progresso"), v("--lvl-progresso-bg")],
      fraco: [v("--lvl-fraco"), v("--lvl-fraco-bg")],
      sem_dados: [v("--lvl-sem-dados"), v("--surface")],
    } as Record<string, [string, string]>,
  };
}

function graphStyle() {
  const c = themeColors();
  return [
    {
      selector: "node",
      style: {
        shape: "round-rectangle",
        width: 168,
        height: 46,
        "background-color": c.surface,
        "border-width": 2,
        "border-color": c.border,
        label: "data(label)",
        color: c.text,
        "font-family": "Instrument Sans Variable, system-ui, sans-serif",
        "font-size": 12,
        "text-wrap": "wrap",
        "text-max-width": "150px",
        "text-valign": "center",
        "text-halign": "center",
      },
    },
    ...LEVELS.map((lvl) => ({
      selector: `node[level = "${lvl}"]`,
      style: {
        "border-color": c.level[lvl]![0],
        "background-color": c.level[lvl]![1],
        color: lvl === "sem_dados" ? c.muted : c.text,
        "border-style": lvl === "sem_dados" ? "dashed" : "solid",
      },
    })),
    {
      selector: "edge",
      style: {
        width: "mapData(peso, 0.5, 1, 1, 2.5)",
        "line-color": c.border,
        "target-arrow-color": c.border,
        "target-arrow-shape": "triangle",
        "curve-style": "bezier",
        "line-style": "solid",
      },
    },
    { selector: "edge[peso < 1]", style: { "line-style": "dashed" } },
    { selector: "node:active, node:selected", style: { "overlay-opacity": 0, "border-width": 3 } },
  ];
}

/** O grafo é bem mais largo que alto: em vez de encolher tudo até ficar ilegível, usa um zoom
 * legível e começa pela base do curso (à esquerda); o resto se vê arrastando. */
function showFromBase(cy: Core) {
  cy.resize();
  cy.fit(undefined, 24);
  const bb = cy.elements().boundingBox();
  const zoom = Math.max(cy.zoom(), MIN_READABLE_ZOOM);
  cy.zoom(zoom);
  cy.pan({ x: 24 - bb.x1 * zoom, y: cy.height() / 2 - ((bb.y1 + bb.y2) / 2) * zoom });
}

export default function ProgressPanel({ base }: { base: string }) {
  const [api] = useState(() => new ApiClient(browserStorage(), API_URL));
  const [data, setData] = useState<{ graph: Graph; progress: ConceptProgress[] } | null>(null);
  const [recs, setRecs] = useState<{ atual: Recommendation; historico: Recommendation[] } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!api.loggedIn) return;
    Promise.all([api.graph(), api.progress()]).then(
      ([graph, progress]) => setData({ graph, progress }),
      (exc: unknown) => setError(exc instanceof ApiError ? exc.message : String(exc)),
    );
    // A recomendação é um extra: se falhar, o painel continua.
    api.recommendations().then(setRecs, () => setRecs(null));
  }, [api]);

  useEffect(() => {
    if (!data || !box.current) return;
    let cy: Core | null = null;
    let observer: MutationObserver | null = null;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const restyle = () => cy?.style(graphStyle() as never);
    let cancelled = false;
    import("cytoscape").then(({ default: cytoscape }) => {
      if (cancelled || !box.current) return;
      const els = buildElements(data.graph, data.progress);
      cy = cytoscape({
        container: box.current,
        elements: [...els.nodes, ...els.edges],
        layout: { name: "preset", fit: false },
        style: graphStyle() as never,
        minZoom: 0.3,
        maxZoom: 2,
        wheelSensitivity: 0.3,
        autoungrabify: true,
      });
      cy.on("tap", "node", (e) => window.location.assign(`${base}exercicios/${e.target.id()}/`));
      showFromBase(cy);
      // Troca de tema (botão ou sistema): recolore com os tokens novos.
      observer = new MutationObserver(restyle);
      observer.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
      media.addEventListener("change", restyle);
    });
    return () => {
      cancelled = true;
      observer?.disconnect();
      media.removeEventListener("change", restyle);
      cy?.destroy();
    };
  }, [data, base]);

  if (!api.loggedIn) {
    return (
      <div className="notice">
        <a href={loginHref(base, window.location.pathname)}>Entre na sua conta</a> para ver o seu progresso.
      </div>
    );
  }
  if (error) return <p className="error" role="alert">{error}</p>;
  if (!data) return <p className="help">Carregando…</p>;

  const counts = levelCounts(data.progress);
  const blocos = [...new Set(data.progress.map((p) => p.bloco))].sort((a, b) => a - b);

  return (
    <div className="progress">
      {recs && (
        <section aria-labelledby="rec-titulo">
          <h2 id="rec-titulo">O que estudar agora</h2>
          <RecommendationCard key={recs.atual.id} rec={recs.atual} api={api} base={base} />
          {recs.historico.length > 1 && (
            <details>
              <summary>Recomendações anteriores</summary>
              <ul className="recommendation-history">
                {recs.historico.slice(1).map((r) => (
                  <li key={r.id}>
                    {new Date(r.created_at).toLocaleDateString("pt-BR")} · {KIND_LABELS[r.kind]}: {r.titulo}
                    {r.aceita === true ? " (seguida)" : r.aceita === false ? " (dispensada)" : ""}
                  </li>
                ))}
              </ul>
            </details>
          )}
        </section>
      )}
      <ul className="level-summary">
        {LEVELS.map((lvl) => (
          <li key={lvl} className={`level-chip level-${lvl}`}>
            <span className="level-count">{counts[lvl]}</span>
            {LEVEL_LABELS[lvl]}
          </li>
        ))}
      </ul>

      <section className="progress-graph-section" aria-labelledby="grafo-titulo">
        <h2 id="grafo-titulo">Grafo de pré-requisitos</h2>
        <p className="help">
          Da base (à esquerda) aos conceitos avançados: arraste para os lados para ver tudo. Linha tracejada:
          pré-requisito que ajuda, mas não é indispensável. Clique num conceito para praticar.
        </p>
        <div ref={box} className="progress-graph" role="img" aria-label="Grafo de conceitos colorido pelo domínio" />
      </section>

      <section aria-labelledby="tabela-titulo">
        <h2 id="tabela-titulo">Acerto por conceito</h2>
        <div className="table-scroll">
          <table className="progress-table">
            <thead>
              <tr>
                <th scope="col">Conceito</th>
                <th scope="col">Tentativas</th>
                <th scope="col">Acerto</th>
                <th scope="col">Domínio</th>
              </tr>
            </thead>
            {blocos.map((b) => (
              <tbody key={b}>
                <tr className="progress-bloco">
                  <th colSpan={4} scope="rowgroup">
                    Bloco {b}
                  </th>
                </tr>
                {data.progress
                  .filter((p) => p.bloco === b)
                  .map((p) => {
                    const rate = hitRate(p);
                    return (
                      <tr key={p.slug}>
                        <td>
                          <a href={`${base}exercicios/${p.slug}/`}>{p.titulo}</a>
                        </td>
                        <td className="num">{p.tentativas}</td>
                        <td className="num">{rate === null ? "—" : `${rate}%`}</td>
                        <td>
                          <span className={`pill level-${p.level}`}>{LEVEL_LABELS[p.level]}</span>
                        </td>
                      </tr>
                    );
                  })}
              </tbody>
            ))}
          </table>
        </div>
      </section>
    </div>
  );
}

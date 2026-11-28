import { useCallback, useEffect, useMemo, useState } from "react";
import { ALGORITHM_INFO, isLabAlgorithm, type LabAlgorithm } from "../lib/lab/algorithms";
import { ApiError, DEFAULT_API_URL, runLab } from "../lib/lab/api";
import { buildLabInput, decodeTexts, encodeTexts, initialTexts, InputError, type Texts } from "../lib/lab/input";
import { changedRows, navigate, progressLabel, stepToLatex, viewAt } from "../lib/lab/steps";
import type { LabResult } from "../lib/lab/types";
import { renderStatement } from "../lib/exercises/statement";
import { decodeMatrixParam, matrixToText } from "../lib/matrix-text";
import { MatrixView } from "./MatrixView";
import { Tex } from "./Tex";

const API_URL = import.meta.env.PUBLIC_API_URL || DEFAULT_API_URL;

const GROUPS: [string, LabAlgorithm[]][] = [
  ["Sistemas e matrizes (aulas 02–06)", ["escalonamento", "rref", "posto", "inversa-gauss-jordan"]],
  ["Espaços vetoriais (aulas 10–13)", ["combinacao-linear", "teste-li", "base-e-dimensao"]],
  ["Transformações lineares (aulas 15–17)", ["nucleo-e-imagem", "matriz-transformacao", "composicao-transformacoes"]],
];

function Html({ md, className }: { md: string; className?: string }) {
  const html = useMemo(() => renderStatement(md), [md]);
  return <div className={className} dangerouslySetInnerHTML={{ __html: html }} />;
}

export default function Lab() {
  const [alg, setAlg] = useState<LabAlgorithm>("rref");
  const [texts, setTexts] = useState<Texts>(() => initialTexts("rref"));
  const [result, setResult] = useState<LabResult | null>(null);
  const [index, setIndex] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const run = useCallback(async (algorithm: LabAlgorithm, source: Texts) => {
    setError(null);
    let input;
    try {
      input = buildLabInput(algorithm, source);
    } catch (exc) {
      setError(exc instanceof InputError ? exc.message : String(exc));
      return;
    }
    setLoading(true);
    try {
      setResult(await runLab(API_URL, algorithm, input));
      setIndex(0);
      const params = new URLSearchParams({ alg: algorithm, in: encodeTexts(source) });
      window.history.replaceState(null, "", `?${params.toString()}`);
    } catch (exc) {
      setResult(null);
      setError(exc instanceof ApiError ? exc.message : String(exc));
    } finally {
      setLoading(false);
    }
  }, []);

  // Estado vindo da URL: `alg` (link "Praticar no laboratório" das aulas), `m` (matriz de
  // um bloco `matrix` das aulas) ou `in` (formulário compartilhado).
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const a = params.get("alg");
    const algorithm: LabAlgorithm = a && isLabAlgorithm(a) ? a : "rref";
    setAlg(algorithm);
    let source = initialTexts(algorithm);
    try {
      const m = params.get("m");
      const packed = params.get("in");
      if (m) source = { matrix: matrixToText(decodeMatrixParam(m)) };
      else if (packed) source = { ...source, ...decodeTexts(packed) };
    } catch (exc) {
      setError(`dados da URL inválidos: ${(exc as Error).message}`);
      return;
    }
    setTexts(source);
    if (params.has("m") || params.has("in")) void run(algorithm, source);
  }, [run]);

  useEffect(() => {
    if (!result) return;
    const last = viewAt(result, Infinity).last;
    const onKey = (e: KeyboardEvent) => {
      const t = e.target;
      if (t instanceof HTMLTextAreaElement || t instanceof HTMLSelectElement || t instanceof HTMLInputElement) {
        return;
      }
      const next = navigate(e.key, index, last);
      if (next !== null) {
        e.preventDefault();
        setIndex(next);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [result, index]);

  const info = ALGORITHM_INFO[alg];
  const view = result ? viewAt(result, index) : null;

  function choose(next: LabAlgorithm) {
    setAlg(next);
    setTexts(initialTexts(next));
    setResult(null);
    setError(null);
  }

  return (
    <div className="lab">
      <form
        className="lab-input"
        onSubmit={(e) => {
          e.preventDefault();
          void run(alg, texts);
        }}
      >
        <label>
          Algoritmo
          <select value={alg} onChange={(e) => choose(e.target.value as LabAlgorithm)}>
            {GROUPS.map(([group, algs]) => (
              <optgroup key={group} label={group}>
                {algs.map((a) => (
                  <option key={a} value={a}>
                    {ALGORITHM_INFO[a].label}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
        </label>
        <p className="lab-goal">
          <span className="pill">aula {String(info.aula).padStart(2, "0")}</span> {info.goal}
        </p>
        {info.fields.map((f) => (
          <label key={`${alg}-${f.name}`}>
            {f.label}
            {f.optional && <span className="help"> (opcional)</span>}
            <textarea
              value={texts[f.name] ?? ""}
              onChange={(e) => setTexts({ ...texts, [f.name]: e.target.value })}
              rows={f.rows}
              spellCheck={false}
              aria-describedby={`help-${f.name}`}
            />
            <span id={`help-${f.name}`} className="help">
              {f.help}
            </span>
          </label>
        ))}
        <button type="submit" disabled={loading}>
          {loading ? "Calculando…" : "Executar"}
        </button>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </form>

      {result && view && (
        <section className="lab-steps" aria-live="polite">
          {result.stages.length > 1 && (
            <ol className="stage-list" aria-label="Etapas">
              {result.stages.map((s, i) => (
                <li key={i} className={i === view.frame.stage ? "is-current" : i < view.frame.stage ? "is-done" : ""}>
                  <span className="stage-number">{i + 1}</span> {s.title}
                </li>
              ))}
            </ol>
          )}

          <div className="step-nav">
            <button type="button" onClick={() => setIndex(0)} disabled={view.index === 0} aria-label="Início">
              ⏮
            </button>
            <button type="button" onClick={() => setIndex(view.index - 1)} disabled={view.index === 0}>
              ← Anterior
            </button>
            <span className="step-count">{progressLabel(result, view)}</span>
            <button type="button" onClick={() => setIndex(view.index + 1)} disabled={view.index === view.last}>
              Próximo →
            </button>
            <button
              type="button"
              onClick={() => setIndex(view.last)}
              disabled={view.index === view.last}
              aria-label="Fim"
            >
              ⏭
            </button>
          </div>
          <input
            type="range"
            min={0}
            max={view.last}
            value={view.index}
            onChange={(e) => setIndex(Number(e.target.value))}
            aria-label="Passo"
          />

          <div className="stage-card">
            <p className="step-kicker">
              {result.stages.length > 1 ? `Etapa ${view.frame.stage + 1}: ` : ""}
              {view.stage.title}
            </p>
            <Html md={view.stage.text} className="stage-text" />
          </div>

          {/* key = quadro: remonta a cada passo para as animações repetirem. */}
          <div className="step-op" key={`op-${view.index}`}>
            <p className="step-kicker">{view.frame.step ? "Operação" : "Ponto de partida"}</p>
            {view.frame.step ? (
              <>
                <Tex display>{stepToLatex(view.frame.step, view.stage.factors)}</Tex>
                <p className="step-note">{view.frame.step.note}</p>
              </>
            ) : (
              <p className="step-note">
                {view.stage.steps.length === 0
                  ? "Nada a fazer nesta etapa: a matriz já está na forma pedida."
                  : "Use ← e → (ou os botões) para ver cada operação."}
              </p>
            )}
          </div>

          {view.stage.factors ? (
            <div className="product-view" key={`p-${view.index}`}>
              <MatrixView
                matrix={view.stage.factors[0]}
                rowLabels={false}
                highlightRows={view.frame.step?.entry ? [view.frame.step.entry[0]] : []}
                label="fator da esquerda"
              />
              <span className="product-op" aria-hidden="true">
                <Tex>{"\\cdot"}</Tex>
              </span>
              <MatrixView
                matrix={view.stage.factors[1]}
                rowLabels={false}
                highlightCols={view.frame.step?.entry ? [view.frame.step.entry[1]] : []}
                label="fator da direita"
              />
              <span className="product-op" aria-hidden="true">
                <Tex>{"="}</Tex>
              </span>
              <MatrixView
                matrix={view.matrix}
                rowLabels={false}
                revealed={view.revealed}
                focus={view.frame.step?.entry ?? null}
                label="produto"
              />
            </div>
          ) : (
            <MatrixView
              key={`matrix-${view.index}`}
              matrix={view.matrix}
              highlightRows={view.frame.step ? changedRows(view.frame.step) : []}
              pivot={view.frame.step?.pivot ?? null}
            />
          )}

          {view.index === view.last && (
            <div className="lab-result">
              <p className="step-kicker">Conclusão</p>
              <Html md={result.conclusion} />
              {result.inverse && (
                <>
                  <p>
                    <Tex>{"A^{-1}"}</Tex> =
                  </p>
                  <MatrixView matrix={result.inverse} label="inversa" rowLabels={false} />
                </>
              )}
            </div>
          )}
        </section>
      )}
    </div>
  );
}

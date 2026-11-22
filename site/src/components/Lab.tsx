import { useCallback, useEffect, useState } from "react";
import { ApiError, DEFAULT_API_URL, runLab } from "../lib/lab/api";
import { changedRows, navigate, stepToLatex, summary, viewAt } from "../lib/lab/steps";
import type { LabResult } from "../lib/lab/types";
import {
  decodeMatrixParam,
  encodeMatrixParam,
  type MatrixJson,
  matrixToText,
  MatrixTextError,
  parseMatrixText,
} from "../lib/matrix-text";
import { isLabAlgorithm, LAB_ALGORITHMS, type LabAlgorithm } from "../lib/lab/algorithms";
import { MatrixView } from "./MatrixView";
import { Tex } from "./Tex";

const LABELS: Record<LabAlgorithm, string> = {
  escalonamento: "Escalonamento (Gauss)",
  rref: "Forma escalonada reduzida (Gauss-Jordan)",
  posto: "Posto",
  "inversa-gauss-jordan": "Inversa (Gauss-Jordan)",
};

const DEFAULT_TEXT = "1 2 1 | 3\n2 5 -1 | -4\n3 -2 -1 | 5";
const API_URL = import.meta.env.PUBLIC_API_URL || DEFAULT_API_URL;

export default function Lab() {
  const [text, setText] = useState(DEFAULT_TEXT);
  const [alg, setAlg] = useState<LabAlgorithm>("rref");
  const [result, setResult] = useState<LabResult | null>(null);
  const [index, setIndex] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const run = useCallback(async (source: string, algorithm: LabAlgorithm) => {
    setError(null);
    let matrix: MatrixJson;
    try {
      matrix = parseMatrixText(source);
    } catch (exc) {
      setError(exc instanceof MatrixTextError ? exc.message : String(exc));
      return;
    }
    setLoading(true);
    try {
      const r = await runLab(API_URL, algorithm, matrix);
      setResult(r);
      setIndex(0);
      const params = new URLSearchParams({ alg: algorithm, m: encodeMatrixParam(matrix) });
      window.history.replaceState(null, "", `?${params.toString()}`);
    } catch (exc) {
      setResult(null);
      setError(exc instanceof ApiError ? exc.message : String(exc));
    } finally {
      setLoading(false);
    }
  }, []);

  // Matriz vinda da URL (link "Abrir no laboratório" das aulas).
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const a = params.get("alg");
    const m = params.get("m");
    const algorithm: LabAlgorithm = a && isLabAlgorithm(a) ? a : "rref";
    setAlg(algorithm);
    if (!m) return;
    try {
      const source = matrixToText(decodeMatrixParam(m));
      setText(source);
      void run(source, algorithm);
    } catch (exc) {
      setError(`matriz da URL inválida: ${(exc as Error).message}`);
    }
  }, [run]);

  useEffect(() => {
    if (!result) return;
    const onKey = (e: KeyboardEvent) => {
      const t = e.target;
      if (t instanceof HTMLTextAreaElement || t instanceof HTMLSelectElement || t instanceof HTMLInputElement) {
        return;
      }
      const next = navigate(e.key, index, result.steps.length);
      if (next !== null) {
        e.preventDefault();
        setIndex(next);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [result, index]);

  const view = result ? viewAt(result, index) : null;

  return (
    <div className="lab">
      <form
        className="lab-input"
        onSubmit={(e) => {
          e.preventDefault();
          void run(text, alg);
        }}
      >
        <label>
          Algoritmo
          <select value={alg} onChange={(e) => setAlg(e.target.value as LabAlgorithm)}>
            {LAB_ALGORITHMS.map((a) => (
              <option key={a} value={a}>
                {LABELS[a]}
              </option>
            ))}
          </select>
        </label>
        <label>
          Matriz
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={6}
            spellCheck={false}
            aria-describedby="matrix-help"
          />
        </label>
        <p id="matrix-help" className="help">
          Uma linha por linha da matriz, entradas separadas por espaço, frações como <code>3/2</code> e{" "}
          <code>|</code> antes da coluna dos termos independentes.
        </p>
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
          <div className="step-nav">
            <button type="button" onClick={() => setIndex(0)} disabled={view.index === 0} aria-label="Início">
              ⏮
            </button>
            <button type="button" onClick={() => setIndex(view.index - 1)} disabled={view.index === 0}>
              ← Anterior
            </button>
            <span className="step-count">
              {view.index === 0 ? "Matriz inicial" : `Passo ${view.index} de ${view.total}`}
            </span>
            <button type="button" onClick={() => setIndex(view.index + 1)} disabled={view.index === view.total}>
              Próximo →
            </button>
            <button
              type="button"
              onClick={() => setIndex(view.total)}
              disabled={view.index === view.total}
              aria-label="Fim"
            >
              ⏭
            </button>
          </div>
          <input
            type="range"
            min={0}
            max={view.total}
            value={view.index}
            onChange={(e) => setIndex(Number(e.target.value))}
            aria-label="Passo"
          />

          {/* key = passo: remonta a cada passo para as animações repetirem. */}
          <div className="step-op" key={`op-${view.index}`}>
            <p className="step-kicker">{view.step ? "Operação" : "Início"}</p>
            {view.step ? (
              <>
                <Tex display>{stepToLatex(view.step)}</Tex>
                <p className="step-note">{view.step.note}</p>
              </>
            ) : (
              <p className="step-note">
                {view.total === 0
                  ? "A matriz já está na forma pedida: nenhuma operação é necessária."
                  : "Use ← e → (ou os botões) para ver cada operação elementar."}
              </p>
            )}
          </div>

          <MatrixView
            key={`matrix-${view.index}`}
            matrix={view.matrix}
            highlightRows={view.step ? changedRows(view.step) : []}
            pivot={view.step?.pivot ?? null}
          />

          {view.index === view.total && (
            <div className="lab-result">
              <p>{summary(result)}</p>
              {result.inverse && (
                <>
                  <p>
                    <Tex>{"A^{-1}"}</Tex> =
                  </p>
                  <MatrixView matrix={result.inverse} label="inversa" />
                </>
              )}
            </div>
          )}
        </section>
      )}
    </div>
  );
}

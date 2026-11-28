import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ApiClient, ApiError, browserStorage, type AttemptResult, type Exercise, type Solution } from "../lib/api/client";
import { AnswerError, answerFields, buildAnswer, isVisible, type FieldSpec, type Fields } from "../lib/exercises/answer";
import { labHref } from "../lib/exercises/solution";
import { renderStatement } from "../lib/exercises/statement";
import { DEFAULT_API_URL } from "../lib/lab/api";
import { difficultyFromQuery } from "../lib/recommendation";
import { loginHref } from "../lib/session";
import RecommendationCard from "./RecommendationCard";

const API_URL = import.meta.env.PUBLIC_API_URL || DEFAULT_API_URL;
const DIFICULDADES = ["", "Fácil", "Médio", "Difícil"];

interface Props {
  slug: string;
  base: string;
}

function label(ex: Exercise): string {
  if (ex.fonte) {
    const lista = ex.fonte.arquivo.replace(/\.md$/, "").replace(/\s*-\s.*$/, "");
    return `${lista}, questão ${ex.fonte.questao}`;
  }
  return `Gerado · ${DIFICULDADES[ex.dificuldade]}`;
}

function Field({ spec, value, onChange }: { spec: FieldSpec; value: string; onChange: (v: string) => void }) {
  const id = `campo-${spec.name}`;
  const choice = (options: [string, string][]) => (
    <fieldset className="choice">
      <legend>{spec.label}</legend>
      {options.map(([v, text]) => (
        <label key={v}>
          <input type="radio" name={id} value={v} checked={value === v} onChange={() => onChange(v)} />
          {text}
        </label>
      ))}
    </fieldset>
  );
  if (spec.kind === "kind") return choice([["SPD", "SPD"], ["SPI", "SPI"], ["SI", "SI"]]);
  if (spec.kind === "yesno") return choice([["sim", "Sim"], ["nao", "Não"]]);
  if (spec.kind === "self") return choice([["sim", "Acertei"], ["nao", "Errei"]]);
  const multiline = spec.kind === "matrix" || spec.kind === "vectors";
  return (
    <label htmlFor={id}>
      {spec.label}
      {multiline ? (
        <textarea id={id} rows={spec.kind === "matrix" ? 4 : 3} spellCheck={false} value={value} onChange={(e) => onChange(e.target.value)} />
      ) : (
        <input
          id={id}
          inputMode={spec.kind === "int" ? "numeric" : undefined}
          spellCheck={false}
          value={value}
          onChange={(e) => onChange(e.target.value)}
        />
      )}
      {spec.help && <span className="help">{spec.help}</span>}
    </label>
  );
}

export default function Practice({ slug, base }: Props) {
  const [api] = useState(() => new ApiClient(browserStorage(), API_URL));
  const [exercises, setExercises] = useState<Exercise[] | null>(null);
  const [hasGenerator, setHasGenerator] = useState(false);
  const [current, setCurrent] = useState<Exercise | null>(null);
  const [fields, setFields] = useState<Fields>({});
  const [result, setResult] = useState<AttemptResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [solution, setSolution] = useState<Solution | null>(null);
  const [loadingSolution, setLoadingSolution] = useState(false);
  // Viu a resolução antes de responder: a tentativa vai com `dicas_usadas = 1`.
  const sawSolution = useRef(false);
  // `?dificuldade=` vem do link de uma recomendação (REVISAR, DIAGNOSTICAR).
  const [dificuldade, setDificuldade] = useState(() => difficultyFromQuery(window.location.search) ?? 1);
  const started = useRef(Date.now());

  const fail = (exc: unknown) => setError(exc instanceof ApiError ? exc.message : String(exc));

  useEffect(() => {
    if (!api.loggedIn) return;
    // Na ordem das listas (q4a, q4b… q10a), não por dificuldade.
    const byQuestion = (a: Exercise, b: Exercise) => a.id.localeCompare(b.id, "pt-BR", { numeric: true });
    api.exercises(slug, "vault").then((xs) => setExercises([...xs].sort(byQuestion)), fail);
    api.graph().then((g) => setHasGenerator(!!g.nodes.find((n) => n.slug === slug)?.gerador), fail);
  }, [api, slug]);

  const open = useCallback((ex: Exercise) => {
    setCurrent(ex);
    setFields({});
    setResult(null);
    setError(null);
    setSolution(null);
    sawSolution.current = false;
    started.current = Date.now();
  }, []);

  const specs = useMemo(() => (current ? answerFields(current) : []), [current]);
  const statement = useMemo(() => (current ? renderStatement(current.enunciado_md) : ""), [current]);
  const solutionHtml = useMemo(() => (solution ? renderStatement(solution.resolucao_md) : ""), [solution]);
  const solutionLab = solution ? labHref(base, solution.lab) : null;

  if (!api.loggedIn) {
    return (
      <div className="notice">
        Para resolver exercícios e guardar o seu progresso, <a href={loginHref(base, window.location.pathname)}>entre na sua conta</a>.
      </div>
    );
  }

  async function generate(nivel: number = dificuldade) {
    setBusy(true);
    try {
      open(await api.generate(slug, nivel));
    } catch (exc) {
      fail(exc);
    } finally {
      setBusy(false);
    }
  }

  async function submit(e: React.SyntheticEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!current) return;
    setError(null);
    let resposta: Record<string, unknown>;
    try {
      resposta = buildAnswer(current, fields);
    } catch (exc) {
      setError(exc instanceof AnswerError ? exc.message : String(exc));
      return;
    }
    setBusy(true);
    try {
      const seconds = Math.round((Date.now() - started.current) / 1000);
      setResult(await api.attempt(current.id, resposta, Math.min(seconds, 86_400), sawSolution.current ? 1 : 0));
    } catch (exc) {
      fail(exc);
    } finally {
      setBusy(false);
    }
  }

  async function showSolution() {
    if (!current) return;
    // Só conta como dica se o aluno ainda não respondeu (ou vai tentar de novo).
    if (!result || !result.correto) sawSolution.current = true;
    setLoadingSolution(true);
    try {
      setSolution(await api.solution(current.id));
    } catch (exc) {
      fail(exc);
    } finally {
      setLoadingSolution(false);
    }
  }

  /** REVISAR no próprio conceito: com gerador, um exercício mais simples; sem, a lista. */
  function practiceEasier(nivel: number) {
    setDificuldade(nivel);
    if (hasGenerator) void generate(nivel);
    else setCurrent(null);
  }

  return (
    <div className="practice">
      <aside className="practice-list" aria-label="Exercícios">
        {hasGenerator && (
          <div className="practice-generate">
            <label htmlFor="gen-dif">Gerar exercício novo</label>
            <div className="practice-generate-row">
              <select id="gen-dif" value={dificuldade} onChange={(e) => setDificuldade(Number(e.target.value))}>
                <option value={1}>Fácil</option>
                <option value={2}>Médio</option>
                <option value={3}>Difícil</option>
              </select>
              <button type="button" className="btn-primary" onClick={() => generate()} disabled={busy}>
                Gerar
              </button>
            </div>
          </div>
        )}
        <h2>Das listas</h2>
        {exercises === null && !error && <p className="help">Carregando…</p>}
        {exercises?.length === 0 && <p className="help">Nenhuma questão das listas para este conceito.</p>}
        <ol>
          {exercises?.map((ex) => (
            <li key={ex.id}>
              <button
                type="button"
                className={current?.id === ex.id ? "practice-item is-current" : "practice-item"}
                onClick={() => open(ex)}
              >
                <span>{label(ex)}</span>
                {ex.tipo === "aberta" && <span className="pill">aberta</span>}
              </button>
            </li>
          ))}
        </ol>
      </aside>

      <section className="practice-main" aria-live="polite">
        {!current && error && (
          // Falha antes de abrir um exercício (API fora do ar, sessão expirada): sem isto a página ficava vazia.
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {!current && !error && (
          <p className="help">
            Escolha uma questão das listas{hasGenerator ? " ou gere um exercício novo" : ""}.
          </p>
        )}
        {current && (
          <form className="exercise" onSubmit={submit} key={current.id}>
            <p className="eyebrow">{label(current)}</p>
            <div className="exercise-statement" dangerouslySetInnerHTML={{ __html: statement }} />
            {current.tipo === "aberta" && (
              <p className="help">Questão aberta: resolva no papel, confira e diga se acertou.</p>
            )}
            <div className="exercise-fields">
              {specs
                .filter((s) => isVisible(s, fields))
                .map((s) => (
                  <Field key={s.name} spec={s} value={fields[s.name] ?? ""} onChange={(v) => setFields({ ...fields, [s.name]: v })} />
                ))}
            </div>
            <div className="exercise-actions">
              {!result && (
                <button type="submit" disabled={busy}>
                  {busy ? "Corrigindo…" : current.tipo === "aberta" ? "Registrar" : "Corrigir"}
                </button>
              )}
              {current.tipo === "computavel" && !solution && (
                <button type="button" className="btn-outline" onClick={showSolution} disabled={loadingSolution}>
                  {loadingSolution ? "Carregando…" : "Ver resolução"}
                </button>
              )}
            </div>
            {solution && (
              <div className="solution" role="region" aria-label="Resolução">
                <p className="solution-title">Resolução</p>
                <div className="exercise-statement" dangerouslySetInnerHTML={{ __html: solutionHtml }} />
                {solutionLab && (
                  <div className="verdict-actions">
                    <a className="btn btn-primary" href={solutionLab}>
                      Resolver no laboratório, passo a passo
                    </a>
                  </div>
                )}
                {!result && <p className="help">Ver a resolução antes de responder fica registrado na tentativa.</p>}
              </div>
            )}
            {error && (
              <p className="error" role="alert">
                {error}
              </p>
            )}
            {result && (
              <div className={result.correto ? "verdict is-right" : "verdict is-wrong"} role="status">
                <p className="verdict-title">{result.correto ? "Certo!" : "Ainda não"}</p>
                {!result.autoavaliada && <p>{result.feedback}</p>}
                {!result.correto && result.nota_parcial !== null && result.nota_parcial > 0 && (
                  <p className="help">Nota parcial: {Math.round(result.nota_parcial * 100)}%.</p>
                )}
                <div className="verdict-actions">
                  {!result.correto && (
                    <button type="button" onClick={() => setResult(null)}>
                      Tentar de novo
                    </button>
                  )}
                  {current.origem === "gerado" && (
                    <button type="button" className="btn-primary" onClick={() => generate()} disabled={busy}>
                      Outro exercício
                    </button>
                  )}
                </div>
              </div>
            )}
            {result && (
              <RecommendationCard
                key={result.id}
                rec={result.recomendacao}
                api={api}
                base={base}
                currentSlug={slug}
                onPracticeHere={practiceEasier}
              />
            )}
          </form>
        )}
      </section>
    </div>
  );
}

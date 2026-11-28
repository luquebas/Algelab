/**
 * Cliente da API para as páginas com login (exercícios, progresso).
 *
 * A sessão é o token JWT guardado no localStorage em `TOKEN_KEY` (o mesmo que
 * `completed-lessons.ts` lê). Uma resposta 401 apaga o token: a sessão expirou.
 */

import { TOKEN_KEY, type StorageLike } from "../completed-lessons";
import { ApiError, DEFAULT_API_URL, errorMessage } from "../lab/api";
import type { LabInput } from "../lab/types";

export { ApiError, TOKEN_KEY };

type FetchLike = (url: string, init?: RequestInit) => Promise<Response>;

export interface User {
  id: string;
  email: string;
  nome: string;
}

export interface ConceptInfo {
  slug: string;
  titulo: string;
  bloco: number;
  ordem: number;
  nota: string;
  algoritmo: string | null;
  gerador: boolean;
}

export interface Graph {
  nodes: ConceptInfo[];
  edges: { prereq_slug: string; concept_slug: string; peso: number }[];
  order: string[];
}

export interface Exercise {
  id: string;
  concept_slug: string;
  dificuldade: number;
  tipo: "computavel" | "aberta";
  enunciado_md: string;
  enunciado: { op: string; partes?: string[]; variables?: string[]; matrix?: unknown } | null;
  origem: "vault" | "gerado";
  fonte: { arquivo: string; questao: string } | null;
}

/** Resposta de `GET /exercises/{id}/resolucao`. */
export interface Solution {
  exercise_id: string;
  /** Gabarito em Markdown com LaTeX (mesmo formato dos enunciados). */
  resolucao_md: string;
  /** Algoritmo e entrada do laboratório que resolvem o exercício passo a passo. */
  lab: { algoritmo: string; input: LabInput } | null;
}

export interface AttemptResult {
  id: number;
  exercise_id: string;
  concept_slug: string;
  correto: boolean;
  nota_parcial: number | null;
  autoavaliada: boolean;
  feedback: string;
  error_step: number | null;
  error_concept: string | null;
  recomendacao: Recommendation;
}

export type RecommendationKind = "voltar" | "diagnosticar" | "revisar" | "avancar";

/** Recomendação registrada no servidor (docs/recomendacao.md, seção 2). */
export interface Recommendation {
  id: number;
  kind: RecommendationKind;
  concept_slug: string;
  titulo: string;
  reason: string;
  dificuldade: number | null;
  quantidade: number | null;
  created_at: string;
  aceita: boolean | null;
}

export type Level = "sem_dados" | "fraco" | "em_progresso" | "dominado";

export interface ConceptProgress {
  slug: string;
  titulo: string;
  bloco: number;
  ordem: number;
  tentativas: number;
  acertos: number;
  score: number;
  evidence: number;
  level: Level;
}

function safe<T>(fn: () => T, fallback: T): T {
  try {
    return fn();
  } catch {
    return fallback;
  }
}

export class ApiClient {
  private readonly base: string;

  constructor(
    private readonly storage: StorageLike | null,
    apiUrl: string = DEFAULT_API_URL,
    private readonly fetchImpl: FetchLike = (u, i) => fetch(u, i),
  ) {
    this.base = apiUrl.replace(/\/+$/, "");
  }

  get token(): string | null {
    return this.storage ? safe(() => this.storage!.getItem(TOKEN_KEY), null) : null;
  }

  get loggedIn(): boolean {
    return this.token !== null;
  }

  logout(): void {
    if (this.storage) safe(() => this.storage!.removeItem(TOKEN_KEY), undefined);
  }

  private async request<T>(method: string, path: string, init: { json?: unknown; form?: URLSearchParams } = {}): Promise<T> {
    const headers: Record<string, string> = {};
    if (this.token) headers.Authorization = `Bearer ${this.token}`;
    let body: BodyInit | undefined;
    if (init.json !== undefined) {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(init.json);
    } else if (init.form) {
      body = init.form;
    }
    let res: Response;
    try {
      res = await this.fetchImpl(`${this.base}${path}`, { method, headers, body });
    } catch {
      throw new ApiError(`não foi possível falar com a API em ${this.base} (ela está rodando?)`, null);
    }
    const data: unknown = res.status === 204 ? null : await res.json().catch(() => null);
    if (!res.ok) {
      if (res.status === 401) this.logout();
      throw new ApiError(errorMessage(data, res.status), res.status);
    }
    return data as T;
  }

  async register(nome: string, email: string, senha: string): Promise<User> {
    return this.request<User>("POST", "/auth/register", { json: { nome, email, senha } });
  }

  /** Entra e guarda o token. */
  async login(email: string, senha: string): Promise<User> {
    const form = new URLSearchParams({ username: email, password: senha });
    const { access_token } = await this.request<{ access_token: string }>("POST", "/auth/login", { form });
    if (!this.storage || !safe(() => (this.storage!.setItem(TOKEN_KEY, access_token), true), false)) {
      throw new ApiError("o navegador não deixou guardar a sessão (janela privada?)", null);
    }
    return this.me();
  }

  me(): Promise<User> {
    return this.request<User>("GET", "/me");
  }

  graph(): Promise<Graph> {
    return this.request<Graph>("GET", "/concepts/graph");
  }

  exercises(slug: string, origem?: "vault" | "gerado"): Promise<Exercise[]> {
    const q = origem ? `?origem=${origem}` : "";
    return this.request<Exercise[]>("GET", `/concepts/${encodeURIComponent(slug)}/exercises${q}`);
  }

  generate(slug: string, dificuldade: number): Promise<Exercise> {
    return this.request<Exercise>(
      "POST",
      `/concepts/${encodeURIComponent(slug)}/exercises/gerar?dificuldade=${dificuldade}`,
    );
  }

  solution(exerciseId: string): Promise<Solution> {
    return this.request<Solution>("GET", `/exercises/${encodeURIComponent(exerciseId)}/resolucao`);
  }

  /** `dicasUsadas`: 1 se o aluno viu a resolução antes de responder. */
  attempt(exerciseId: string, resposta: Record<string, unknown>, duracaoS?: number, dicasUsadas = 0): Promise<AttemptResult> {
    return this.request<AttemptResult>("POST", "/attempts", {
      json: { exercise_id: exerciseId, resposta, duracao_s: duracaoS, dicas_usadas: dicasUsadas },
    });
  }

  progress(): Promise<ConceptProgress[]> {
    return this.request<ConceptProgress[]>("GET", "/me/progress");
  }

  recommendations(): Promise<{ atual: Recommendation; historico: Recommendation[] }> {
    return this.request("GET", "/me/recommendations");
  }

  /** Registra se o usuário seguiu a recomendação. */
  answerRecommendation(id: number, aceita: boolean): Promise<Recommendation> {
    return this.request<Recommendation>("PUT", `/me/recommendations/${id}`, { json: { aceita } });
  }
}

/** localStorage, ou `null` se o navegador não deixa usar (janela privada, bloqueio). */
export function browserStorage(): StorageLike | null {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

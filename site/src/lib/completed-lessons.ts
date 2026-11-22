/**
 * Aulas concluídas pelo usuário.
 *
 * Com sessão (token da API no localStorage), a marcação vai para `PUT/DELETE /me/aulas/{n}`
 * e alimenta a recomendação. Sem sessão, fica no navegador; ao entrar, o que estava
 * guardado localmente sobe para a API uma vez (`syncLocal`).
 */

import { ApiError, DEFAULT_API_URL, errorMessage } from "./lab/api";

/** Token JWT da sessão (o login da fase 4 grava aqui). */
export const TOKEN_KEY = "algelab-token";
/** Aulas concluídas guardadas só neste navegador (sem sessão). */
export const LOCAL_KEY = "algelab-aulas-concluidas";

export const MAX_AULA = 99;

export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

type FetchLike = (url: string, init?: RequestInit) => Promise<Response>;

const isAula = (x: unknown): x is number => Number.isInteger(x) && (x as number) >= 1 && (x as number) <= MAX_AULA;

/** Lista guardada no navegador → números de aula válidos, ordenados e sem repetição. */
export function parseLocal(raw: string | null): number[] {
  if (!raw) return [];
  try {
    const data: unknown = JSON.parse(raw);
    return Array.isArray(data) ? [...new Set(data.filter(isAula))].sort((a, b) => a - b) : [];
  } catch {
    return [];
  }
}

/** Marca (`done = true`) ou desmarca uma aula, sem mutar a lista. */
export function toggle(aulas: readonly number[], aula: number, done: boolean): number[] {
  const set = new Set(aulas);
  if (done) set.add(aula);
  else set.delete(aula);
  return [...set].sort((a, b) => a - b);
}

/** Aulas marcadas no navegador que ainda não estão na API. */
export function pendingUpload(local: readonly number[], remote: readonly number[]): number[] {
  const r = new Set(remote);
  return local.filter((a) => !r.has(a));
}

function safe<T>(fn: () => T, fallback: T): T {
  try {
    return fn();
  } catch {
    return fallback;
  }
}

export class CompletedLessons {
  constructor(
    private readonly storage: StorageLike | null,
    private readonly apiUrl: string = DEFAULT_API_URL,
    private readonly fetchImpl: FetchLike = (u, i) => fetch(u, i),
  ) {}

  get token(): string | null {
    return this.storage ? safe(() => this.storage!.getItem(TOKEN_KEY), null) : null;
  }

  private local(): number[] {
    return this.storage ? parseLocal(safe(() => this.storage!.getItem(LOCAL_KEY), null)) : [];
  }

  private saveLocal(aulas: number[]): void {
    if (!this.storage) return;
    safe(() => {
      if (aulas.length) this.storage!.setItem(LOCAL_KEY, JSON.stringify(aulas));
      else this.storage!.removeItem(LOCAL_KEY);
    }, undefined);
  }

  private async request(method: string, path: string): Promise<Response> {
    const res = await this.fetchImpl(`${this.apiUrl}${path}`, {
      method,
      headers: { Authorization: `Bearer ${this.token}` },
    });
    if (!res.ok) {
      const body: unknown = await res.json().catch(() => null);
      throw new ApiError(errorMessage(body, res.status), res.status);
    }
    return res;
  }

  /** Aulas concluídas: da API com sessão, do navegador sem. */
  async list(): Promise<number[]> {
    if (!this.token) return this.local();
    const data = (await (await this.request("GET", "/me/aulas")).json()) as { aula: number }[];
    return data.map((d) => d.aula).filter(isAula).sort((a, b) => a - b);
  }

  async set(aula: number, done: boolean): Promise<number[]> {
    if (!isAula(aula)) throw new RangeError(`aula inválida: ${aula}`);
    if (!this.token) {
      const next = toggle(this.local(), aula, done);
      this.saveLocal(next);
      return next;
    }
    await this.request(done ? "PUT" : "DELETE", `/me/aulas/${aula}`);
    return this.list();
  }

  /** Com sessão: sobe as marcações feitas sem login e limpa a cópia local. */
  async syncLocal(): Promise<number[]> {
    if (!this.token) return this.local();
    const remote = await this.list();
    const pending = pendingUpload(this.local(), remote);
    for (const aula of pending) await this.request("PUT", `/me/aulas/${aula}`);
    this.saveLocal([]);
    return pending.length ? this.list() : remote;
  }
}

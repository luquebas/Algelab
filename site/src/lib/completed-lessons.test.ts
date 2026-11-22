import { describe, expect, it } from "vitest";
import {
  CompletedLessons,
  LOCAL_KEY,
  parseLocal,
  pendingUpload,
  type StorageLike,
  TOKEN_KEY,
  toggle,
} from "./completed-lessons";

function memoryStorage(initial: Record<string, string> = {}): StorageLike & { data: Record<string, string> } {
  const data = { ...initial };
  return {
    data,
    getItem: (k) => data[k] ?? null,
    setItem: (k, v) => void (data[k] = v),
    removeItem: (k) => void delete data[k],
  };
}

/** API falsa de /me/aulas, guardando o estado num Set. */
function fakeApi(start: number[] = [], { failWith }: { failWith?: number } = {}) {
  const done = new Set(start);
  const calls: string[] = [];
  const fetchImpl = async (url: string, init?: RequestInit) => {
    const method = init?.method ?? "GET";
    const path = url.replace("http://api", "");
    calls.push(`${method} ${path}`);
    if ((init?.headers as Record<string, string>)?.Authorization !== "Bearer tok") {
      return new Response(JSON.stringify({ detail: "Não autenticado" }), { status: 401 });
    }
    if (failWith) return new Response(JSON.stringify({ detail: "Aula não encontrada" }), { status: failWith });
    const m = /^\/me\/aulas\/(\d+)$/.exec(path);
    if (m && method === "PUT") done.add(Number(m[1]));
    if (m && method === "DELETE") done.delete(Number(m[1]));
    if (method === "DELETE") return new Response(null, { status: 204 });
    const body = [...done].sort((a, b) => a - b).map((aula) => ({ aula, concluida_em: "x", conceitos: [] }));
    return new Response(JSON.stringify(m ? body[0] : body), { status: 200 });
  };
  return { done, calls, fetchImpl };
}

describe("funções puras", () => {
  it("parseLocal aceita só números de aula válidos", () => {
    expect(parseLocal(null)).toEqual([]);
    expect(parseLocal("lixo")).toEqual([]);
    expect(parseLocal('{"a":1}')).toEqual([]);
    expect(parseLocal("[4, 1, 4, 0, 100, 2.5, \"3\", 15]")).toEqual([1, 4, 15]);
  });

  it("toggle marca e desmarca sem mutar a lista", () => {
    const base = [1, 4];
    expect(toggle(base, 2, true)).toEqual([1, 2, 4]);
    expect(toggle(base, 4, false)).toEqual([1]);
    expect(toggle(base, 4, true)).toEqual([1, 4]);
    expect(base).toEqual([1, 4]);
  });

  it("pendingUpload: só o que falta na API", () => {
    expect(pendingUpload([1, 2, 5], [2, 3])).toEqual([1, 5]);
    expect(pendingUpload([], [1])).toEqual([]);
  });
});

describe("sem sessão: guarda no navegador", () => {
  it("marca, lista e desmarca", async () => {
    const storage = memoryStorage();
    const c = new CompletedLessons(storage, "http://api", async () => {
      throw new Error("não deveria chamar a API sem login");
    });
    expect(await c.list()).toEqual([]);
    expect(await c.set(4, true)).toEqual([4]);
    expect(await c.set(1, true)).toEqual([1, 4]);
    expect(JSON.parse(storage.data[LOCAL_KEY]!)).toEqual([1, 4]);
    expect(await c.set(4, false)).toEqual([1]);
    expect(await c.set(1, false)).toEqual([]);
    expect(storage.data[LOCAL_KEY]).toBeUndefined();
  });

  it("navegador sem localStorage (janela privada) não quebra", async () => {
    const broken: StorageLike = {
      getItem: () => {
        throw new Error("bloqueado");
      },
      setItem: () => {
        throw new Error("bloqueado");
      },
      removeItem: () => {
        throw new Error("bloqueado");
      },
    };
    const c = new CompletedLessons(broken);
    expect(await c.list()).toEqual([]);
    await expect(c.set(2, true)).resolves.toEqual([2]);
    expect(await new CompletedLessons(null).list()).toEqual([]);
  });

  it("rejeita número de aula inválido", async () => {
    await expect(new CompletedLessons(memoryStorage()).set(0, true)).rejects.toThrow(RangeError);
  });
});

describe("com sessão: usa a API", () => {
  it("marca e desmarca via PUT/DELETE /me/aulas", async () => {
    const api = fakeApi([1]);
    const c = new CompletedLessons(memoryStorage({ [TOKEN_KEY]: "tok" }), "http://api", api.fetchImpl);
    expect(await c.list()).toEqual([1]);
    expect(await c.set(4, true)).toEqual([1, 4]);
    expect(await c.set(1, false)).toEqual([4]);
    expect(api.calls).toContain("PUT /me/aulas/4");
    expect(api.calls).toContain("DELETE /me/aulas/1");
  });

  it("sobe as marcações feitas sem login e limpa a cópia local", async () => {
    const api = fakeApi([2]);
    const storage = memoryStorage({ [TOKEN_KEY]: "tok", [LOCAL_KEY]: "[1,2,3]" });
    const c = new CompletedLessons(storage, "http://api", api.fetchImpl);
    expect(await c.syncLocal()).toEqual([1, 2, 3]);
    expect(api.calls.filter((x) => x.startsWith("PUT"))).toEqual(["PUT /me/aulas/1", "PUT /me/aulas/3"]);
    expect(storage.data[LOCAL_KEY]).toBeUndefined();
  });

  it("erro da API vira ApiError com a mensagem do servidor", async () => {
    const api = fakeApi([], { failWith: 404 });
    const c = new CompletedLessons(memoryStorage({ [TOKEN_KEY]: "tok" }), "http://api", api.fetchImpl);
    await expect(c.set(9, true)).rejects.toMatchObject({ message: "Aula não encontrada", status: 404 });
  });
});

describe("global.css: selo de concluída", () => {
  it("o atributo hidden esconde o selo (bug: todo card aparecia como concluído)", async () => {
    const { readFileSync } = await import("node:fs");
    const { fileURLToPath } = await import("node:url");
    const css = readFileSync(fileURLToPath(new URL("../styles/global.css", import.meta.url)), "utf8");
    // .badge-done define display; sem esta regra, [hidden] do navegador perde.
    expect(css).toMatch(/\.badge-done\s*\{[^}]*display:\s*inline-block/);
    expect(css).toMatch(/\.badge-done\[hidden\]\s*\{\s*display:\s*none;?\s*\}/);
  });
});

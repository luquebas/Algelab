import { describe, expect, it, vi } from "vitest";
import { ApiClient, ApiError, TOKEN_KEY } from "./client";

class MemoryStorage {
  data = new Map<string, string>();
  getItem(k: string) {
    return this.data.get(k) ?? null;
  }
  setItem(k: string, v: string) {
    this.data.set(k, v);
  }
  removeItem(k: string) {
    this.data.delete(k);
  }
}

function json(status: number, body: unknown): Response {
  return new Response(body === null ? null : JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("ApiClient", () => {
  it("login guarda o token e manda Bearer nas próximas chamadas", async () => {
    const storage = new MemoryStorage();
    const calls: [string, RequestInit | undefined][] = [];
    const fetchFn = vi.fn(async (url: string, init?: RequestInit) => {
      calls.push([url, init]);
      if (url.endsWith("/auth/login")) return json(200, { access_token: "tok", token_type: "bearer" });
      return json(200, { id: "1", email: "a@b.c", nome: "Ana" });
    });
    const api = new ApiClient(storage, "http://api/", fetchFn);
    const user = await api.login("a@b.c", "senha-forte-1");

    expect(user.nome).toBe("Ana");
    expect(storage.getItem(TOKEN_KEY)).toBe("tok");
    const [loginUrl, loginInit] = calls[0]!;
    expect(loginUrl).toBe("http://api/auth/login"); // barra final removida
    expect(String(loginInit?.body)).toBe("username=a%40b.c&password=senha-forte-1");
    expect((calls[1]![1]?.headers as Record<string, string>).Authorization).toBe("Bearer tok");
  });

  it("401 apaga a sessão", async () => {
    const storage = new MemoryStorage();
    storage.setItem(TOKEN_KEY, "velho");
    const api = new ApiClient(storage, "http://api", async () => json(401, { detail: "Token inválido" }));
    await expect(api.progress()).rejects.toThrow("Token inválido");
    expect(api.loggedIn).toBe(false);
  });

  it("erro de validação vira mensagem legível", async () => {
    const api = new ApiClient(new MemoryStorage(), "http://api", async () =>
      json(422, { detail: [{ msg: "a resposta precisa ser uma matriz 2×2" }] }),
    );
    await expect(api.attempt("x", {})).rejects.toThrow("a resposta precisa ser uma matriz 2×2");
  });

  it("API fora do ar", async () => {
    const api = new ApiClient(new MemoryStorage(), "http://api", async () => {
      throw new TypeError("Failed to fetch");
    });
    const err = await api.me().catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBeNull();
  });

  it("monta as URLs com o slug codificado e os filtros", async () => {
    const urls: string[] = [];
    const api = new ApiClient(new MemoryStorage(), "http://api", async (url) => {
      urls.push(url);
      return json(200, []);
    });
    await api.exercises("rref", "vault");
    await api.generate("matriz-inversa", 2);
    expect(urls).toEqual([
      "http://api/concepts/rref/exercises?origem=vault",
      "http://api/concepts/matriz-inversa/exercises/gerar?dificuldade=2",
    ]);
  });

  it("sem armazenamento, o login avisa em vez de fingir que entrou", async () => {
    const api = new ApiClient(null, "http://api", async () => json(200, { access_token: "t" }));
    await expect(api.login("a@b.c", "x")).rejects.toThrow("janela privada");
  });

  it("logout apaga o token", () => {
    const storage = new MemoryStorage();
    storage.setItem(TOKEN_KEY, "t");
    const api = new ApiClient(storage);
    api.logout();
    expect(api.token).toBeNull();
  });
});

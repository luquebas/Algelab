import { describe, expect, it } from "vitest";
import { loginHref, safeNext } from "./session";

describe("safeNext", () => {
  it("aceita caminhos do site", () => {
    expect(safeNext("/exercicios/rref/", "/x")).toBe("/exercicios/rref/");
  });

  it.each([null, "", "https://outro.site", "//outro.site/x", "/\\outro.site", "javascript:alert(1)"])(
    "recusa %s (redirecionamento aberto)",
    (next) => {
      expect(safeNext(next, "/exercicios/")).toBe("/exercicios/");
    },
  );
});

describe("loginHref", () => {
  it("codifica a página de volta", () => {
    expect(loginHref("/", "/exercicios/rref/?x=1")).toBe("/entrar/?next=%2Fexercicios%2Frref%2F%3Fx%3D1");
  });
});

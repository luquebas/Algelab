import { describe, expect, it } from "vitest";
import { actionLabel, difficultyFromQuery, KIND_LABELS, recommendationHref } from "./recommendation";

describe("recomendação", () => {
  it("link para os exercícios com a dificuldade sugerida", () => {
    expect(recommendationHref("/", { concept_slug: "posto", dificuldade: 1 })).toBe("/exercicios/posto/?dificuldade=1");
    expect(recommendationHref("/algelab", { concept_slug: "gauss", dificuldade: null })).toBe("/algelab/exercicios/gauss/");
  });

  it("texto do botão conforme o tipo", () => {
    const rec = { kind: "diagnosticar" as const, titulo: "Posto", quantidade: 4 };
    expect(actionLabel(rec)).toBe("Fazer 4 exercícios de Posto");
    expect(actionLabel({ kind: "voltar", titulo: "Posto", quantidade: null })).toBe("Ir para Posto");
    expect(actionLabel({ kind: "revisar", titulo: "Posto", quantidade: null }, true)).toBe(
      "Praticar com exercícios mais simples",
    );
  });

  it("todo tipo tem rótulo", () => {
    expect(Object.keys(KIND_LABELS).sort()).toEqual(["avancar", "diagnosticar", "revisar", "voltar"]);
  });

  it("lê a dificuldade da URL", () => {
    expect(difficultyFromQuery("?dificuldade=2")).toBe(2);
    expect(difficultyFromQuery("?dificuldade=7")).toBeNull();
    expect(difficultyFromQuery("?dificuldade=abc")).toBeNull();
    expect(difficultyFromQuery("")).toBeNull();
  });
});

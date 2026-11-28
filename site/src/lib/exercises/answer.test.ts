import { describe, expect, it } from "vitest";
import type { Exercise } from "../api/client";
import { AnswerError, answerFields, buildAnswer, isVisible, variableNames } from "./answer";

function ex(enunciado: Exercise["enunciado"], tipo: Exercise["tipo"] = "computavel"): Exercise {
  return {
    id: "x",
    concept_slug: "rref",
    dificuldade: 1,
    tipo,
    enunciado_md: "",
    enunciado,
    origem: "gerado",
    fonte: null,
  };
}

const M22 = { rows: [["1", "2"], ["3", "4"]], aug: 0 };
const SYS = { rows: [["1", "1", "2"], ["1", "-1", "0"]], aug: 1 };

describe("answerFields", () => {
  it("questão da lista com RREF, posto e nulidade", () => {
    const fields = answerFields(ex({ op: "rref", matrix: M22, partes: ["rref", "posto", "nulidade"] }));
    expect(fields.map((f) => f.name)).toEqual(["matrix", "rank", "nullity"]);
  });

  it("aberta pede autoavaliação", () => {
    expect(answerFields(ex(null, "aberta")).map((f) => f.kind)).toEqual(["self"]);
  });

  it("solução: vetores só aparecem se o sistema não for SI", () => {
    const [, particular] = answerFields(ex({ op: "solucao", matrix: SYS, variables: ["x", "y"] }));
    expect(particular!.label).toContain("x, y");
    expect(isVisible(particular!, { kind: "SI" })).toBe(false);
    expect(isVisible(particular!, { kind: "" })).toBe(false);
    expect(isVisible(particular!, { kind: "SPI" })).toBe(true);
  });

  it("tipo desconhecido", () => {
    expect(() => answerFields(ex({ op: "determinante" }))).toThrow(AnswerError);
  });
});

describe("buildAnswer", () => {
  it("matriz + posto + nulidade", () => {
    const e = ex({ op: "rref", matrix: M22, partes: ["rref", "posto", "nulidade"] });
    expect(buildAnswer(e, { matrix: "1 0\n0 1", rank: "2", nullity: " 0 " })).toEqual({
      matrix: { rows: [["1", "0"], ["0", "1"]], aug: 0 },
      rank: 2,
      nullity: 0,
    });
  });

  it("solução paramétrica com frações e direção", () => {
    const e = ex({ op: "solucao", matrix: SYS, variables: ["x", "y"] });
    expect(buildAnswer(e, { kind: "SPI", particular: "1, 1/2", directions: "-1 1\n" })).toEqual({
      kind: "SPI",
      particular: ["1", "1/2"],
      directions: [["-1", "1"]],
    });
  });

  it("SPD sem direções e SI só com a classificação", () => {
    const e = ex({ op: "solucao", matrix: SYS, variables: ["x", "y"] });
    expect(buildAnswer(e, { kind: "SPD", particular: "1 1", directions: "" })).toEqual({
      kind: "SPD",
      particular: ["1", "1"],
      directions: [],
    });
    expect(buildAnswer(e, { kind: "SI", particular: "lixo" })).toEqual({ kind: "SI" });
  });

  it("inversa: não invertível dispensa a matriz", () => {
    const e = ex({ op: "inversa", matrix: M22 });
    expect(buildAnswer(e, { invertible: "nao", inverse: "" })).toEqual({ invertible: false });
    expect(buildAnswer(e, { invertible: "sim", inverse: "-2 1\n3/2 -1/2" })).toEqual({
      invertible: true,
      inverse: { rows: [["-2", "1"], ["3/2", "-1/2"]], aug: 0 },
    });
  });

  it("autoavaliação", () => {
    expect(buildAnswer(ex(null, "aberta"), { self: "sim" })).toEqual({ self_assessment: true });
    expect(buildAnswer(ex(null, "aberta"), { self: "nao" })).toEqual({ self_assessment: false });
  });

  it.each([
    [{ op: "posto", matrix: M22 }, { rank: "" }, "Preencha"],
    [{ op: "posto", matrix: M22 }, { rank: "2.5" }, "inteiro"],
    [{ op: "classificacao", matrix: SYS }, { kind: "spd" }, "SPD, SPI ou SI"],
    [{ op: "escalonamento", matrix: M22 }, { matrix: "1 2\n3" }, "mesmo formato"],
    [{ op: "solucao", matrix: SYS, variables: ["x", "y"] }, { kind: "SPD", particular: "1" }, "2 valores"],
    [{ op: "solucao", matrix: SYS, variables: ["x", "y"] }, { kind: "SPD", particular: "1 a" }, "escalar inválido"],
  ])("erros legíveis (%#)", (enunciado, fields, msg) => {
    expect(() => buildAnswer(ex(enunciado), fields)).toThrow(msg);
  });
});

describe("variableNames", () => {
  it("usa as incógnitas do enunciado ou x_1, x_2…", () => {
    expect(variableNames(ex({ op: "solucao", matrix: SYS, variables: ["x", "y"] }))).toEqual(["x", "y"]);
    expect(variableNames(ex({ op: "solucao", matrix: SYS }))).toEqual(["x_1", "x_2"]);
  });
});

describe("exercícios das aulas 10–17", () => {
  // Vetores (1, 0, 1) e (0, 1, 1) nas colunas; w = (1, 1, 2) depois da barra.
  const COMB = { rows: [["1", "0", "1"], ["0", "1", "1"], ["1", "1", "2"]], aug: 1 };
  const VS = { rows: [["1", "0"], ["0", "1"], ["1", "1"]], aug: 0 }; // 2 vetores de ℝ³
  const T = { rows: [["1", "1", "0"], ["0", "1", "1"]], aug: 0 }; // T: ℝ³ → ℝ²

  it("combinação linear: coeficientes só se for combinação", () => {
    const e = ex({ op: "combinacao", matrix: COMB });
    const [, coeffs] = answerFields(e);
    expect(coeffs).toMatchObject({ name: "coefficients", length: 2 });
    expect(isVisible(coeffs!, { is_combination: "nao" })).toBe(false);
    expect(buildAnswer(e, { is_combination: "sim", coefficients: "(1, 1)" })).toEqual({
      is_combination: true,
      coefficients: ["1", "1"],
    });
    expect(buildAnswer(e, { is_combination: "nao", coefficients: "" })).toEqual({ is_combination: false });
  });

  it("LI: relação só se for LD, com um coeficiente por vetor", () => {
    const e = ex({ op: "li", matrix: VS });
    expect(buildAnswer(e, { independent: "sim" })).toEqual({ independent: true });
    expect(buildAnswer(e, { independent: "nao", relation: "1 -1" })).toEqual({ independent: false, relation: ["1", "-1"] });
    expect(() => buildAnswer(e, { independent: "nao", relation: "1 2 3" })).toThrow("são 2 valores");
  });

  it("base e núcleo/imagem aceitam lista vazia", () => {
    expect(buildAnswer(ex({ op: "base", matrix: VS }), { dimension: "2", basis: "1 0 1\n0 1 1" })).toEqual({
      dimension: 2,
      basis: [["1", "0", "1"], ["0", "1", "1"]],
    });
    const e = ex({ op: "nucleo-imagem", matrix: T });
    expect(answerFields(e).map((f) => f.length)).toEqual([3, 2]);
    expect(buildAnswer(e, { kernel: "", image: "1 0\n1 1" })).toEqual({ kernel: [], image: [["1", "0"], ["1", "1"]] });
  });

  it("sim/não, vetor imagem e matrizes", () => {
    expect(buildAnswer(ex({ op: "gera", matrix: VS }), { spans: "nao" })).toEqual({ spans: false });
    expect(answerFields(ex({ op: "gera", matrix: VS }))[0]!.label).toBe("Os vetores geram ℝ³?");
    expect(buildAnswer(ex({ op: "injetora", matrix: T }), { injective: "sim" })).toEqual({ injective: true });
    expect(buildAnswer(ex({ op: "imagem-vetor", matrix: T }), { vector: "3, 5" })).toEqual({ vector: ["3", "5"] });
    for (const op of ["matriz-tl", "mudanca-base", "composicao", "matriz-canonica"]) {
      expect(buildAnswer(ex({ op, matrix: M22 }), { matrix: "0 -1\n1 0" })).toEqual({
        matrix: { rows: [["0", "-1"], ["1", "0"]], aug: 0 },
      });
    }
  });

  it("tipo desconhecido", () => {
    expect(() => answerFields(ex({ op: "determinante", matrix: M22 }))).toThrow(AnswerError);
  });
});

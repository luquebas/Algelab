import { describe, expect, it, vi } from "vitest";
import { ALGORITHM_INFO, isLabAlgorithm, LAB_ALGORITHMS } from "./algorithms";
import { ApiError, errorMessage, runLab } from "./api";
import {
  buildLabInput,
  decodeTexts,
  encodeTexts,
  initialTexts,
  InputError,
  parseVectorsText,
  parseVectorText,
} from "./input";
import {
  changedRows,
  clampStep,
  frames,
  navigate,
  productLatex,
  progressLabel,
  stepToLatex,
  viewAt,
} from "./steps";
import type { LabResult, StepJson } from "./types";

const M = (rows: string[][], aug = 0) => ({ rows, aug });

function step(op: StepJson["op"], rows: number[], factor: string | null): StepJson {
  return { op, rows, factor, pivot: [0, 0], matrix: M([["1"]]), note: "" };
}

describe("stepToLatex (notação das aulas, linhas 1-based)", () => {
  it.each([
    [step("swap", [0, 2], null), "L_{1} \\leftrightarrow L_{3}"],
    [step("scale", [1], "1/2"), "L_{2} \\to \\frac{1}{2}L_{2}"],
    [step("scale", [0], "-1"), "L_{1} \\to -L_{1}"],
    [step("scale", [0], "-3/2"), "L_{1} \\to -\\frac{3}{2}L_{1}"],
    [step("add", [1, 0], "-3"), "L_{2} \\to L_{2} - 3L_{1}"],
    [step("add", [2, 1], "1"), "L_{3} \\to L_{3} + L_{2}"],
    [step("add", [2, 1], "-1"), "L_{3} \\to L_{3} - L_{2}"],
    [step("add", [0, 1], "2/3"), "L_{1} \\to L_{1} + \\frac{2}{3}L_{2}"],
  ])("%j", (s, expected) => {
    expect(stepToLatex(s)).toBe(expected);
  });
});

// Aula 17: [S][T] com S = [[1, 3], [2, 5], [7, 9]] e T = [[1, 1], [1, -1]].
const S = M([["1", "3"], ["2", "5"], ["7", "9"]]);
const T = M([["1", "1"], ["1", "-1"]]);
const C = M([["4", "-2"], ["7", "-3"], ["16", "-2"]]);
const product = (i: number, j: number): StepJson => ({
  op: "product",
  rows: [i],
  factor: C.rows[i]![j]!,
  pivot: null,
  entry: [i, j],
  matrix: C,
  note: "",
});

describe("passo de produto", () => {
  it("mostra a conta da entrada c_ij", () => {
    expect(productLatex(product(1, 1), [S, T])).toBe("c_{22} = 2 \\cdot 1 + 5 \\cdot (-1) = -3");
    expect(stepToLatex(product(0, 0), [S, T])).toBe("c_{11} = 1 \\cdot 1 + 3 \\cdot 1 = 4");
    expect(stepToLatex(product(0, 0))).toBe("c_{11} = 4");
    expect(changedRows(product(0, 0))).toEqual([]);
  });
});

describe("changedRows", () => {
  it("permuta muda as duas linhas; as demais só a primeira", () => {
    expect(changedRows(step("swap", [0, 2], null))).toEqual([0, 2]);
    expect(changedRows(step("add", [1, 0], "2"))).toEqual([1]);
    expect(changedRows(step("scale", [2], "2"))).toEqual([2]);
  });
});

const start = M([["2", "4"], ["1", "3"]]);
const steps: StepJson[] = [
  { ...step("scale", [0], "1/2"), matrix: M([["1", "2"], ["1", "3"]]) },
  { ...step("add", [1, 0], "-1"), matrix: M([["1", "2"], ["0", "1"]]) },
  { ...step("add", [0, 1], "-2"), matrix: M([["1", "0"], ["0", "1"]]) },
];
const result: LabResult = {
  algoritmo: "rref",
  input: { matrix: start },
  stages: [{ title: "Escalone e reduza", text: "texto", start, steps, factors: null }],
  steps,
  matrix: M([["1", "0"], ["0", "1"]]),
  conclusion: "Pronto.",
};

const twoStages: LabResult = {
  algoritmo: "matriz-transformacao",
  input: {},
  stages: [
    { title: "Imagens", text: "", start: C, steps: [product(0, 0), product(0, 1)], factors: [S, T] },
    { title: "Coordenadas", text: "", start: M([["9"]]), steps: [], factors: null },
  ],
  steps: [product(0, 0), product(0, 1)],
  matrix: M([["9"]]),
  conclusion: "",
};

describe("navegação por etapas", () => {
  it("cada etapa começa com a apresentação e segue com os passos", () => {
    expect(frames(result).map((f) => f.stepNumber)).toEqual([0, 1, 2, 3]);
    expect(viewAt(result, 0)).toMatchObject({ index: 0, last: 3, matrix: start, revealed: null });
    expect(viewAt(result, 2).matrix).toEqual(M([["1", "2"], ["0", "1"]]));
    expect(viewAt(result, 3).matrix).toEqual(result.matrix);
    expect(frames(twoStages).map((f) => [f.stage, f.stepNumber])).toEqual([
      [0, 0],
      [0, 1],
      [0, 2],
      [1, 0],
    ]);
  });

  it("no produto, as entradas aparecem uma a uma", () => {
    expect(viewAt(twoStages, 0).revealed).toBe(0);
    expect(viewAt(twoStages, 1).revealed).toBe(1);
    expect(viewAt(twoStages, 2).revealed).toBe(2);
    expect(viewAt(twoStages, 3)).toMatchObject({ revealed: null, matrix: M([["9"]]) });
  });

  it("rótulo do progresso", () => {
    expect(progressLabel(result, viewAt(result, 0))).toBe("Início");
    expect(progressLabel(result, viewAt(result, 2))).toBe("Passo 2 de 3");
    expect(progressLabel(twoStages, viewAt(twoStages, 1))).toBe("Etapa 1 de 2 · passo 1 de 2");
    expect(progressLabel(twoStages, viewAt(twoStages, 3))).toBe("Etapa 2 de 2 · apresentação");
  });

  it("limita o índice", () => {
    expect(viewAt(result, 99).index).toBe(3);
    expect(clampStep(-1, 3)).toBe(0);
    expect(clampStep(1.7, 3)).toBe(1);
  });

  it("teclas", () => {
    expect(navigate("ArrowRight", 0, 3)).toBe(1);
    expect(navigate("ArrowRight", 3, 3)).toBe(3);
    expect(navigate("ArrowLeft", 0, 3)).toBe(0);
    expect(navigate("Home", 2, 3)).toBe(0);
    expect(navigate("End", 0, 3)).toBe(3);
    expect(navigate("a", 1, 3)).toBeNull();
  });
});

describe("algoritmos", () => {
  it("lista igual à da API, todos com formulário e exemplo", () => {
    expect(LAB_ALGORITHMS).toEqual([
      "escalonamento",
      "rref",
      "posto",
      "inversa-gauss-jordan",
      "combinacao-linear",
      "teste-li",
      "base-e-dimensao",
      "nucleo-e-imagem",
      "matriz-transformacao",
      "composicao-transformacoes",
    ]);
    expect(isLabAlgorithm("teste-li")).toBe(true);
    expect(isLabAlgorithm("determinante")).toBe(false);
    for (const alg of LAB_ALGORITHMS) {
      expect(ALGORITHM_INFO[alg].fields.length).toBeGreaterThan(0);
      expect(() => buildLabInput(alg, initialTexts(alg))).not.toThrow();
    }
  });
});

describe("entrada do formulário", () => {
  it("vetores aceitam vírgulas, espaços e parênteses", () => {
    expect(parseVectorText("(1, -2, 3/2)", "w")).toEqual(["1", "-2", "3/2"]);
    expect(parseVectorsText("1 0\n\n0, 1\n", "v")).toEqual([["1", "0"], ["0", "1"]]);
    expect(() => parseVectorsText("1 0\n1", "v")).toThrow("mesmo número de coordenadas");
    expect(() => parseVectorText("1, x", "w")).toThrow(InputError);
  });

  it("monta o corpo de cada algoritmo", () => {
    expect(buildLabInput("combinacao-linear", { vectors: "1 0\n0 1", w: "2, 3" })).toEqual({
      vectors: [["1", "0"], ["0", "1"]],
      w: ["2", "3"],
    });
    expect(buildLabInput("composicao-transformacoes", { s: "1 2", t: "1\n1" })).toEqual({
      s: M([["1", "2"]]),
      t: M([["1"], ["1"]]),
    });
    // Sem [T] e sem chegada: mudança de base para a canônica.
    expect(buildLabInput("matriz-transformacao", { matrix: "", partida: "1 1\n0 1", chegada: " " })).toEqual({
      partida: [["1", "1"], ["0", "1"]],
    });
    expect(() => buildLabInput("teste-li", { vectors: "" })).toThrow("Preencha");
  });

  it("estado do formulário vai e volta pela URL", () => {
    const texts = { vectors: "1, −2\n3/2, 0", w: "ç" };
    expect(decodeTexts(encodeTexts(texts))).toEqual(texts);
    expect(encodeTexts(texts)).toMatch(/^[A-Za-z0-9_-]+$/);
    expect(decodeTexts(encodeTexts({ matrix: "1", hack: "x" } as never))).toEqual({ matrix: "1" });
  });
});

describe("cliente da API", () => {
  it("errorMessage lê detail em texto ou lista do Pydantic", () => {
    expect(errorMessage({ detail: "escalar inválido" }, 422)).toBe("escalar inválido");
    expect(errorMessage({ detail: [{ msg: "a" }, { msg: "b" }] }, 422)).toBe("a; b");
    expect(errorMessage(null, 500)).toBe("erro 500 na API");
  });

  it("faz POST /lab/{algoritmo} com a entrada", async () => {
    const fetchFn = vi.fn(async () => new Response(JSON.stringify(result), { status: 200 }));
    const r = await runLab("http://api/", "rref", { matrix: start }, fetchFn as typeof fetch);
    expect(r).toEqual(result);
    expect(fetchFn).toHaveBeenCalledWith("http://api/lab/rref", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ matrix: start }),
    });
  });

  it("erro HTTP vira ApiError com a mensagem da API", async () => {
    const fetchFn = vi.fn(async () => new Response(JSON.stringify({ detail: "matriz não quadrada" }), { status: 422 }));
    await expect(runLab("http://api", "inversa-gauss-jordan", { matrix: start }, fetchFn as typeof fetch)).rejects.toEqual(
      new ApiError("matriz não quadrada", 422),
    );
  });

  it("API fora do ar vira ApiError sem status", async () => {
    const fetchFn = vi.fn(async () => {
      throw new TypeError("fetch failed");
    });
    const err = await runLab("http://api", "rref", { matrix: start }, fetchFn as typeof fetch).catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBeNull();
    expect(err.message).toMatch(/não foi possível falar com a API/);
  });
});

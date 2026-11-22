import { describe, expect, it, vi } from "vitest";
import { isLabAlgorithm, LAB_ALGORITHMS } from "./algorithms";
import { ApiError, errorMessage, runLab } from "./api";
import { changedRows, clampStep, initialMatrix, navigate, stepToLatex, summary, viewAt } from "./steps";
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

describe("changedRows", () => {
  it("permuta muda as duas linhas; as demais só a primeira", () => {
    expect(changedRows(step("swap", [0, 2], null))).toEqual([0, 2]);
    expect(changedRows(step("add", [1, 0], "2"))).toEqual([1]);
    expect(changedRows(step("scale", [2], "2"))).toEqual([2]);
  });
});

const result: LabResult = {
  algoritmo: "rref",
  input: M([["2", "4"], ["1", "3"]]),
  matrix: M([["1", "0"], ["0", "1"]]),
  steps: [
    { ...step("scale", [0], "1/2"), matrix: M([["1", "2"], ["1", "3"]]) },
    { ...step("add", [1, 0], "-1"), matrix: M([["1", "2"], ["0", "1"]]) },
    { ...step("add", [0, 1], "-2"), matrix: M([["1", "0"], ["0", "1"]]) },
  ],
};

describe("navegação pelos passos", () => {
  it("passo 0 é a matriz inicial; passo k é a matriz depois do k-ésimo", () => {
    expect(viewAt(result, 0)).toMatchObject({ index: 0, total: 3, step: null, matrix: result.input });
    expect(viewAt(result, 2).matrix).toEqual(M([["1", "2"], ["0", "1"]]));
    expect(viewAt(result, 3).matrix).toEqual(result.matrix);
  });

  it("na inversa, o passo 0 já é [A | I]", () => {
    const inv = { ...result, algoritmo: "inversa-gauss-jordan" };
    expect(initialMatrix(inv)).toEqual(M([["2", "4", "1", "0"], ["1", "3", "0", "1"]], 2));
    expect(viewAt(inv, 0).matrix).toEqual(initialMatrix(inv));
    expect(initialMatrix(result)).toBe(result.input);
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

describe("summary", () => {
  it("por algoritmo", () => {
    expect(summary(result)).toBe("Forma escalonada reduzida obtida com 3 operações elementares.");
    expect(summary({ ...result, algoritmo: "posto", rank: 2 })).toBe(
      "Posto = 2: a forma escalonada tem 2 linhas não nulas. Escalonamento feito com 3 operações elementares.",
    );
    // O posto não depende do número de operações: 3 operações, posto 1.
    expect(summary({ ...result, algoritmo: "posto", rank: 1 })).toMatch(/^Posto = 1: a forma escalonada tem 1 linha não nula\./);
    expect(summary({ ...result, algoritmo: "inversa-gauss-jordan", invertible: false, steps: [result.steps[0]!] }))
      .toBe("A matriz não é invertível (1 operação elementar).");
    expect(summary({ ...result, algoritmo: "escalonamento" })).toMatch(/^Forma escalonada obtida/);
  });
});

describe("algoritmos", () => {
  it("lista igual à da API", () => {
    expect(LAB_ALGORITHMS).toEqual(["escalonamento", "rref", "posto", "inversa-gauss-jordan"]);
    expect(isLabAlgorithm("rref")).toBe(true);
    expect(isLabAlgorithm("determinante")).toBe(false);
  });
});

describe("cliente da API", () => {
  it("errorMessage lê detail em texto ou lista do Pydantic", () => {
    expect(errorMessage({ detail: "escalar inválido" }, 422)).toBe("escalar inválido");
    expect(errorMessage({ detail: [{ msg: "a" }, { msg: "b" }] }, 422)).toBe("a; b");
    expect(errorMessage(null, 500)).toBe("erro 500 na API");
  });

  it("faz POST /lab/{algoritmo} com a matriz", async () => {
    const fetchFn = vi.fn(async () => new Response(JSON.stringify(result), { status: 200 }));
    const r = await runLab("http://api/", "rref", result.input, fetchFn as typeof fetch);
    expect(r).toEqual(result);
    expect(fetchFn).toHaveBeenCalledWith("http://api/lab/rref", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ matrix: result.input }),
    });
  });

  it("erro HTTP vira ApiError com a mensagem da API", async () => {
    const fetchFn = vi.fn(async () => new Response(JSON.stringify({ detail: "matriz não quadrada" }), { status: 422 }));
    await expect(runLab("http://api", "inversa-gauss-jordan", result.input, fetchFn as typeof fetch)).rejects.toEqual(
      new ApiError("matriz não quadrada", 422),
    );
  });

  it("API fora do ar vira ApiError sem status", async () => {
    const fetchFn = vi.fn(async () => {
      throw new TypeError("fetch failed");
    });
    const err = await runLab("http://api", "rref", result.input, fetchFn as typeof fetch).catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBeNull();
    expect(err.message).toMatch(/não foi possível falar com a API/);
  });
});

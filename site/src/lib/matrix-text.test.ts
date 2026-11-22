import { describe, expect, it } from "vitest";
import {
  decodeMatrixParam,
  encodeMatrixParam,
  matrixToLatex,
  matrixToText,
  MatrixTextError,
  parseMatrixText,
  parseScalar,
  scalarToLatex,
} from "./matrix-text";

describe("parseScalar", () => {
  it.each([
    ["3", "3"],
    ["-3/2", "-3/2"],
    ["+4", "4"],
    ["0.5", "0.5"],
  ])("aceita %s", (input, expected) => {
    expect(parseScalar(input)).toBe(expected);
  });

  it.each(["x", "1/0", "3/", "1e3", ""])("rejeita %j", (input) => {
    expect(() => parseScalar(input)).toThrow(MatrixTextError);
  });
});

describe("parseMatrixText", () => {
  it("lê matriz aumentada com frações", () => {
    expect(parseMatrixText("1 2 | 3\n3/2, -1 | 0\n")).toEqual({
      rows: [
        ["1", "2", "3"],
        ["3/2", "-1", "0"],
      ],
      aug: 1,
    });
  });

  it("aceita | sem espaços e ignora linhas vazias", () => {
    expect(parseMatrixText("\n1 2|3\n\n4 5|6")).toEqual({
      rows: [
        ["1", "2", "3"],
        ["4", "5", "6"],
      ],
      aug: 1,
    });
  });

  it("lê matriz sem parte aumentada", () => {
    expect(parseMatrixText("1 0\n0 1")).toEqual({ rows: [["1", "0"], ["0", "1"]], aug: 0 });
  });

  it.each([
    ["", "vazia"],
    ["1 2\n3", "mesmo formato"],
    ["1 2 | 3\n4 5 6", "mesmo formato"],
    ["1 | 2 | 3", "no máximo um"],
    ["| 3", "faltam entradas"],
    [Array.from({ length: 11 }, () => "1").join("\n"), "no máximo 10 linhas"],
    ["1 2 3 4 5 6 7 8 9 10 11", "no máximo 10 colunas"],
  ])("rejeita %j (%s)", (input, message) => {
    expect(() => parseMatrixText(input)).toThrow(message);
  });
});

describe("conversões", () => {
  const m = { rows: [["1", "-3/2", "4"], ["0", "1", "2"]], aug: 1 };

  it("texto ida e volta", () => {
    expect(matrixToText(m)).toBe("1 -3/2 | 4\n0 1 | 2");
    expect(parseMatrixText(matrixToText(m))).toEqual(m);
  });

  it("parâmetro da URL ida e volta", () => {
    expect(encodeMatrixParam(m)).toBe("1,-3/2|4;0,1|2");
    expect(decodeMatrixParam(encodeMatrixParam(m))).toEqual(m);
  });

  it("escalar em LaTeX", () => {
    expect(scalarToLatex("-3/2")).toBe("-\\frac{3}{2}");
    expect(scalarToLatex("7")).toBe("7");
  });

  it("matriz em LaTeX, com barra da aumentada", () => {
    expect(matrixToLatex(m)).toBe(
      "\\left[\\begin{array}{cc|c} 1 & -\\frac{3}{2} & 4 \\\\ 0 & 1 & 2 \\end{array}\\right]",
    );
    expect(matrixToLatex({ rows: [["1", "2"]], aug: 0 })).toBe("\\begin{bmatrix} 1 & 2 \\end{bmatrix}");
  });
});

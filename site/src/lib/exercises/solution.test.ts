import { describe, expect, it } from "vitest";
import { buildLabInput, decodeTexts } from "../lab/input";
import { labHref, labInputToTexts } from "./solution";

function query(href: string): URLSearchParams {
  return new URLSearchParams(href.slice(href.indexOf("?")));
}

describe("labInputToTexts", () => {
  it("matriz aumentada vira o texto do editor, com a barra", () => {
    const texts = labInputToTexts({ matrix: { rows: [["1", "2", "3"], ["3/2", "-1", "0"]], aug: 1 } });
    expect(texts).toEqual({ matrix: "1 2 | 3\n3/2 -1 | 0" });
  });

  it("vetores ficam um por linha", () => {
    const texts = labInputToTexts({ vectors: [["1", "0"], ["0", "1"]], w: ["2", "3"] });
    expect(texts).toEqual({ vectors: "1, 0\n0, 1", w: "2, 3" });
  });
});

describe("labHref", () => {
  it("monta /lab/?alg=…&in=… e a entrada volta igual ao laboratório", () => {
    const input = { vectors: [["1", "1"], ["1", "-1"]], w: ["3", "1"] };
    const href = labHref("/algelab/", { algoritmo: "combinacao-linear", input });
    expect(href).toMatch(/^\/algelab\/lab\/\?/);
    const q = query(href!);
    expect(q.get("alg")).toBe("combinacao-linear");
    expect(buildLabInput("combinacao-linear", decodeTexts(q.get("in")!))).toEqual(input);
  });

  it("campo opcional ausente vai vazio, não com o exemplo da aula", () => {
    const href = labHref("/", { algoritmo: "matriz-transformacao", input: { partida: [["1", "2"], ["3", "-1"]] } });
    const texts = decodeTexts(query(href!).get("in")!);
    expect(texts.matrix).toBe("");
    expect(texts.chegada).toBe("");
    expect(buildLabInput("matriz-transformacao", texts)).toEqual({ partida: [["1", "2"], ["3", "-1"]] });
  });

  it("sem laboratório ou algoritmo desconhecido: null", () => {
    expect(labHref("/", null)).toBeNull();
    expect(labHref("/", { algoritmo: "nao-existe", input: {} })).toBeNull();
  });
});

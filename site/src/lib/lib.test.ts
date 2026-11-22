import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { conceptsByNote, noteName, parseConcepts } from "./concepts";
import { slugify } from "./slug";

describe("slugify", () => {
  it.each([
    ["01 - Sistemas de Equações Lineares 1", "01-sistemas-de-equacoes-lineares-1"],
    ["06 - Multiplicação de Matrizes", "06-multiplicacao-de-matrizes"],
    ["  --Olá, Mundo!--  ", "ola-mundo"],
  ])("%j", (input, expected) => {
    expect(slugify(input)).toBe(expected);
  });
});

describe("concepts.yaml", () => {
  const yaml = `
concepts:
  - slug: b
    titulo: B
    bloco: 1
    ordem: 2
    nota: "Aulas_ALGELIN/01 - X"
    algoritmo: rref
    prereqs:
      - { slug: a, peso: 1.0 }
  - slug: a
    titulo: A
    bloco: 1
    ordem: 1
    nota: "Aulas_ALGELIN/01 - X"
    prereqs: []
`;

  it("lê os conceitos", () => {
    const [b] = parseConcepts(yaml);
    expect(b).toEqual({
      slug: "b",
      titulo: "B",
      bloco: 1,
      ordem: 2,
      nota: "Aulas_ALGELIN/01 - X",
      algoritmo: "rref",
      prereqs: [{ slug: "a", peso: 1 }],
    });
  });

  it("agrupa por nota na ordem do curso", () => {
    const map = conceptsByNote(parseConcepts(yaml));
    expect(map.get("01 - X")?.map((c) => c.slug)).toEqual(["a", "b"]);
    expect(noteName("Aulas_ALGELIN/01 - X")).toBe("01 - X");
  });

  it("rejeita arquivo sem lista ou conceito incompleto", () => {
    expect(() => parseConcepts("outra: 1")).toThrow("falta a lista");
    expect(() => parseConcepts("concepts:\n  - slug: x\n")).toThrow("conceito inválido");
  });

  it("o concepts.yaml do repositório é lido e toda nota segue o padrão", async () => {
    const { readFileSync } = await import("node:fs");
    const path = fileURLToPath(new URL("../../../content/concepts.yaml", import.meta.url));
    const concepts = parseConcepts(readFileSync(path, "utf8"));
    expect(concepts.length).toBeGreaterThan(10);
    for (const c of concepts) expect(c.nota).toMatch(/^Aulas_ALGELIN\//);
  });
});

describe("getSiteData", () => {
  it("lê o vault, renderiza e liga os conceitos (rascunhos só com INCLUIR_RASCUNHOS)", async () => {
    const vault = mkdtempSync(join(tmpdir(), "vault-"));
    mkdirSync(join(vault, "Aulas_ALGELIN"));
    const note = (aula: number, publicar: boolean) =>
      `---\ntipo: aula\ntitulo: "Aula ${aula}"\nbloco: 1\naula: ${aula}\npublicar: ${publicar}\n---\n# Aula\n\n## Seção\n\nVer [[02 - Sistemas de Equações Lineares 2]].\n`;
    writeFileSync(join(vault, "Aulas_ALGELIN", "01 - Sistemas de Equações Lineares 1.md"), note(1, true));
    writeFileSync(join(vault, "Aulas_ALGELIN", "02 - Sistemas de Equações Lineares 2.md"), note(2, false));

    process.env.VAULT_PATH = vault;
    process.env.ALGELAB_ROOT = fileURLToPath(new URL("../../../", import.meta.url));
    process.env.INCLUIR_RASCUNHOS = "0";
    const { getSiteData } = await import("./site-data");
    const { lessons } = await getSiteData();

    expect(lessons.map((l) => l.slug)).toEqual(["01-sistemas-de-equacoes-lineares-1"]);
    const [aula1] = lessons;
    expect(aula1!.draft).toBe(false);
    expect(aula1!.toc).toEqual([{ depth: 2, text: "Seção", id: "seção" }]);
    expect(aula1!.html).toContain("Ver 02 - Sistemas de Equações Lineares 2."); // aula 2 não publicada
    expect(aula1!.concepts.map((c) => c.slug)).toEqual(["equacao-linear", "sistemas-lineares"]);
  });
});

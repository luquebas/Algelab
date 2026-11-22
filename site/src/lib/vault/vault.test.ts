import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { Root } from "mdast";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import remarkParse from "remark-parse";
import { unified } from "unified";
import { describe, expect, it } from "vitest";
import { labHref, MatrixBlockError, parseMatrixBlock } from "./blocks";
import { splitTitle } from "./callouts";
import { FrontmatterError, parseLessonFrontmatter, splitFrontmatter } from "./frontmatter";
import { makeResolver, parseLesson, readLessons, selectLessons, sortLessons } from "./load";
import { remarkStripTitle, renderLesson } from "./render";
import { findSyntaxIssues, VaultSyntaxError } from "./validate";
import { headingAnchor, parseWikilink, splitWikilinks, wikilinkLabel } from "./wikilinks";

const FM = `---
tipo: aula
titulo: "Aula de teste"
bloco: 1
aula: 3
tags: [rref, gauss]
pre_requisitos: ["[[02 - Outra]]"]
algoritmo: rref
publicar: true
---
`;

const opts = {
  file: "teste.md",
  base: "/",
  resolve: (t: string) => (t === "02 - Outra" ? "/aulas/02-outra/" : null),
};

const render = (md: string) => renderLesson(md, opts);

function mdast(md: string): Root {
  return unified().use(remarkParse).use(remarkGfm).use(remarkMath).parse(md);
}

describe("frontmatter", () => {
  it("separa o YAML do corpo, com CRLF", () => {
    const { data, body } = splitFrontmatter("---\r\ntitulo: x\r\n---\r\n# Corpo");
    expect(data).toEqual({ titulo: "x" });
    expect(body).toBe("# Corpo");
  });

  it("sem frontmatter", () => {
    expect(splitFrontmatter("# só corpo")).toEqual({ data: {}, body: "# só corpo" });
  });

  it("valida os campos de aula", () => {
    const fm = parseLessonFrontmatter(splitFrontmatter(FM).data);
    expect(fm).toMatchObject({ titulo: "Aula de teste", aula: 3, bloco: 1, algoritmo: "rref", publicar: true });
    expect(fm.tags).toEqual(["rref", "gauss"]);
    expect(fm.professor).toBeNull();
  });

  it.each([
    [{ tipo: "lista" }, "tipo"],
    [{ tipo: "aula", titulo: "" }, "titulo"],
    [{ tipo: "aula", titulo: "t", aula: "3", bloco: 1 }, "aula"],
    [{ tipo: "aula", titulo: "t", aula: 3, bloco: 1, publicar: "sim" }, "publicar"],
    [{ tipo: "aula", titulo: "t", aula: 3, bloco: 1, publicar: true, tags: "x" }, "tags"],
    [null, "ausente"],
  ])("rejeita %j", (data, field) => {
    expect(() => parseLessonFrontmatter(data)).toThrow(FrontmatterError);
    expect(() => parseLessonFrontmatter(data)).toThrow(field);
  });
});

describe("sintaxe proibida", () => {
  it.each([
    ["<div>x</div>", "HTML solto"],
    ["texto ![[figura.png]]", "embed"],
    ["veja [[desenho.excalidraw]]", "Excalidraw"],
    ["autor:: Fulano", "Dataview"],
    ["valor `= this.file.name`", "Dataview"],
    ["```dataview\nLIST\n```", "dataview"],
  ])("%j", (md, message) => {
    const issues = findSyntaxIssues(mdast(md));
    expect(issues.join("\n")).toContain(message);
    expect(issues[0]).toMatch(/^linha 1:/);
  });

  it("aceita a sintaxe permitida", () => {
    const md = "# T\n\n$a::b$ e `codigo` e [[nota]]\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n```mermaid\ngraph TD\n```";
    expect(findSyntaxIssues(mdast(md))).toEqual([]);
  });

  it("o render falha com a lista de problemas", async () => {
    await expect(render("a\n\n<b>x</b>")).rejects.toBeInstanceOf(VaultSyntaxError);
    await expect(render("a\n\n<b>x</b>")).rejects.toThrow("teste.md");
  });
});

describe("wikilinks", () => {
  it("parseWikilink", () => {
    expect(parseWikilink("Nota")).toEqual({ target: "Nota", heading: null, alias: null });
    expect(parseWikilink("Nota#Seção|apelido")).toEqual({ target: "Nota", heading: "Seção", alias: "apelido" });
    expect(wikilinkLabel(parseWikilink("Nota#Seção"))).toBe("Nota › Seção");
  });

  it("link para nota publicada, texto para as outras", () => {
    const parts = splitWikilinks("ver [[02 - Outra]] e [[07 - Futura]].", opts.resolve);
    expect(parts).toEqual([
      { type: "text", value: "ver " },
      { type: "link", url: "/aulas/02-outra/", children: [{ type: "text", value: "02 - Outra" }] },
      { type: "text", value: " e " },
      { type: "text", value: "07 - Futura" },
      { type: "text", value: "." },
    ]);
  });

  it("âncora igual ao id do título", async () => {
    const { html } = await render("## Sistemas de equações\n\n[[02 - Outra#Sistemas de equações|aqui]]");
    expect(html).toContain('<h2 id="sistemas-de-equações">');
    expect(html).toContain(`href="/aulas/02-outra/#${encodeURIComponent(headingAnchor("Sistemas de equações"))}"`);
    expect(html).toContain(">aqui</a>");
  });
});

describe("callouts", () => {
  it("título com matemática, corpo no parágrafo", async () => {
    const { html } = await render("> [!definicao] Matriz $A$\n> Uma **matriz** é...\n>\n> Segundo parágrafo.");
    expect(html).toContain('<aside class="callout callout-definicao" data-callout="definicao">');
    expect(html).toMatch(/<div class="callout-title">Matriz <span class="katex">/);
    expect(html).toContain("<p>Uma <strong>matriz</strong> é...</p>");
    expect(html).toContain("<p>Segundo parágrafo.</p>");
  });

  it("sem título usa o nome em pt-BR; aceita +/-", async () => {
    const { html } = await render("> [!teorema]-\n> Enunciado.");
    expect(html).toContain('<div class="callout-title">Teorema</div>');
    expect(html).toContain("<p>Enunciado.</p>");
  });

  it("citação comum continua citação", async () => {
    const { html } = await render("> só uma citação");
    expect(html).toContain("<blockquote>");
  });

  it("splitTitle corta na primeira quebra", () => {
    expect(
      splitTitle([
        { type: "text", value: "Título" },
        { type: "break" },
        { type: "text", value: "resto" },
      ]),
    ).toEqual({ title: [{ type: "text", value: "Título" }], rest: [{ type: "text", value: "resto" }] });
  });
});

describe("matemática", () => {
  it("$$…$$ dentro de parágrafo é exibida em destaque (como no Obsidian)", async () => {
    const { html, warnings } = await render("> [!definicao] E\n> $$a x = b \\tag{E}$$\n> onde $a$ é constante.");
    expect(warnings).toEqual([]);
    expect(html).toContain('class="katex-display"');
    expect(html.match(/katex-display/g)).toHaveLength(1);
  });

  it("LaTeX inválido vira aviso com linha, sem quebrar o build", async () => {
    const { warnings } = await render("texto\n\n$\\frac{1}$");
    expect(warnings[0]).toMatch(/^teste\.md: linha 3: /);
  });
});

describe("blocos especiais", () => {
  it("mermaid vira <pre class=mermaid>", async () => {
    const { html } = await render("```mermaid\ngraph TD; A-->B\n```");
    expect(html).toBe('<pre class="mermaid">graph TD; A-->B</pre>');
  });

  it("matrix vira KaTeX + link para o laboratório", async () => {
    const { html } = await render("```matrix\nid: ex-1\nop: rref\n1 2 | 3\n3/2 -1 | 0\n```");
    expect(html).toContain('<figure class="matrix-block" id="matrix-ex-1">');
    expect(html).toContain("katex-display");
    expect(html).toContain('href="/lab/?alg=rref&#x26;m=1%2C2%7C3%3B3%2F2%2C-1%7C0"');
  });

  it("parseMatrixBlock", () => {
    expect(parseMatrixBlock("id: a\nop: posto\n1 2\n3 4")).toEqual({
      id: "a",
      op: "posto",
      matrix: { rows: [["1", "2"], ["3", "4"]], aug: 0 },
    });
  });

  it.each([
    ["op: rref\n1 2", "sem 'id'"],
    ["id: A B\nop: rref\n1", "id inválido"],
    ["id: a\nop: determinante\n1", "'op' precisa ser"],
    ["id: a\nop: rref\n1 x", "escalar inválido"],
  ])("bloco inválido %j", (src, message) => {
    expect(() => parseMatrixBlock(src)).toThrow(MatrixBlockError);
    expect(() => parseMatrixBlock(src)).toThrow(message);
  });

  it("bloco inválido falha o render com arquivo e linha", async () => {
    await expect(render("texto\n\n```matrix\nop: rref\n```")).rejects.toThrow("teste.md: linha 3: bloco matrix sem 'id'");
  });

  it("labHref", () => {
    expect(labHref("/base/", "posto", { rows: [["1", "2"]], aug: 0 })).toBe("/base/lab/?alg=posto&m=1%2C2");
  });
});

describe("render", () => {
  it("tira o # título inicial e monta o sumário (h2–h3)", async () => {
    const { html, toc } = await render("# Título\n\n## Um\n\n### Dois\n\n#### Três\n\n## Um");
    expect(html).not.toContain("<h1");
    expect(toc).toEqual([
      { depth: 2, text: "Um", id: "um" },
      { depth: 3, text: "Dois", id: "dois" },
      { depth: 2, text: "Um", id: "um-1" },
    ]);
  });

  it("remarkStripTitle mantém o primeiro nó se não é h1", () => {
    const tree = mdast("## Seção");
    remarkStripTitle.call(unified() as never)!(tree as never, undefined as never, undefined as never);
    expect(tree.children).toHaveLength(1);
  });
});

describe("carregamento do vault", () => {
  const lesson = (name: string, aula: number, publicar: boolean) =>
    parseLesson(name, FM.replace("aula: 3", `aula: ${aula}`).replace("publicar: true", `publicar: ${publicar}`));

  it("parseLesson gera slug sem acentos e erra com o nome do arquivo", () => {
    expect(lesson("03 - Equações", 3, true).slug).toBe("03-equacoes");
    expect(() => parseLesson("ruim", "---\ntipo: aula\n---\n")).toThrow("ruim.md: 'titulo'");
  });

  it("só publicadas, a não ser que peça os rascunhos", () => {
    const all = [lesson("a", 1, true), lesson("b", 2, false)];
    expect(selectLessons(all, false).map((l) => l.name)).toEqual(["a"]);
    expect(selectLessons(all, true).map((l) => l.name)).toEqual(["a", "b"]);
  });

  it("rejeita slugs repetidos", () => {
    expect(() => selectLessons([lesson("Ação", 1, true), lesson("acao", 2, true)], false)).toThrow("mesmo slug");
  });

  it("ordena pelo número da aula", () => {
    expect(sortLessons([lesson("x", 10, true), lesson("y", 2, true)]).map((l) => l.name)).toEqual(["y", "x"]);
  });

  it("resolver ignora pasta, .md e maiúsculas", () => {
    const resolve = makeResolver([lesson("02 - Outra", 2, true)], "/");
    expect(resolve("Aulas_ALGELIN/02 - outra.md")).toBe("/aulas/02-outra/");
    expect(resolve("03 - Nada")).toBeNull();
  });

  it("readLessons lê só os .md de Aulas_ALGELIN, em ordem", () => {
    const vault = mkdtempSync(join(tmpdir(), "vault-"));
    mkdirSync(join(vault, "Aulas_ALGELIN"));
    writeFileSync(join(vault, "Aulas_ALGELIN", "10 - B.md"), FM.replace("aula: 3", "aula: 10"));
    writeFileSync(join(vault, "Aulas_ALGELIN", "02 - A.md"), FM.replace("aula: 3", "aula: 2"));
    writeFileSync(join(vault, "Aulas_ALGELIN", "notas.txt"), "x");
    expect(readLessons(vault).map((l) => l.name)).toEqual(["02 - A", "10 - B"]);
  });
});

describe("KaTeX das aulas", () => {
  // O HTML das fórmulas (rehype-katex) e o CSS (katex/dist/katex.min.css em Base.astro)
  // precisam ser da mesma versão. Com versões diferentes, o ≠ de \neq vira "/=":
  // o 0.16 marca a barra com .inner/.fix e o CSS do 0.19 só conhece .katex-inner/.katex-fix.
  it(String.raw`renderiza \neq com as classes que o CSS do katex instalado conhece`, async () => {
    const { html } = await render(String.raw`Se $b \neq 0$, então $x \ne y$.`);
    expect(html).toContain("katex-inner");
    expect(html).not.toMatch(/class="(inner|fix)"/);
  });
});

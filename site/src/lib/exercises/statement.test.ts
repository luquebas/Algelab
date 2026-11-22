import { describe, expect, it } from "vitest";
import { escapeHtml, renderStatement } from "./statement";

describe("renderStatement", () => {
  it("escapa HTML fora das fórmulas", () => {
    const html = renderStatement('Calcule <script>alert("x")</script> & veja');
    expect(html).not.toContain("<script>");
    expect(html).toContain("&lt;script&gt;");
    expect(html).toContain("&amp; veja");
  });

  it("fórmula inline e em destaque passam pelo KaTeX", () => {
    const html = renderStatement("Seja $a \\neq 0$:\n\n$$\\begin{bmatrix} 1 & 2 \\\\ 3 & 4 \\end{bmatrix}$$");
    expect(html.match(/class="katex"/g)).toHaveLength(2);
    expect(html).toContain("katex-display");
    // O & da matriz não pode virar &amp; dentro do LaTeX (quebraria a fórmula).
    expect(html).not.toContain("katex-error");
  });

  it("sistema da Lista 1 (cases com espaçamento \\\\[2mm])", () => {
    const html = renderStatement("$$\\begin{cases} x + y = 1\\\\[2mm] x - y = 0 \\end{cases}$$");
    expect(html).not.toContain("katex-error");
  });

  it("parágrafos, lista, negrito e itálico", () => {
    const html = renderStatement("**4)** Resolva *por escalonamento*.\ncontinua\n\n- (a) um\n- (b) dois");
    expect(html).toBe(
      "<p><strong>4)</strong> Resolva <em>por escalonamento</em>. continua</p>" +
        "<ul><li>(a) um</li><li>(b) dois</li></ul>",
    );
  });

  it("cifrão sozinho não abre fórmula entre linhas", () => {
    expect(renderStatement("custa $5\ne $6")).not.toContain("katex");
  });
});

describe("escapeHtml", () => {
  it("escapa os cinco caracteres", () => {
    expect(escapeHtml(`<a href="x">'&'</a>`)).toBe("&lt;a href=&quot;x&quot;&gt;&#39;&amp;&#39;&lt;/a&gt;");
  });
});

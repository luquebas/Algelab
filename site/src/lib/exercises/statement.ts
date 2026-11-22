/**
 * Enunciado de exercício (Markdown simples + LaTeX) → HTML, no navegador.
 *
 * Cobre o que aparece nas listas e no gerador: parágrafos, itens "- ", **negrito**,
 * *itálico*, `$...$` e `$$...$$`. Todo o texto fora das fórmulas é escapado; as fórmulas
 * passam pelo KaTeX (que também escapa o que gera).
 */

import katex from "katex";

const ESCAPES: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

export function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (c) => ESCAPES[c]!);
}

function tex(src: string, display: boolean): string {
  return katex.renderToString(src, { displayMode: display, throwOnError: false, strict: "ignore" });
}

function inline(text: string): string {
  return escapeHtml(text)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^*])\*(?!\s)(.+?)\*(?!\*)/g, "$1<em>$2</em>");
}

export function renderStatement(md: string): string {
  // 1. Fórmulas viram marcadores (texto sem "<" nem "&"), para o escape não tocá-las.
  const math: string[] = [];
  const keep = (html: string) => `\u0000${math.push(html) - 1}\u0000`;
  let text = md
    .replace(/\$\$([\s\S]+?)\$\$/g, (_, src: string) => keep(tex(src, true)))
    .replace(/\$([^$\n]+?)\$/g, (_, src: string) => keep(tex(src, false)));

  // 2. Blocos separados por linha em branco: lista (todas as linhas com "- ") ou parágrafo.
  const blocks = text
    .split(/\n\s*\n/)
    .map((b) => b.trim())
    .filter(Boolean)
    .map((block) => {
      const lines = block.split(/\n/).map((l) => l.trim());
      if (lines.every((l) => l.startsWith("- "))) {
        return `<ul>${lines.map((l) => `<li>${inline(l.slice(2))}</li>`).join("")}</ul>`;
      }
      return `<p>${lines.map(inline).join(" ")}</p>`;
    });
  text = blocks.join("");

  // 3. Devolve as fórmulas.
  return text.replace(/\u0000(\d+)\u0000/g, (_, i: string) => math[Number(i)]!);
}

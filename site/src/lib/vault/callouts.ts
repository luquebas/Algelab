import type { Blockquote, Paragraph, PhrasingContent, Root } from "mdast";
import type { Plugin } from "unified";
import { visit } from "unist-util-visit";

/** Títulos padrão em pt-BR quando o callout não tem título próprio. */
export const CALLOUT_TITLES: Record<string, string> = {
  definicao: "Definição",
  teorema: "Teorema",
  prova: "Prova",
  exemplo: "Exemplo",
  objetivo: "Objetivo",
  correcao: "Correção",
  note: "Nota",
  info: "Informação",
  tip: "Dica",
  important: "Importante",
  warning: "Atenção",
  question: "Pergunta",
  abstract: "Resumo",
  success: "Certo",
  failure: "Errado",
  danger: "Perigo",
  bug: "Erro",
  quote: "Citação",
};

const MARKER = /^\[!([a-z-]+)\]([+-]?)[ \t]*/i;

/**
 * Separa o título (primeira linha) do resto do primeiro parágrafo.
 * O título pode ter formatação e matemática, então trabalha nos nós inline.
 */
export function splitTitle(children: PhrasingContent[]): {
  title: PhrasingContent[];
  rest: PhrasingContent[];
} {
  const title: PhrasingContent[] = [];
  for (let i = 0; i < children.length; i++) {
    const node = children[i]!;
    if (node.type === "break") return { title, rest: children.slice(i + 1) };
    if (node.type === "text" && node.value.includes("\n")) {
      const cut = node.value.indexOf("\n");
      const before = node.value.slice(0, cut);
      const after = node.value.slice(cut + 1);
      if (before) title.push({ type: "text", value: before });
      const rest = children.slice(i + 1);
      return { title, rest: after ? [{ type: "text", value: after }, ...rest] : rest };
    }
    title.push(node);
  }
  return { title, rest: [] };
}

function trimEnd(nodes: PhrasingContent[]): PhrasingContent[] {
  const last = nodes.at(-1);
  if (last?.type === "text") {
    const value = last.value.trimEnd();
    return value ? [...nodes.slice(0, -1), { ...last, value }] : nodes.slice(0, -1);
  }
  return nodes;
}

/** `> [!tipo] Título` vira `<aside class="callout callout-tipo">` com `.callout-title`. */
export const remarkCallouts: Plugin<[], Root> = () => (tree) => {
  visit(tree, "blockquote", (node: Blockquote) => {
    const first = node.children[0];
    if (first?.type !== "paragraph") return;
    const head = first.children[0];
    if (head?.type !== "text") return;
    const m = MARKER.exec(head.value);
    if (!m) return;

    const kind = m[1]!.toLowerCase();
    const afterMarker = head.value.slice(m[0].length);
    const inline: PhrasingContent[] = afterMarker
      ? [{ type: "text", value: afterMarker }, ...first.children.slice(1)]
      : first.children.slice(1);
    const { title, rest } = splitTitle(inline);

    const titleNodes = trimEnd(title);
    const titleNode = {
      type: "calloutTitle",
      data: { hName: "div", hProperties: { className: ["callout-title"] } },
      children: titleNodes.length > 0 ? titleNodes : [{ type: "text", value: CALLOUT_TITLES[kind] ?? kind }],
    };
    const restParagraph: Paragraph | null = rest.length > 0 ? { type: "paragraph", children: rest } : null;

    node.children = [
      titleNode as unknown as Paragraph,
      ...(restParagraph ? [restParagraph] : []),
      ...node.children.slice(1),
    ];
    node.data = {
      hName: "aside",
      hProperties: { className: ["callout", `callout-${kind}`], dataCallout: kind },
    };
  });
};

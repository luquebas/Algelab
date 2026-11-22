import type { Data, Root } from "mdast";
import type { Plugin } from "unified";
import type { Node } from "unist";
import { visit } from "unist-util-visit";

/**
 * No Obsidian, `$$…$$` é sempre matemática em destaque, mesmo dentro de um parágrafo;
 * o remark-math o trata como inline. Marca esses nós como `math-display` para o KaTeX.
 */
export const remarkObsidianDisplayMath: Plugin<[], Root> = () => (tree, file) => {
  const source = String(file.value);
  visit(tree, "inlineMath", (node: Node & { data?: Data }) => {
    const offset = node.position?.start.offset;
    if (offset === undefined || source.slice(offset, offset + 2) !== "$$") return;
    node.data = {
      ...node.data,
      hProperties: { ...node.data?.hProperties, className: ["language-math", "math-display"] },
    };
  });
};

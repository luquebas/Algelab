import type { Root } from "mdast";
import type { Plugin } from "unified";
import type { Node } from "unist";
import { visit } from "unist-util-visit";

/** Sintaxe proibida nas notas publicadas (CLAUDE.md → Convenções do vault). */
export class VaultSyntaxError extends Error {
  constructor(
    readonly file: string,
    readonly issues: string[],
  ) {
    super(`${file}: sintaxe não permitida em nota publicada\n  ${issues.join("\n  ")}`);
  }
}

function at(node: Node): string {
  return node.position ? `linha ${node.position.start.line}` : "linha ?";
}

/** Lista os problemas de uma árvore mdast; vazio quando a nota pode ser publicada. */
export function findSyntaxIssues(tree: Root): string[] {
  const issues: string[] = [];
  visit(tree, (node) => {
    switch (node.type) {
      case "html":
        issues.push(`${at(node)}: HTML solto`);
        break;
      case "text": {
        const value = (node as { value: string }).value;
        if (value.includes("![[")) issues.push(`${at(node)}: embed ![[...]]`);
        if (/\[\[[^\]]*\.excalidraw/i.test(value)) issues.push(`${at(node)}: Excalidraw`);
        if (/(^|[\s[(])[\p{L}\w-]+::\s/u.test(value)) {
          issues.push(`${at(node)}: campo inline do Dataview (chave:: valor)`);
        }
        break;
      }
      case "inlineCode": {
        const value = (node as { value: string }).value;
        if (/^\$?=/.test(value)) issues.push(`${at(node)}: consulta inline do Dataview`);
        break;
      }
      case "code": {
        const lang = (node as { lang?: string | null }).lang ?? "";
        if (/^dataview(js)?$/i.test(lang)) issues.push(`${at(node)}: bloco ${lang}`);
        if (/^excalidraw/i.test(lang)) issues.push(`${at(node)}: Excalidraw`);
        break;
      }
      case "image": {
        const url = (node as { url: string }).url;
        if (/\.excalidraw/i.test(url)) issues.push(`${at(node)}: Excalidraw`);
        break;
      }
    }
  });
  return issues;
}

export const remarkValidate: Plugin<[{ file: string }], Root> = (options) => (tree) => {
  const issues = findSyntaxIssues(tree);
  if (issues.length > 0) throw new VaultSyntaxError(options.file, issues);
};

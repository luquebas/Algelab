import type { Code, Root } from "mdast";
import type { Plugin } from "unified";
import { visit } from "unist-util-visit";
import { encodeMatrixParam, matrixToLatex, type MatrixJson, parseMatrixText } from "../matrix-text";
import { isLabAlgorithm, LAB_ALGORITHMS, type LabAlgorithm } from "../lab/algorithms";

export interface MatrixBlock {
  id: string;
  op: LabAlgorithm;
  matrix: MatrixJson;
}

export class MatrixBlockError extends Error {}

/**
 * Bloco `matrix` do vault:
 *
 *     id: exemplo-1
 *     op: rref
 *     1 2 | 3
 *     3/2 -1 | 0
 */
export function parseMatrixBlock(source: string): MatrixBlock {
  const fields: Record<string, string> = {};
  const matrixLines: string[] = [];
  for (const line of source.split(/\r?\n/)) {
    const m = /^\s*([a-z]+)\s*:\s*(.+?)\s*$/i.exec(line);
    if (m && matrixLines.length === 0) fields[m[1]!.toLowerCase()] = m[2]!;
    else matrixLines.push(line);
  }
  const { id, op } = fields;
  if (!id) throw new MatrixBlockError("bloco matrix sem 'id'");
  if (!/^[a-z0-9-]+$/.test(id)) throw new MatrixBlockError(`id inválido: "${id}" (use a-z, 0-9 e -)`);
  if (!op || !isLabAlgorithm(op)) {
    throw new MatrixBlockError(`bloco ${id}: 'op' precisa ser um de ${LAB_ALGORITHMS.join(", ")}`);
  }
  try {
    return { id, op, matrix: parseMatrixText(matrixLines.join("\n")) };
  } catch (exc) {
    throw new MatrixBlockError(`bloco ${id}: ${(exc as Error).message}`);
  }
}

/** URL do laboratório já preenchido com a matriz e o algoritmo. */
export function labHref(base: string, op: string, matrix: MatrixJson): string {
  const params = new URLSearchParams({ alg: op, m: encodeMatrixParam(matrix) });
  return `${base}lab/?${params.toString()}`;
}

function mathDisplay(latex: string) {
  return {
    type: "element",
    tagName: "pre",
    properties: {},
    children: [
      {
        type: "element",
        tagName: "code",
        properties: { className: ["language-math", "math-display"] },
        children: [{ type: "text", value: latex }],
      },
    ],
  };
}

/**
 * Blocos de código especiais:
 * - `mermaid` vira `<pre class="mermaid">`, desenhado no navegador;
 * - `matrix` vira a matriz em KaTeX com um link para o laboratório.
 */
export const remarkBlocks: Plugin<[{ base: string; file: string }], Root> = (options) => (tree) => {
  visit(tree, "code", (node: Code, index, parent) => {
    if (parent === undefined || index === undefined) return;
    // Nó próprio em vez de `code`: o handler de `code` aplicaria `data` ao <code> interno.
    const replace = (data: Record<string, unknown>) => {
      parent.children[index] = { type: "specialBlock", data } as never;
    };
    if (node.lang === "mermaid") {
      replace({
        hName: "pre",
        hProperties: { className: ["mermaid"] },
        hChildren: [{ type: "text", value: node.value }],
      });
    } else if (node.lang === "matrix") {
      let block: MatrixBlock;
      try {
        block = parseMatrixBlock(node.value);
      } catch (exc) {
        const line = node.position?.start.line ?? "?";
        throw new MatrixBlockError(`${options.file}: linha ${line}: ${(exc as Error).message}`);
      }
      replace({
        hName: "figure",
        hProperties: { className: ["matrix-block"], id: `matrix-${block.id}` },
        hChildren: [
          mathDisplay(matrixToLatex(block.matrix)),
          {
            type: "element",
            tagName: "a",
            properties: { className: ["matrix-lab-link"], href: labHref(options.base, block.op, block.matrix) },
            children: [{ type: "text", value: `Abrir no laboratório (${block.op})` }],
          },
        ],
      });
    }
  });
};

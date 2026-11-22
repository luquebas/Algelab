/**
 * Matriz em texto, no formato dos blocos `matrix` do vault e do editor do laboratório:
 * uma linha por linha da matriz, entradas separadas por espaço ou vírgula,
 * frações como `3/2` e `|` antes das colunas da parte aumentada.
 *
 *     1 2 | 3
 *     3/2 -1 | 0
 *
 * O JSON é o mesmo da API: `{ rows: [["1", "2", "3"], ...], aug: 1 }`.
 */

export interface MatrixJson {
  rows: string[][];
  aug: number;
}

/** Limites da API (`api/app/services/matrices.py`). */
export const MAX_DIM = 10;

const SCALAR = /^[+-]?(\d+(\.\d+)?|\d+\/\d+)$/;

export class MatrixTextError extends Error {}

/** Valida um escalar como `-3`, `3/2` ou `0.5` e devolve-o normalizado (sem `+`). */
export function parseScalar(token: string): string {
  const t = token.trim();
  if (!SCALAR.test(t)) throw new MatrixTextError(`escalar inválido: "${token}"`);
  if (/\/0+$/.test(t)) throw new MatrixTextError(`denominador zero: "${token}"`);
  return t.startsWith("+") ? t.slice(1) : t;
}

function splitEntries(part: string): string[] {
  return part.split(/[\s,;]+/).filter((x) => x.length > 0);
}

/** Converte o texto (várias linhas) em matriz. Linhas vazias são ignoradas. */
export function parseMatrixText(text: string): MatrixJson {
  const lines = text
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter((l) => l.length > 0);
  if (lines.length === 0) throw new MatrixTextError("a matriz está vazia");
  if (lines.length > MAX_DIM) throw new MatrixTextError(`no máximo ${MAX_DIM} linhas`);

  let aug: number | null = null;
  let width: number | null = null;
  const rows = lines.map((line, i) => {
    const parts = line.split("|");
    if (parts.length > 2) throw new MatrixTextError(`linha ${i + 1}: use no máximo um "|"`);
    const left = splitEntries(parts[0]!).map(parseScalar);
    const right = parts.length === 2 ? splitEntries(parts[1]!).map(parseScalar) : [];
    if (parts.length === 2 && (left.length === 0 || right.length === 0)) {
      throw new MatrixTextError(`linha ${i + 1}: faltam entradas antes ou depois do "|"`);
    }
    const row = [...left, ...right];
    if (aug === null) {
      aug = right.length;
      width = row.length;
    } else if (right.length !== aug || row.length !== width) {
      throw new MatrixTextError(`linha ${i + 1}: todas as linhas precisam ter o mesmo formato`);
    }
    return row;
  });
  const a = aug ?? 0;
  if ((width ?? 0) - a > MAX_DIM || a > MAX_DIM) {
    throw new MatrixTextError(`no máximo ${MAX_DIM} colunas (mais a parte aumentada)`);
  }
  return { rows, aug: a };
}

/** Inverso de `parseMatrixText`. */
export function matrixToText(m: MatrixJson): string {
  return m.rows.map((r) => formatRow(r, m.aug, " ")).join("\n");
}

function formatRow(row: string[], aug: number, sep: string): string {
  if (aug === 0) return row.join(sep);
  const cut = row.length - aug;
  return `${row.slice(0, cut).join(sep)}${sep === " " ? " | " : "|"}${row.slice(cut).join(sep)}`;
}

/** Forma compacta para a URL do laboratório: `1,2|3;3/2,-1|0`. */
export function encodeMatrixParam(m: MatrixJson): string {
  return m.rows.map((r) => formatRow(r, m.aug, ",")).join(";");
}

export function decodeMatrixParam(param: string): MatrixJson {
  return parseMatrixText(param.split(";").join("\n"));
}

/** Escalar em LaTeX: `-3/2` → `-\frac{3}{2}`. */
export function scalarToLatex(s: string): string {
  const m = /^(-?)(\d+)\/(\d+)$/.exec(s);
  return m ? `${m[1]}\\frac{${m[2]}}{${m[3]}}` : s;
}

/** Matriz em LaTeX; a parte aumentada é separada por uma barra vertical. */
export function matrixToLatex(m: MatrixJson): string {
  const ncols = m.rows[0]?.length ?? 0;
  const body = m.rows.map((r) => r.map(scalarToLatex).join(" & ")).join(" \\\\ ");
  if (m.aug === 0) return `\\begin{bmatrix} ${body} \\end{bmatrix}`;
  const spec = `${"c".repeat(ncols - m.aug)}|${"c".repeat(m.aug)}`;
  return `\\left[\\begin{array}{${spec}} ${body} \\end{array}\\right]`;
}

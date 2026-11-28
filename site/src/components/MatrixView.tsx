import type { MatrixJson } from "../lib/matrix-text";
import { scalarToLatex } from "../lib/matrix-text";
import { Tex } from "./Tex";

interface Props {
  matrix: MatrixJson;
  highlightRows?: number[];
  /** Colunas destacadas (coluna j de B num produto A·B). */
  highlightCols?: number[];
  pivot?: [number, number] | null;
  /** Entrada em foco (a c_ij que acabou de ser calculada). */
  focus?: [number, number] | null;
  /** Quantas entradas, linha a linha, mostrar; as demais aparecem vazias. `null`: todas. */
  revealed?: number | null;
  /** Rótulos L₁, L₂… à esquerda (só fazem sentido nas operações com linhas). */
  rowLabels?: boolean;
  label?: string;
}

/** Matriz em grade HTML (cada entrada em KaTeX), com linhas, colunas e entradas destacáveis. */
export function MatrixView({
  matrix,
  highlightRows = [],
  highlightCols = [],
  pivot = null,
  focus = null,
  revealed = null,
  rowLabels = true,
  label,
}: Props) {
  const ncols = matrix.rows[0]?.length ?? 0;
  const cut = ncols - matrix.aug;
  const columns = `${rowLabels ? "var(--label) " : ""}repeat(${ncols}, minmax(2.6rem, auto))`;
  return (
    <div className={rowLabels ? "matrix" : "matrix no-labels"} role="table" aria-label={label ?? "matriz"}>
      {matrix.rows.map((r, i) => (
        <div
          key={i}
          role="row"
          className={highlightRows.includes(i) ? "matrix-row changed" : "matrix-row"}
          style={{ gridTemplateColumns: columns }}
        >
          {rowLabels && (
            <span className="row-label" aria-hidden="true">
              <Tex>{`L_{${i + 1}}`}</Tex>
            </span>
          )}
          {r.map((x, j) => {
            const classes = ["cell"];
            if (matrix.aug > 0 && j === cut) classes.push("aug-start");
            if (pivot && pivot[0] === i && pivot[1] === j) classes.push("pivot");
            if (highlightCols.includes(j)) classes.push("col-on");
            if (focus && focus[0] === i && focus[1] === j) classes.push("focus");
            const hidden = revealed !== null && i * ncols + j >= revealed;
            if (hidden) classes.push("pending");
            return (
              <span key={j} role="cell" className={classes.join(" ")}>
                {hidden ? <span aria-label="ainda não calculada">·</span> : <Tex>{scalarToLatex(x)}</Tex>}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
}

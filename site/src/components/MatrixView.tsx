import type { MatrixJson } from "../lib/matrix-text";
import { scalarToLatex } from "../lib/matrix-text";
import { Tex } from "./Tex";

interface Props {
  matrix: MatrixJson;
  highlightRows?: number[];
  pivot?: [number, number] | null;
  label?: string;
}

/** Matriz em grade HTML (cada entrada em KaTeX), com linhas e pivô destacáveis. */
export function MatrixView({ matrix, highlightRows = [], pivot = null, label }: Props) {
  const ncols = matrix.rows[0]?.length ?? 0;
  const cut = ncols - matrix.aug;
  const columns = `var(--label) repeat(${ncols}, minmax(2.6rem, auto))`;
  return (
    <div className="matrix" role="table" aria-label={label ?? "matriz"}>
      {matrix.rows.map((r, i) => (
        <div
          key={i}
          role="row"
          className={highlightRows.includes(i) ? "matrix-row changed" : "matrix-row"}
          style={{ gridTemplateColumns: columns }}
        >
          <span className="row-label" aria-hidden="true">
            <Tex>{`L_{${i + 1}}`}</Tex>
          </span>
          {r.map((x, j) => {
            const classes = ["cell"];
            if (matrix.aug > 0 && j === cut) classes.push("aug-start");
            if (pivot && pivot[0] === i && pivot[1] === j) classes.push("pivot");
            return (
              <span key={j} role="cell" className={classes.join(" ")}>
                <Tex>{scalarToLatex(x)}</Tex>
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
}

/**
 * Algoritmos de `POST /lab/{algoritmo}` (ver `api/app/services/lab.py`) e o formulário
 * de entrada de cada um.
 */

export const LAB_ALGORITHMS = [
  "escalonamento",
  "rref",
  "posto",
  "inversa-gauss-jordan",
  "combinacao-linear",
  "teste-li",
  "base-e-dimensao",
  "nucleo-e-imagem",
  "matriz-transformacao",
  "composicao-transformacoes",
] as const;
export type LabAlgorithm = (typeof LAB_ALGORITHMS)[number];

export function isLabAlgorithm(value: string): value is LabAlgorithm {
  return (LAB_ALGORITHMS as readonly string[]).includes(value);
}

/** Um campo de texto do formulário. `kind` diz como ele vira JSON. */
export interface InputField {
  name: "matrix" | "vectors" | "w" | "partida" | "chegada" | "s" | "t";
  label: string;
  kind: "matrix" | "vectors" | "vector";
  help: string;
  rows: number;
  /** Pode ficar vazio (ex.: base canônica). */
  optional?: boolean;
  initial: string;
}

export interface AlgorithmInfo {
  label: string;
  /** Aula que ensina o algoritmo. */
  aula: number;
  /** Uma frase: o que o algoritmo responde. */
  goal: string;
  fields: InputField[];
}

const MATRIX_HELP =
  "Uma linha por linha da matriz, entradas separadas por espaço, frações como 3/2 e | antes da coluna dos termos independentes.";
const VECTORS_HELP = "Um vetor por linha, coordenadas separadas por espaço ou vírgula (ex.: 1, 2, 3).";
const T_HELP =
  "A matriz [T] nas bases canônicas: cada linha são os coeficientes de uma coordenada. T(x, y) = (x + 2y, −x, y) vira as linhas 1 2 / −1 0 / 0 1.";

export const ALGORITHM_INFO: Record<LabAlgorithm, AlgorithmInfo> = {
  escalonamento: {
    label: "Escalonamento (Gauss)",
    aula: 2,
    goal: "Leva a matriz a uma forma escalonada por linhas.",
    fields: [{ name: "matrix", label: "Matriz", kind: "matrix", help: MATRIX_HELP, rows: 6, initial: "1 2 1 | 3\n2 5 -1 | -4\n3 -2 -1 | 5" }],
  },
  rref: {
    label: "Forma escalonada reduzida (Gauss-Jordan)",
    aula: 3,
    goal: "Leva a matriz à forma escalonada reduzida (única).",
    fields: [{ name: "matrix", label: "Matriz", kind: "matrix", help: MATRIX_HELP, rows: 6, initial: "1 2 1 | 3\n2 5 -1 | -4\n3 -2 -1 | 5" }],
  },
  posto: {
    label: "Posto",
    aula: 4,
    goal: "Conta as linhas não nulas de uma forma escalonada.",
    fields: [{ name: "matrix", label: "Matriz", kind: "matrix", help: MATRIX_HELP, rows: 6, initial: "1 2 -3 -1\n3 -1 2 7\n5 3 -4 2" }],
  },
  "inversa-gauss-jordan": {
    label: "Inversa (Gauss-Jordan)",
    aula: 6,
    goal: "Escalona [A | I] até [I | A⁻¹], ou mostra que A não é invertível.",
    fields: [{ name: "matrix", label: "Matriz A (quadrada)", kind: "matrix", help: MATRIX_HELP, rows: 5, initial: "2 -5\n-1 3" }],
  },
  "combinacao-linear": {
    label: "Combinação linear",
    aula: 10,
    goal: "Decide se w é combinação linear de v₁, …, vₖ e acha os coeficientes.",
    fields: [
      { name: "vectors", label: "Vetores v₁, …, vₖ", kind: "vectors", help: VECTORS_HELP, rows: 4, initial: "1, 1, 1\n1, 1, 0\n1, 0, 0" },
      { name: "w", label: "Vetor w", kind: "vector", help: "Coordenadas separadas por espaço ou vírgula.", rows: 1, initial: "2, 3, -4" },
    ],
  },
  "teste-li": {
    label: "Dependência linear (LI ou LD?)",
    aula: 11,
    goal: "Decide se os vetores são LI e, se forem LD, mostra uma relação entre eles.",
    fields: [{ name: "vectors", label: "Vetores", kind: "vectors", help: VECTORS_HELP, rows: 4, initial: "1, -2, 3\n5, 6, -1\n3, 2, 1" }],
  },
  "base-e-dimensao": {
    label: "Base e dimensão",
    aula: 13,
    goal: "Extrai uma base de ger(S), dá a dimensão e completa até uma base de ℝⁿ.",
    fields: [{ name: "vectors", label: "Vetores de S", kind: "vectors", help: VECTORS_HELP, rows: 4, initial: "1, 0, 1\n2, 0, 2\n0, 1, 1" }],
  },
  "nucleo-e-imagem": {
    label: "Núcleo e imagem",
    aula: 15,
    goal: "Acha bases de Ker T e de Im T e confere o Teorema do Núcleo e da Imagem.",
    fields: [{ name: "matrix", label: "Matriz [T]", kind: "matrix", help: T_HELP, rows: 4, initial: "1 1 0\n0 1 1" }],
  },
  "matriz-transformacao": {
    label: "Matriz de uma transformação linear (e mudança de base)",
    aula: 16,
    goal: "Calcula [T] em relação às bases de partida e de chegada. Deixe [T] vazia para a mudança de base.",
    fields: [
      {
        name: "matrix",
        label: "Matriz [T] nas bases canônicas",
        kind: "matrix",
        help: `${T_HELP} Vazia: T = I (matriz de mudança de base).`,
        rows: 4,
        optional: true,
        initial: "1 2\n-1 0\n0 1",
      },
      { name: "partida", label: "Base de partida 𝓑ₚ", kind: "vectors", help: `${VECTORS_HELP} Vazia: base canônica.`, rows: 3, optional: true, initial: "1, 2\n3, -1" },
      { name: "chegada", label: "Base de chegada 𝓑꜀", kind: "vectors", help: `${VECTORS_HELP} Vazia: base canônica.`, rows: 3, optional: true, initial: "1, 0, 0\n1, 1, 0\n1, 1, 1" },
    ],
  },
  "composicao-transformacoes": {
    label: "Composição S ∘ T",
    aula: 17,
    goal: "Calcula [S ∘ T] = [S]·[T], uma entrada por passo.",
    fields: [
      { name: "s", label: "Matriz [S]", kind: "matrix", help: T_HELP, rows: 4, initial: "1 3\n2 5\n7 9" },
      { name: "t", label: "Matriz [T] (aplicada primeiro)", kind: "matrix", help: T_HELP, rows: 3, initial: "1 1\n1 -1" },
    ],
  },
};

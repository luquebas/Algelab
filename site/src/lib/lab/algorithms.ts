/** Algoritmos de `POST /lab/{algoritmo}` (ver `api/app/services/lab.py`). */
export const LAB_ALGORITHMS = ["escalonamento", "rref", "posto", "inversa-gauss-jordan"] as const;
export type LabAlgorithm = (typeof LAB_ALGORITHMS)[number];

export function isLabAlgorithm(value: string): value is LabAlgorithm {
  return (LAB_ALGORITHMS as readonly string[]).includes(value);
}

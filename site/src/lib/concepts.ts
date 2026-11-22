import { parse } from "yaml";

export interface Prereq {
  slug: string;
  peso: number;
}

export interface Concept {
  slug: string;
  titulo: string;
  bloco: number;
  ordem: number;
  /** `Aulas_ALGELIN/<nome da nota>` */
  nota: string;
  algoritmo: string | null;
  prereqs: Prereq[];
}

/** Lê `content/concepts.yaml` (validado no seed da API; aqui só o formato). */
export function parseConcepts(source: string): Concept[] {
  const data = parse(source) as { concepts?: unknown };
  if (!Array.isArray(data?.concepts)) throw new Error("concepts.yaml: falta a lista 'concepts'");
  return data.concepts.map((c: Record<string, unknown>) => {
    if (typeof c.slug !== "string" || typeof c.nota !== "string" || typeof c.titulo !== "string") {
      throw new Error(`concepts.yaml: conceito inválido: ${JSON.stringify(c)}`);
    }
    return {
      slug: c.slug,
      titulo: c.titulo,
      bloco: Number(c.bloco),
      ordem: Number(c.ordem),
      nota: c.nota,
      algoritmo: typeof c.algoritmo === "string" ? c.algoritmo : null,
      prereqs: Array.isArray(c.prereqs) ? (c.prereqs as Prereq[]) : [],
    };
  });
}

/** Nome da nota (sem pasta) do campo `nota`. */
export function noteName(nota: string): string {
  return nota.replace(/^.*\//, "");
}

/** Conceitos ensinados em cada nota, na ordem do curso. */
export function conceptsByNote(concepts: Concept[]): Map<string, Concept[]> {
  const map = new Map<string, Concept[]>();
  for (const c of [...concepts].sort((a, b) => a.ordem - b.ordem)) {
    const key = noteName(c.nota);
    map.set(key, [...(map.get(key) ?? []), c]);
  }
  return map;
}

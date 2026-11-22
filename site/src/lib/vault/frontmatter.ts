import { parse } from "yaml";

/** Campos do frontmatter das aulas usados pelo site (ver CLAUDE.md). */
export interface LessonFrontmatter {
  tipo: "aula";
  titulo: string;
  aula: number;
  bloco: number;
  tags: string[];
  pre_requisitos: string[];
  algoritmo: string | null;
  publicar: boolean;
  professor: string | null;
  disciplina: string | null;
}

export class FrontmatterError extends Error {}

/** Separa `---\n<yaml>\n---` do corpo. Sem frontmatter, `data` é `{}`. */
export function splitFrontmatter(source: string): { data: unknown; body: string } {
  const m = /^---\r?\n([\s\S]*?)\r?\n---[ \t]*(?:\r?\n|$)/.exec(source);
  if (!m) return { data: {}, body: source };
  return { data: parse(m[1]!) ?? {}, body: source.slice(m[0].length) };
}

function optionalString(v: unknown): string | null {
  return typeof v === "string" && v.trim() !== "" ? v : null;
}

function stringList(v: unknown, field: string): string[] {
  if (v === undefined || v === null) return [];
  if (!Array.isArray(v) || !v.every((x) => typeof x === "string")) {
    throw new FrontmatterError(`'${field}' precisa ser uma lista de textos`);
  }
  return v;
}

/** Valida o frontmatter de uma aula; erro com o nome do campo problemático. */
export function parseLessonFrontmatter(data: unknown): LessonFrontmatter {
  if (typeof data !== "object" || data === null) throw new FrontmatterError("frontmatter ausente");
  const d = data as Record<string, unknown>;
  if (d.tipo !== "aula") throw new FrontmatterError("'tipo' precisa ser 'aula'");
  if (typeof d.titulo !== "string" || d.titulo.trim() === "") {
    throw new FrontmatterError("'titulo' é obrigatório");
  }
  for (const field of ["aula", "bloco"] as const) {
    if (!Number.isInteger(d[field])) throw new FrontmatterError(`'${field}' precisa ser inteiro`);
  }
  if (typeof d.publicar !== "boolean") throw new FrontmatterError("'publicar' precisa ser true/false");
  return {
    tipo: "aula",
    titulo: d.titulo,
    aula: d.aula as number,
    bloco: d.bloco as number,
    tags: stringList(d.tags, "tags"),
    pre_requisitos: stringList(d.pre_requisitos, "pre_requisitos"),
    algoritmo: optionalString(d.algoritmo),
    publicar: d.publicar,
    professor: optionalString(d.professor),
    disciplina: optionalString(d.disciplina),
  };
}

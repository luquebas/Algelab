import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { slugify } from "../slug";
import { FrontmatterError, type LessonFrontmatter, parseLessonFrontmatter, splitFrontmatter } from "./frontmatter";

export const LESSONS_DIR = "Aulas_ALGELIN";

export interface LessonSource {
  /** Nome da nota (sem `.md`), como aparece nos wikilinks. */
  name: string;
  slug: string;
  frontmatter: LessonFrontmatter;
  body: string;
}

/** Converte o texto de uma nota; erro com o nome do arquivo se o frontmatter é inválido. */
export function parseLesson(name: string, source: string): LessonSource {
  const { data, body } = splitFrontmatter(source);
  try {
    return { name, slug: slugify(name), frontmatter: parseLessonFrontmatter(data), body };
  } catch (exc) {
    if (exc instanceof FrontmatterError) throw new FrontmatterError(`${name}.md: ${exc.message}`);
    throw exc;
  }
}

/** Lê (só lê) todas as aulas de `<vault>/Aulas_ALGELIN`, em ordem de aula. */
export function readLessons(vaultPath: string): LessonSource[] {
  const dir = join(vaultPath, LESSONS_DIR);
  const lessons = readdirSync(dir)
    .filter((f) => f.endsWith(".md"))
    .map((f) => parseLesson(f.slice(0, -3), readFileSync(join(dir, f), "utf8")));
  return sortLessons(lessons);
}

export function sortLessons(lessons: LessonSource[]): LessonSource[] {
  return [...lessons].sort((a, b) => a.frontmatter.aula - b.frontmatter.aula || a.name.localeCompare(b.name));
}

/** Só `publicar: true`, a menos que os rascunhos sejam pedidos (apenas em dev). */
export function selectLessons(lessons: LessonSource[], includeDrafts: boolean): LessonSource[] {
  const selected = lessons.filter((l) => includeDrafts || l.frontmatter.publicar);
  const slugs = new Set<string>();
  for (const l of selected) {
    if (slugs.has(l.slug)) throw new Error(`duas aulas com o mesmo slug: ${l.slug}`);
    slugs.add(l.slug);
  }
  return selected;
}

/** Wikilink → URL, só para as aulas selecionadas. */
export function makeResolver(lessons: LessonSource[], base: string): (target: string) => string | null {
  const byName = new Map(lessons.map((l) => [l.name.toLowerCase(), l.slug]));
  return (target) => {
    const name = target.replace(/^.*\//, "").replace(/\.md$/, "").toLowerCase();
    const slug = byName.get(name);
    return slug === undefined ? null : `${base}aulas/${slug}/`;
  };
}

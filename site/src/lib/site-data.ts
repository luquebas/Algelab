import { readFileSync } from "node:fs";
import { join } from "node:path";
import { type Concept, conceptsByNote, parseConcepts } from "./concepts";
import { type LessonSource, makeResolver, readLessons, selectLessons } from "./vault/load";
import { type RenderedLesson, renderLesson } from "./vault/render";

/** Dados do site no build: aulas do vault + grafo de conceitos. Só leitura. */
export interface Lesson extends LessonSource, RenderedLesson {
  concepts: Concept[];
  draft: boolean;
}

export interface SiteData {
  lessons: Lesson[];
  concepts: Concept[];
}

function requireEnv(name: string): string {
  const value = process.env[name];
  if (!value) throw new Error(`${name} não definido: configure o .env na raiz do repositório`);
  return value;
}

let cache: Promise<SiteData> | null = null;

export function getSiteData(): Promise<SiteData> {
  cache ??= loadSiteData();
  return cache;
}

async function loadSiteData(): Promise<SiteData> {
  const base = import.meta.env.BASE_URL.endsWith("/") ? import.meta.env.BASE_URL : `${import.meta.env.BASE_URL}/`;
  const includeDrafts = import.meta.env.DEV && process.env.INCLUIR_RASCUNHOS === "1";
  const sources = selectLessons(readLessons(requireEnv("VAULT_PATH")), includeDrafts);
  const concepts = parseConcepts(readFileSync(join(requireEnv("ALGELAB_ROOT"), "content", "concepts.yaml"), "utf8"));
  const byNote = conceptsByNote(concepts);
  const resolve = makeResolver(sources, base);

  const lessons = await Promise.all(
    sources.map(async (s) => {
      const rendered = await renderLesson(s.body, { file: `${s.name}.md`, base, resolve });
      for (const w of rendered.warnings) console.warn(`[vault] ${w}`);
      return { ...s, ...rendered, concepts: byNote.get(s.name) ?? [], draft: !s.frontmatter.publicar };
    }),
  );
  return { lessons, concepts };
}

import GithubSlugger from "github-slugger";
import type { Heading, Root } from "mdast";
import { toString } from "mdast-util-to-string";
import rehypeKatex from "rehype-katex";
import rehypeStringify from "rehype-stringify";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import remarkParse from "remark-parse";
import remarkRehype from "remark-rehype";
import { type Plugin, unified } from "unified";
import { visit } from "unist-util-visit";
import { remarkBlocks } from "./blocks";
import { remarkCallouts } from "./callouts";
import { remarkObsidianDisplayMath } from "./display-math";
import { remarkValidate } from "./validate";
import { remarkWikilinks, type WikilinkOptions } from "./wikilinks";

export interface TocEntry {
  depth: number;
  text: string;
  id: string;
}

export interface RenderOptions {
  /** Nome do arquivo, para as mensagens de erro. */
  file: string;
  /** Base das URLs do site (termina em `/`). */
  base: string;
  resolve: WikilinkOptions["resolve"];
}

export interface RenderedLesson {
  html: string;
  toc: TocEntry[];
  warnings: string[];
}

/** Remove o `# Título` inicial: a página já mostra o `titulo` do frontmatter. */
export const remarkStripTitle: Plugin<[], Root> = () => (tree) => {
  const first = tree.children[0];
  if (first?.type === "heading" && first.depth === 1) tree.children.shift();
};

/** Dá ids aos títulos (mesmo algoritmo de `headingAnchor`) e coleta o sumário (h2–h3). */
export const remarkHeadingIds: Plugin<[{ toc: TocEntry[] }], Root> = (options) => (tree) => {
  const slugger = new GithubSlugger();
  visit(tree, "heading", (node: Heading) => {
    const text = toString(node);
    const id = slugger.slug(text);
    node.data = { ...node.data, hProperties: { ...node.data?.hProperties, id } };
    if (node.depth === 2 || node.depth === 3) options.toc.push({ depth: node.depth, text, id });
  });
};

/** Markdown do vault → HTML. Lança erro se a nota usa sintaxe proibida. */
export async function renderLesson(markdown: string, options: RenderOptions): Promise<RenderedLesson> {
  const toc: TocEntry[] = [];
  const file = await unified()
    .use(remarkParse)
    .use(remarkGfm)
    .use(remarkMath)
    .use(remarkValidate, { file: options.file })
    .use(remarkObsidianDisplayMath)
    .use(remarkStripTitle)
    .use(remarkHeadingIds, { toc })
    .use(remarkCallouts)
    .use(remarkWikilinks, { resolve: options.resolve })
    .use(remarkBlocks, { base: options.base, file: options.file })
    .use(remarkRehype)
    .use(rehypeKatex, { strict: "ignore" })
    .use(rehypeStringify)
    .process(markdown);
  return {
    html: String(file),
    toc,
    warnings: file.messages.map((m) => {
      const cause = m.cause instanceof Error ? `: ${m.cause.message}` : "";
      return `${options.file}: linha ${m.line ?? "?"}: ${m.reason}${cause}`;
    }),
  };
}

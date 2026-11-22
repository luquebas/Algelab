import GithubSlugger from "github-slugger";
import type { Link, PhrasingContent, Root, Text } from "mdast";
import type { Plugin } from "unified";
import { SKIP, visit } from "unist-util-visit";

export interface Wikilink {
  target: string;
  heading: string | null;
  alias: string | null;
}

/** Conteúdo de `[[nota#seção|apelido]]` (sem os colchetes). */
export function parseWikilink(inner: string): Wikilink {
  const [ref, ...aliasParts] = inner.split("|");
  const alias = aliasParts.length > 0 ? aliasParts.join("|").trim() : null;
  const [target, ...headingParts] = ref!.split("#");
  const heading = headingParts.length > 0 ? headingParts.join("#").trim() : null;
  return { target: target!.trim(), heading: heading || null, alias: alias || null };
}

/** Mesmo id que os títulos recebem na página (ver `headingIds`). */
export function headingAnchor(heading: string): string {
  return new GithubSlugger().slug(heading);
}

export function wikilinkLabel(link: Wikilink): string {
  if (link.alias) return link.alias;
  return link.heading ? `${link.target} › ${link.heading}` : link.target;
}

export interface WikilinkOptions {
  /** URL da nota publicada, ou `null` se ela não é publicada (o link vira texto). */
  resolve: (target: string) => string | null;
}

const WIKILINK = /\[\[([^\]\n]+)\]\]/g;

/** Converte `[[...]]` em links para as notas publicadas e em texto para as demais. */
export function splitWikilinks(text: string, resolve: WikilinkOptions["resolve"]): PhrasingContent[] {
  const out: PhrasingContent[] = [];
  let last = 0;
  for (const m of text.matchAll(WIKILINK)) {
    if (m.index > last) out.push({ type: "text", value: text.slice(last, m.index) });
    const link = parseWikilink(m[1]!);
    const label = wikilinkLabel(link);
    const url = resolve(link.target);
    if (url === null) {
      out.push({ type: "text", value: label });
    } else {
      const href = link.heading ? `${url}#${headingAnchor(link.heading)}` : url;
      const node: Link = { type: "link", url: href, children: [{ type: "text", value: label }] };
      out.push(node);
    }
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push({ type: "text", value: text.slice(last) });
  return out;
}

export const remarkWikilinks: Plugin<[WikilinkOptions], Root> = (options) => (tree) => {
  visit(tree, "text", (node: Text, index, parent) => {
    if (parent === undefined || index === undefined || !node.value.includes("[[")) return;
    const parts = splitWikilinks(node.value, options.resolve);
    parent.children.splice(index, 1, ...(parts as typeof parent.children));
    return [SKIP, index + parts.length];
  });
};

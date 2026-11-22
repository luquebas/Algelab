/**
 * Quando tocar a animação de entrada (título e matriz da home).
 *
 * Bug corrigido: ao voltar para a home (botão voltar ou link, com a transição de página
 * do navegador), a entrada recomeçava do zero. Com a pintura congelada pela transição,
 * título e números ficavam presos no primeiro quadro (invisíveis) até um clique.
 * Agora a entrada só toca na primeira visita; nos outros casos o conteúdo já aparece.
 *
 * `installEntrancePolicy` roda inline no <head> (Base.astro injeta `toString()` dela),
 * por isso é autocontida: não pode usar nada de fora da própria função.
 */

/** Atributo em <html> que desliga a entrada animada (ver global.css). */
export const ENTRANCE_ATTR = "data-entrance";

export interface EntranceWindow {
  document: { documentElement: { setAttribute(name: string, value: string): void } };
  performance?: { getEntriesByType?(type: string): { type?: string }[] };
  addEventListener(type: string, listener: (event: { viewTransition?: unknown; persisted?: boolean }) => void): void;
}

export function installEntrancePolicy(w: EntranceWindow): void {
  const off = () => w.document.documentElement.setAttribute("data-entrance", "off");
  let navType: string | undefined;
  try {
    navType = w.performance?.getEntriesByType?.("navigation")?.[0]?.type;
  } catch {
    navType = undefined;
  }
  // Voltar/avançar no histórico: a pessoa já viu a página.
  if (navType === "back_forward") off();
  // Chegou por transição de página (link entre páginas do site).
  w.addEventListener("pagereveal", (e) => {
    if (e.viewTransition) off();
  });
  // Restaurada do cache de páginas (bfcache).
  w.addEventListener("pageshow", (e) => {
    if (e.persisted) off();
  });
}

/** Código do script inline do <head>. */
export function entranceInlineScript(): string {
  return `(${installEntrancePolicy.toString()})(window);`;
}

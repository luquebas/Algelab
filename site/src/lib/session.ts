/**
 * Para onde voltar depois de entrar (`/entrar?next=/exercicios/rref/`).
 *
 * Só aceita caminhos do próprio site: evita que um link `?next=https://outro.site`
 * mande a pessoa para fora depois do login (redirecionamento aberto).
 */
export function safeNext(next: string | null, fallback: string): string {
  if (!next || !next.startsWith("/") || next.startsWith("//") || next.includes("\\")) return fallback;
  return next;
}

/** Link de entrar que volta para a página atual. */
export function loginHref(base: string, current: string): string {
  return `${base}entrar/?next=${encodeURIComponent(current)}`;
}

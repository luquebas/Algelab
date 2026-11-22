const ORDINAIS = "Primeira|Segunda|Terceira|Quarta|Quinta|Sexta|Sétima|Oitava|Nona|Décima";

/** " — Primeira Aula" ou " — Aula 1" no fim do título. */
const SUFIXO_AULA = new RegExp(`\\s*[—–-]\\s*(?:(?:${ORDINAIS})\\s+Aula|Aula\\s+\\d+)\\s*$`, "i");

/**
 * Título da aula sem o "— Primeira Aula" / "— Aula 1" do fim: o site já mostra o número.
 * Só muda a exibição; o frontmatter no vault continua igual.
 */
export function shortLessonTitle(titulo: string): string {
  const short = titulo.replace(SUFIXO_AULA, "").trim();
  return short.length > 0 ? short : titulo;
}

export interface HeadingPos {
  id: string;
  /** Distância do topo da janela até o título (getBoundingClientRect().top). */
  top: number;
}

/**
 * Seção que o leitor está lendo: o último título que já passou da linha `offset`
 * (em px a partir do topo). Antes do primeiro título, nenhuma.
 * `headings` vem na ordem do documento.
 */
export function activeHeading(headings: readonly HeadingPos[], offset: number): string | null {
  let active: string | null = null;
  for (const h of headings) {
    if (h.top <= offset) active = h.id;
    else break;
  }
  return active;
}

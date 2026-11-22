import { describe, expect, it } from "vitest";
import { shortLessonTitle } from "./lesson-title";

describe("shortLessonTitle", () => {
  it("tira o ordinal da aula (títulos reais do vault)", () => {
    expect(shortLessonTitle("Sistemas de Equações Lineares — Primeira Aula")).toBe("Sistemas de Equações Lineares");
    expect(shortLessonTitle("Sistemas de Equações Lineares e Matrizes — Terceira Aula")).toBe(
      "Sistemas de Equações Lineares e Matrizes",
    );
    expect(shortLessonTitle("Aplicações de Sistemas Lineares — Quinta Aula")).toBe("Aplicações de Sistemas Lineares");
    expect(shortLessonTitle("Transformações Lineares — Primeira Aula")).toBe("Transformações Lineares");
  });

  it("tira o formato numérico", () => {
    expect(shortLessonTitle("Espaços Vetoriais — Aula 1")).toBe("Espaços Vetoriais");
    expect(shortLessonTitle("Espaços Vetoriais — Aula 12")).toBe("Espaços Vetoriais");
  });

  it("mantém subtítulos que dizem o assunto", () => {
    for (const t of [
      "Espaços Vetoriais — Subespaços Vetoriais",
      "Operações com Matrizes — Parte 2: Transposta, Simétrica e Antissimétrica",
      "Espaços Vetoriais — Construindo Novos Subespaços (Interseção, Soma, Soma Direta)",
      "Multiplicação de Matrizes",
    ]) {
      expect(shortLessonTitle(t)).toBe(t);
    }
  });

  it("não mexe em 'Aula' no meio do título", () => {
    expect(shortLessonTitle("Aula de revisão — Matrizes")).toBe("Aula de revisão — Matrizes");
  });

  it("aceita hífen e travessão curto", () => {
    expect(shortLessonTitle("Matrizes - Segunda Aula")).toBe("Matrizes");
    expect(shortLessonTitle("Matrizes – Segunda aula")).toBe("Matrizes");
  });

  it("nunca devolve vazio", () => {
    expect(shortLessonTitle("— Primeira Aula")).toBe("— Primeira Aula");
  });
});

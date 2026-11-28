---
tipo: lista
titulo: "Lista de Exercícios Semana 7 — Álgebra Linear (MCTB001-17, Q3 2026)"
disciplina: Álgebra Linear (MCTB001-17)
professor: Edson Alex Arrazola Iriarte
instituicao: UFABC - CMCC
periodo: 2026.3
bloco: 5
tags: [lista, exercicios, multiplicacao-de-matrizes, transformacoes-lineares, nucleo, injetora]
conceitos: ["[[06 - Multiplicação de Matrizes]]", "[[15 - Transformações Lineares]]"]
fonte: LISTA COMPLEMENTAR 3 (SEMANA 7)_Q3_2026.pdf
status: rascunho
publicar: false
---

# Lista de Exercícios Semana 7 — Álgebra Linear (Q3 2026)

Transcrita do PDF `LISTA COMPLEMENTAR 3 (SEMANA 7)_Q3_2026.pdf` do vault. O PDF tem duas seções que começam no 1; aqui as questões de Transformações Lineares (1 a 4 no PDF) viraram 4 a 7.

**1.** *(Multiplicação de Matrizes)* Decida se cada uma das afirmações abaixo é verdadeira ou falsa. Justifique suas respostas. %% conceito: multiplicacao %%
- (a) $(AB)^2 = A^2B^2$, para quaisquer matrizes quadradas $A$ e $B$ de mesma ordem.
- (b) $(A + B)^2 = A^2 + 2AB + B^2$, para quaisquer matrizes quadradas $A$ e $B$ de mesma ordem.

**2.** *(Multiplicação de Matrizes)* Uma matriz quadrada $A$ é chamada **idempotente** se $A^2 = A$.
- (a) Mostre que nesse caso $(I - A)^2 = I - A$. %% conceito: multiplicacao %%
- (b) Mostre que nesse caso $2A - I$ é invertível e é sua própria inversa. %% conceito: matriz-inversa %%

**3.** *(Multiplicação de Matrizes)* Encontre, se existir, uma matriz $X$ que satisfaz a equação %% conceito: matriz-inversa %%
- (a) $AX + B = BC$.
- (b) $BX + AB = CX$.

**4.** *(Transformações Lineares, questão 1)* Considere as aplicações abaixo. Decida se cada uma é uma transformação linear. Justifique suas respostas. %% conceito: transformacoes-lineares %%
- (a) $T_1: \mathbb{R}^2 \to \mathbb{R}^2$, definida por $T_1(x, y) = (x + y + 1, 2x - y)$.
- (b) $T_2: \mathbb{R}^2 \to \mathbb{R}^2$, definida por $T_2(x, y) = (x + y, 2x - y)$.
- (c) $T_3: \mathbb{R}^2 \to \mathbb{R}^2$, definida por $T_3(x, y) = (xy, 2x - y)$.

**5.** *(Transformações Lineares, questão 2)* Seja $T: \mathbb{R}^3 \to \mathbb{R}^2$ uma transformação linear definida por $T(x, y, z) = (x - y, x - z)$.
- (a) Verifique se os vetores $(0, 0, 0)$, $(1, 1, 1)$ e $(1, 1, 0)$ pertencem ao núcleo de $T$. %% conceito: nucleo-e-imagem %%
- (b) Determine uma base e a dimensão do núcleo de $T$. %% conceito: nucleo-e-imagem %%
- (c) A transformação $T$ é injetora? Justifique. %% conceito: injetora %%

**6.** *(Transformações Lineares, questão 3)* Seja $S: \mathbb{R}^3 \to \mathbb{R}^2$ uma transformação linear definida por $S(x, y, z) = (x - y, 2x - 2y)$. Determine uma base e a dimensão de $\operatorname{Ker} S$. %% conceito: nucleo-e-imagem %%

**7.** *(Transformações Lineares, questão 4)* Seja $T: \mathcal{P}_2 \to \mathbb{R}^2$ uma transformação linear definida por
$$T(a + bx + cx^2) = (a - b, b + c)$$
- (a) Verifique quais polinômios $3 - 2x + 5x^2$, $x - x^2$, $0 + 0x + 0x^2$, $2 + 2x - 2x^2$ pertencem ao núcleo de $T$. %% conceito: nucleo-e-imagem %%
- (b) Determine uma base para $\operatorname{Ker} T$. %% conceito: nucleo-e-imagem %%
- (c) $T$ é injetora? Justifique. %% conceito: injetora %%

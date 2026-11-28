---
tipo: lista
titulo: "Lista de Exercícios 3 — Álgebra Linear (MCTB001-17, Q3 2026)"
disciplina: Álgebra Linear (MCTB001-17)
professor: Edson Alex Arrazola Iriarte
instituicao: UFABC - CMCC
periodo: 2026.3
bloco: 3
tags: [lista, exercicios, determinantes, transformacoes-lineares, mudanca-de-base, autovalores, diagonalizacao]
conceitos: ["[[18 - Determinantes]]", "[[15 - Transformações Lineares]]", "[[16 - Matriz de uma Transformação Linear]]", "[[17 - Composição e Transformações do Plano]]", "[[19 - Autovalores e Autovetores]]", "[[20 - Diagonalização de Operadores]]"]
fonte: LISTA COMPLEMENTAR 2_Q3_2026.pdf
status: rascunho
publicar: false
---

# Lista de Exercícios 3 — Álgebra Linear (Q3 2026)

Transcrita do PDF `LISTA COMPLEMENTAR 2_Q3_2026.pdf` do vault (o PDF se chama "Lista de Exercícios 3"). Os itens (i), (ii), (iii)… do PDF viraram (a), (b), (c)…

**1.** Sem calcular diretamente o determinante, explique por que $x = 0$ e $x = 2$ satisfazem a equação:
$$\det\begin{pmatrix} x^2 & x & 2\\ 2 & 1 & 1\\ 0 & 0 & -5 \end{pmatrix} = 0$$

**2.** Mostre que $\det(A) = 0$ sem calcular o determinante diretamente:
- (a) $A = \begin{pmatrix} -2 & 8 & 1 & 4\\ 3 & 2 & 5 & 1\\ 1 & 10 & 6 & 5\\ 4 & -6 & 4 & -3 \end{pmatrix}$
- (b) $A = \begin{pmatrix} -4 & 1 & 1 & 1 & 1\\ 1 & -4 & 1 & 1 & 1\\ 1 & 1 & -4 & 1 & 1\\ 1 & 1 & 1 & -4 & 1\\ 1 & 1 & 1 & 1 & -4 \end{pmatrix}$

**3.** Sejam $A$ e $B$ matrizes de ordem $n$ tais que $\det(A) = 3$ e $\det(B) = -2$. Calcule
- (a) $\det(AB)$
- (b) $\det(A^2)$
- (c) $\det(B^{-1}A)$
- (d) $\det(2A)$
- (e) $\det(3B^t)$
- (f) $\det(AA^t)$

**4.** Se $B$ é invertível, mostre que $\det(B^{-1}AB) = \det(A)$.

**5.** Indique se a afirmação dada é verdadeira ou falsa. Justifique.
- (a) $\det(I + A) = 1 + \det(A)$
- (b) $\det(A^4) = [\det(A)]^4$
- (c) $\det(3A) = 3\det(A)$

**6.** Se $A, B, C$ e $D$ são matrizes quadradas de ordem $n$ tais que $A$ e $B$ são matrizes invertíveis e $C$ e $D$ são matrizes não nulas, calcule
$$A \cdot (A^{-1}C + B^{-1}D) \cdot B$$
%% conceito: matriz-inversa %%

**7.** Ache uma aplicação linear $T: \mathbb{R}^3 \to \mathbb{R}^4$ cuja imagem é gerada por $(1, 2, 0, -4)$ e $(2, 0, -1, -3)$. %% conceito: nucleo-e-imagem %%

**8.** Ache uma aplicação linear $T: \mathbb{R}^4 \to \mathbb{R}^3$ cujo núcleo seja gerado por $(1, 2, 3, 4)$ e $(0, 1, 1, 1)$. %% conceito: nucleo-e-imagem %%

**9.** Seja $T: M_2(\mathbb{R}) \to M_2(\mathbb{R})$ uma transformação linear definida por $T(X) = XM - MX$, onde
$$M = \begin{pmatrix} 1 & 2\\ 0 & 3 \end{pmatrix}.$$
Ache uma base e a dimensão do núcleo de $T$. %% conceito: nucleo-e-imagem %%

**10.** Sejam $T$ uma rotação, no plano, anti-horária de $45^\circ$ e $S$ uma dilatação, no plano, de $\sqrt{2}$. Determine $S \circ T$. %% conceito: transformacoes-do-plano %%

**11.** Sejam $T: \mathbb{R}^2 \to \mathbb{R}^3$ e $S: \mathbb{R}^3 \to \mathbb{R}^2$ definidas por
$$T(x, y) = (2x, x - y, y) \quad\text{e}\quad S(x, y, z) = (y - z, z - x),$$
respectivamente. Determine $[T \circ S]$ e $[S \circ T]$. %% conceito: composicao %%

**12.** Seja o operador linear $T(x, y) = (2x + 4y, 3x + 6y)$. Existe $T^{-1}$? Justifique. %% conceito: injetora %%

**13.** Seja o operador linear $T(x, y, z) = (x + y - 2z, x + 2y + z, 2x + 2y - 3z)$.
- (a) Mostre que $T$ é injetora e sobrejetora (isomorfismo). %% conceito: injetora %%
- (b) Determine a matriz $[T]$ e encontre sua inversa $[T]^{-1}$. %% conceito: matriz-inversa %%
- (c) Use que $[T^{-1}] = [T]^{-1}$ para encontrar $T^{-1}(x, y, z)$. %% conceito: matriz-de-uma-transformacao %%

**14.** Para a transformação linear do Exemplo 1, encontre $[T]^{\mathcal{B}_p}_{\mathcal{B}_c}$, onde %% conceito: matriz-de-uma-transformacao %%
- (a) $\mathcal{B}_p$ é a base canônica de $\mathbb{R}^2$ e $\mathcal{B}_c = \{w_1, w_2, w_3\}$
- (b) $\mathcal{B}_p = \{v_1, v_2\}$ e $\mathcal{B}_c$ é a base canônica de $\mathbb{R}^3$

**15.** Encontre a matriz de mudança de base $[I]^{\mathcal{B}_p}_{\mathcal{B}_c}$, onde %% conceito: mudanca-de-base %%
- (a) $\mathcal{B}_p$ é a base canônica de $\mathbb{R}^3$ e $\mathcal{B}_c = \{(1, 1, 0); (0, 1, 1); (1, 0, 1)\}$
- (b) $\mathcal{B}_p = \{(1, 1, 0); (0, 1, 1); (1, 0, 1)\}$ e $\mathcal{B}_c$ é a base canônica de $\mathbb{R}^3$

**16.** Sejam $\lambda$ um autovalor da matriz $A \in M_n(\mathbb{R})$ e $v$ um autovetor associado. Mostre que $\lambda^2$ é um autovalor da matriz $A^2$ e $v$ o autovetor associado. %% conceito: autovalores %%

**17.** Seja $A \in M_n(\mathbb{R})$ tal que seu polinômio característico é $p(\lambda) = (\lambda - 2)(\lambda - 3)(\lambda + 5)$. Mostre que $\det(A) = -30$. %% conceito: autovalores %%

**18.** Seja $T: \mathbb{R}^3 \to \mathbb{R}^3$ definida por $T(x, y, z) = (-x - y + z, -x - y + z, x + y - z)$.
- (a) Encontre uma base e a dimensão para $\operatorname{Ker} T$ e para $\operatorname{Im} T$. %% conceito: nucleo-e-imagem %%
- (b) $T$ é invertível? %% conceito: injetora %%
- (c) Encontre a matriz canônica $[T]$ e calcule $\det([T])$. Esta matriz é invertível? Justifique. %% conceito: determinantes %%
- (d) Encontre os autovalores de $T$ e os autoespaços associados. %% conceito: autovalores %%

**19.** Repita o exercício anterior para $T(x, y, z) = (4x + z, 2x + 3y + 2z, x + 4z)$ e verifique que o operador é diagonalizável, encontrando uma base $\mathcal{B}$ para $\mathbb{R}^3$ formada por autovetores de $T$. %% conceito: diagonalizacao %%

**20.** Seja $\mathcal{B} = \{v_1, v_2, v_3\}$ uma base para o espaço $\mathbb{R}^3$. Suponha que $T: \mathbb{R}^3 \to \mathbb{R}^3$ é um operador linear tal que $T(v_1) = v_1 - v_3$, $T(v_2) = -v_2$, $T(v_3) = v_2 + v_3$. Encontre a matriz $[T]^{\mathcal{B}}_{\mathcal{B}}$. %% conceito: matriz-de-uma-transformacao %%

**21.** Repita o exercício anterior se $T(v_1) = 2v_1$, $T(v_2) = 3v_2$, $T(v_3) = -4v_3$. %% conceito: matriz-de-uma-transformacao %%

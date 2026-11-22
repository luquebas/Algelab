"""Parâmetros do domínio e da recomendação (``docs/recomendacao.md``, seção "Parâmetros").

Ficam todos aqui, e não espalhados pelo código. Mudou um valor? Rode o script de referência
(``docs/recomendacao_ref.py``) e os testes: os cenários A–D precisam continuar passando.
"""

DECAY = 0.85  # peso da k-ésima tentativa mais recente: DECAY**k (k = 0 é a última)
PRIOR = 0.5  # domínio presumido sem dados
PRIOR_N = 2.0  # força do prior, em "tentativas fictícias"
MIN_EVIDENCE = 3.0  # abaixo disso o domínio é "sem_dados"
FRACO = 0.6  # score < 0.6 → fraco
DOMINADO = 0.8  # score ≥ 0.8 → dominado

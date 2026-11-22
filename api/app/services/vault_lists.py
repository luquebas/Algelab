"""Leitura das listas de exercícios do vault (``Exercicios_ALGELIN/*.md``).

Cada item de questão (ex.: 4(b)) vira um exercício com ``id`` estável derivado do arquivo e
do número: ``Lista 1 (2019.1) - Sistemas Lineares.md``, questão 4(b) → ``lista1-2019-q4b``.

Formato reconhecido (o das listas atuais):

- questão: linha que começa com ``**4)**`` ou ``**4.**``;
- item: linha que começa com ``(b)``, ``b)``, ``- (b)`` ou ``- b)``;
- texto antes do primeiro item é o enunciado comum da questão.

Conceito: ``%% conceito: slug %%`` no item (ou no enunciado comum) tem prioridade; senão o
conceito vem do tipo da questão computável; senão, do primeiro conceito da primeira aula
listada em ``conceitos`` no frontmatter. O módulo só lê o vault.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from algelab import Matrix, rank, rref, solve
from app.services.latex_math import find_matrices, parse_cases

_FRONTMATTER = re.compile(r"\A﻿?---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_QUESTION = re.compile(r"^\*\*(\d+)[.)]\*\*[ \t]*", re.MULTILINE)
_ITEM = re.compile(r"^[ \t]*(?:-[ \t]+)?(?:\(([a-z])\)|([a-z])\))[ \t]+", re.MULTILINE)
_CONCEPT_MARK = re.compile(r"%%\s*conceito:\s*([a-z0-9-]+)\s*%%")
_COMMENT = re.compile(r"%%.*?%%", re.DOTALL)
_WIKILINK = re.compile(r"\[\[([^\]|#]+)")

# Tipo de questão computável → conceito (o slug que tem esse algoritmo no grafo).
OP_CONCEPT: dict[str, str] = {
    "escalonamento": "escalonamento",
    "rref": "rref",
    "posto": "posto",
    "classificacao": "teorema-do-posto",
    "solucao": "solucao-parametrica",
    "inversa": "matriz-inversa",
}


class VaultListError(ValueError):
    """Lista mal formada ou que cita um conceito inexistente."""


@dataclass(frozen=True)
class ListItem:
    question: str  # "4"
    item: str | None  # "b", ou None se a questão não tem itens
    stem: str  # enunciado comum da questão
    text: str  # texto do item ("" se a questão não tem itens)

    @property
    def label(self) -> str:
        return f"{self.question}({self.item})" if self.item else self.question

    @property
    def body(self) -> str:
        return f"{self.stem}\n\n{self.text}".strip() if self.text else self.stem


@dataclass(frozen=True)
class VaultList:
    file: str
    slug: str
    frontmatter: Mapping[str, Any]
    lessons: tuple[str, ...]  # nomes das notas citadas em `conceitos`
    items: tuple[ListItem, ...]


@dataclass(frozen=True)
class ExerciseSpec:
    id: str
    concept_slug: str
    dificuldade: int
    tipo: str  # "computavel" | "aberta"
    enunciado_md: str
    enunciado: dict[str, Any] | None
    resposta: dict[str, Any] | None
    fonte: dict[str, Any]
    secondary: tuple[tuple[str, float], ...] = field(default=())


def _ascii(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


def list_slug(filename: str) -> str:
    """``Lista 1 (2019.1) - Sistemas Lineares.md`` → ``lista1-2019``;
    ``Lista Complementar 1 (2026 Q3).md`` → ``lista-complementar1-2026``."""
    stem = Path(filename).stem
    m = re.match(r"^(?P<name>[^(]+?)\s*\((?P<period>[^)]*)\)", stem)
    if not m:
        raise VaultListError(f"{filename}: nome fora do padrão 'Lista N (período) - Título'")
    name = _ascii(m.group("name")).lower().strip()
    name = re.sub(r"\s+(\d)", r"\1", name)  # "lista 1" → "lista1"
    name = re.sub(r"[^a-z0-9]+", "-", name).strip("-")
    year = re.search(r"\d{4}", m.group("period"))
    return f"{name}-{year.group(0)}" if year else name


def _split(pattern: re.Pattern[str], text: str) -> tuple[str, list[tuple[re.Match[str], str]]]:
    """Texto antes do primeiro marcador e, para cada marcador, o trecho até o próximo."""
    matches = list(pattern.finditer(text))
    head = text[: matches[0].start()] if matches else text
    parts = [
        (m, text[m.end() : matches[i + 1].start() if i + 1 < len(matches) else len(text)])
        for i, m in enumerate(matches)
    ]
    return head, parts


def parse_list(text: str, filename: str) -> VaultList:
    fm_match = _FRONTMATTER.match(text)
    if not fm_match:
        raise VaultListError(f"{filename}: sem frontmatter")
    frontmatter = yaml.safe_load(fm_match.group(1)) or {}
    if frontmatter.get("tipo") != "lista":
        raise VaultListError(f"{filename}: frontmatter sem 'tipo: lista'")
    lessons = tuple(
        w.strip() for link in frontmatter.get("conceitos") or [] for w in _WIKILINK.findall(link)
    )
    _, questions = _split(_QUESTION, text[fm_match.end() :])
    items: list[ListItem] = []
    seen: set[str] = set()
    for qm, qbody in questions:
        number = qm.group(1)
        stem, parts = _split(_ITEM, qbody)
        if not parts:
            items.append(ListItem(number, None, stem.strip(), ""))
        for im, ibody in parts:
            letter = im.group(1) or im.group(2)
            marker = im.group(0).strip().lstrip("- ").strip()
            items.append(ListItem(number, letter, stem.strip(), f"{marker} {ibody.strip()}"))
        for it in items[-max(len(parts), 1) :]:
            if it.label in seen:
                raise VaultListError(f"{filename}: questão {it.label} repetida")
            seen.add(it.label)
    return VaultList(filename, list_slug(filename), frontmatter, lessons, tuple(items))


# ---------- tipo e gabarito ----------


def _has(stem: str, *words: str) -> bool:
    s = _ascii(stem).lower()
    return any(_ascii(w).lower() in s for w in words)


def _rref_parts(stem: str) -> list[str]:
    parts = ["rref"]
    if _has(stem, "posto"):
        parts.append("posto")
    if _has(stem, "nulidade"):
        parts.append("nulidade")
    return parts


def classify_item(item: ListItem) -> tuple[str, dict[str, Any], dict[str, Any]] | None:
    """``(op, enunciado, resposta)`` se o item é computável; ``None`` se é aberta."""
    stem, text = item.stem, item.text or item.stem
    if _has(stem, "prove", "mostre", "demonstre", "discuta"):
        return None
    if _has(stem, "escada reduzida", "escalonada reduzida"):
        matrices = find_matrices(text)
        if len(matrices) == 1:
            m = matrices[0]
            parts = _rref_parts(stem)
            r = rank(m).rank
            reduced = rref(m).matrix.to_json()
            return (
                "rref",
                {"op": "rref", "matrix": m.to_json(), "partes": parts},
                {"matrix": reduced, "rank": r, "nullity": m.ncoef - r},
            )
    if _has(stem, "resolva"):
        system = parse_cases(text)
        if system is not None:
            result = solve(system.matrix)
            sol = result.solution
            resposta: dict[str, Any] = {"kind": result.classification.kind.value}
            if sol is not None:
                resposta["particular"] = [str(x) for x in sol.particular]
                resposta["directions"] = [[str(x) for x in d] for d in sol.directions]
            enunciado = {
                "op": "solucao",
                "matrix": system.matrix.to_json(),
                "variables": list(system.variables),
            }
            return "solucao", enunciado, resposta
    return None


def _difficulty(m: Matrix) -> int:
    cells = m.nrows * m.ncoef
    return 1 if cells <= 4 else 2 if cells <= 12 else 3


def build_exercises(
    vlist: VaultList,
    concepts_by_lesson: Mapping[str, Sequence[str]],
    known_concepts: set[str],
) -> list[ExerciseSpec]:
    """Exercícios de uma lista. ``concepts_by_lesson``: nome da nota → slugs (na ordem)."""
    default_concept: str | None = None
    for lesson in vlist.lessons:
        if concepts_by_lesson.get(lesson):
            default_concept = concepts_by_lesson[lesson][0]
            break
    out: list[ExerciseSpec] = []
    for item in vlist.items:
        mark = _CONCEPT_MARK.search(item.text) or _CONCEPT_MARK.search(item.stem)
        computed = classify_item(item)
        if mark:
            concept = mark.group(1)
        elif computed:
            concept = OP_CONCEPT[computed[0]]
        elif default_concept:
            concept = default_concept
        else:
            raise VaultListError(
                f"{vlist.file}: questão {item.label} sem conceito (nenhuma aula de "
                "'conceitos' está no grafo; marque com %% conceito: slug %%)"
            )
        if concept not in known_concepts:
            raise VaultListError(
                f"{vlist.file}: questão {item.label}: conceito {concept!r} não existe"
            )
        enunciado_md = _COMMENT.sub("", item.body).strip()
        fonte = {"arquivo": vlist.file, "questao": item.label}
        ex_id = f"{vlist.slug}-q{item.question}{item.item or ''}"
        if computed:
            op, enunciado, resposta = computed
            secondary: tuple[tuple[str, float], ...] = ()
            if op == "rref" and "posto" in enunciado["partes"] and concept != "posto":
                secondary = (("posto", 0.5),)
            matrix = Matrix.from_json(enunciado["matrix"])
            out.append(
                ExerciseSpec(
                    ex_id,
                    concept,
                    _difficulty(matrix),
                    "computavel",
                    enunciado_md,
                    enunciado,
                    resposta,
                    fonte,
                    secondary,
                )
            )
        else:
            out.append(ExerciseSpec(ex_id, concept, 2, "aberta", enunciado_md, None, None, fonte))
    return out

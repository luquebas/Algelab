/**
 * Campos de resposta de cada tipo de exercício e a montagem do JSON que a API corrige
 * (formatos em `api/app/services/grading.py`). Só valida a forma: quem decide se está
 * certo é o servidor.
 */

import type { Exercise } from "../api/client";
import { MatrixTextError, parseMatrixText, parseScalar, type MatrixJson } from "../matrix-text";

export type FieldKind = "matrix" | "int" | "kind" | "vector" | "vectors" | "invertible" | "self";

export interface FieldSpec {
  name: string;
  label: string;
  kind: FieldKind;
  help?: string;
  /** Campo que só vale com outro campo num valor (ex.: a inversa só se for invertível). */
  showIf?: { field: string; notIn: string[] };
}

export type Fields = Record<string, string>;

export class AnswerError extends Error {}

const MATRIX_HELP = "Uma linha por linha, entradas separadas por espaço, frações como 3/2.";

/** Número de incógnitas de um exercício de sistema. */
export function variableNames(ex: Exercise): string[] {
  const names = ex.enunciado?.variables;
  if (names?.length) return names;
  const m = ex.enunciado?.matrix as MatrixJson | undefined;
  const n = m ? m.rows[0]!.length - m.aug : 0;
  return Array.from({ length: n }, (_, i) => `x_${i + 1}`);
}

export function answerFields(ex: Exercise): FieldSpec[] {
  if (ex.tipo === "aberta") {
    return [{ name: "self", label: "Compare com a sua resolução: você acertou?", kind: "self" }];
  }
  const op = ex.enunciado?.op;
  const partes = ex.enunciado?.partes ?? ["rref"];
  switch (op) {
    case "escalonamento":
      return [{ name: "matrix", label: "Forma escalonada", kind: "matrix", help: MATRIX_HELP }];
    case "rref": {
      const fields: FieldSpec[] = [];
      if (partes.includes("rref")) {
        fields.push({ name: "matrix", label: "Forma escalonada reduzida", kind: "matrix", help: MATRIX_HELP });
      }
      if (partes.includes("posto")) fields.push({ name: "rank", label: "Posto", kind: "int" });
      if (partes.includes("nulidade")) {
        fields.push({ name: "nullity", label: "Nulidade", kind: "int", help: "Colunas menos o posto." });
      }
      return fields;
    }
    case "posto":
      return [{ name: "rank", label: "Posto", kind: "int" }];
    case "classificacao":
      return [{ name: "kind", label: "O sistema é", kind: "kind" }];
    case "solucao": {
      const vars = variableNames(ex).join(", ");
      const onlyIfPossible = { field: "kind", notIn: ["", "SI"] };
      return [
        { name: "kind", label: "O sistema é", kind: "kind" },
        {
          name: "particular",
          label: `Uma solução particular (${vars})`,
          kind: "vector",
          help: "Valores separados por vírgula, na ordem das incógnitas.",
          showIf: onlyIfPossible,
        },
        {
          name: "directions",
          label: "Direções (uma por variável livre)",
          kind: "vectors",
          help: "Um vetor por linha. Deixe vazio se o sistema for SPD.",
          showIf: onlyIfPossible,
        },
      ];
    }
    case "inversa":
      return [
        { name: "invertible", label: "A matriz é invertível?", kind: "invertible" },
        {
          name: "inverse",
          label: "Inversa",
          kind: "matrix",
          help: MATRIX_HELP,
          showIf: { field: "invertible", notIn: ["", "nao"] },
        },
      ];
    default:
      throw new AnswerError(`tipo de exercício desconhecido: ${String(op)}`);
  }
}

export function isVisible(field: FieldSpec, fields: Fields): boolean {
  if (!field.showIf) return true;
  return !field.showIf.notIn.includes(fields[field.showIf.field] ?? "");
}

function required(fields: Fields, spec: FieldSpec): string {
  const v = (fields[spec.name] ?? "").trim();
  if (!v && spec.kind !== "vectors") throw new AnswerError(`Preencha: ${spec.label.toLowerCase()}.`);
  return v;
}

function matrix(text: string, label: string): MatrixJson {
  try {
    return parseMatrixText(text);
  } catch (e) {
    throw new AnswerError(`${label}: ${(e as MatrixTextError).message}.`);
  }
}

function vector(text: string, n: number, label: string): string[] {
  const parts = text.split(/[\s,;]+/).filter(Boolean);
  if (parts.length !== n) throw new AnswerError(`${label}: são ${n} valores, um por incógnita.`);
  try {
    return parts.map(parseScalar);
  } catch (e) {
    throw new AnswerError(`${label}: ${(e as MatrixTextError).message}.`);
  }
}

/** Monta a `resposta` da tentativa a partir dos campos preenchidos. */
export function buildAnswer(ex: Exercise, fields: Fields): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const spec of answerFields(ex)) {
    if (!isVisible(spec, fields)) continue;
    const v = required(fields, spec);
    switch (spec.kind) {
      case "self":
        out.self_assessment = v === "sim";
        break;
      case "matrix":
        out[spec.name === "inverse" ? "inverse" : "matrix"] = matrix(v, spec.label);
        break;
      case "int":
        if (!/^-?\d+$/.test(v)) throw new AnswerError(`${spec.label}: use um número inteiro.`);
        out[spec.name] = Number(v);
        break;
      case "kind":
        if (!["SPD", "SPI", "SI"].includes(v)) throw new AnswerError("Escolha SPD, SPI ou SI.");
        out.kind = v;
        break;
      case "invertible":
        out.invertible = v === "sim";
        break;
      case "vector":
        out.particular = vector(v, variableNames(ex).length, spec.label);
        break;
      case "vectors": {
        const n = variableNames(ex).length;
        out.directions = v
          .split(/\r?\n/)
          .map((l) => l.trim())
          .filter(Boolean)
          .map((l, i) => vector(l, n, `Direção ${i + 1}`));
        break;
      }
    }
  }
  return out;
}

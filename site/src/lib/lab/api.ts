import type { MatrixJson } from "../matrix-text";
import type { LabResult } from "./types";

export const DEFAULT_API_URL = "http://127.0.0.1:8000";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number | null,
  ) {
    super(message);
  }
}

/** Mensagem do campo `detail` do FastAPI (texto, ou lista de erros do Pydantic). */
export function errorMessage(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const msgs = detail.map((d) => (d as { msg?: unknown }).msg).filter((m) => typeof m === "string");
    if (msgs.length > 0) return msgs.join("; ");
  }
  return `erro ${status} na API`;
}

export async function runLab(
  apiUrl: string,
  algoritmo: string,
  matrix: MatrixJson,
  fetchFn: typeof fetch = fetch,
): Promise<LabResult> {
  let response: Response;
  try {
    response = await fetchFn(`${apiUrl.replace(/\/+$/, "")}/lab/${encodeURIComponent(algoritmo)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ matrix }),
    });
  } catch {
    throw new ApiError(`não foi possível falar com a API em ${apiUrl} (ela está rodando?)`, null);
  }
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(errorMessage(body, response.status), response.status);
  return body as LabResult;
}

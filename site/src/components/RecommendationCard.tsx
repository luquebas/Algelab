import { useState } from "react";
import type { ApiClient, Recommendation } from "../lib/api/client";
import { actionLabel, KIND_LABELS, recommendationHref } from "../lib/recommendation";

interface Props {
  rec: Recommendation;
  api: ApiClient;
  base: string;
  /** Conceito da página atual: REVISAR nele fica na página e chama `onPracticeHere`. */
  currentSlug?: string;
  onPracticeHere?: (dificuldade: number) => void;
}

/** Recomendação do servidor, com o botão para segui-la. Seguir ou dispensar fica gravado
 * (`aceita`), para avaliar o recomendador. */
export default function RecommendationCard({ rec, api, base, currentSlug, onPracticeHere }: Props) {
  const [answer, setAnswer] = useState<boolean | null>(rec.aceita);
  const here = currentSlug === rec.concept_slug;
  const href = recommendationHref(base, rec);

  // Falha ao registrar não impede seguir: a resposta é só para avaliação.
  const register = (aceita: boolean) => api.answerRecommendation(rec.id, aceita).catch(() => undefined);

  async function follow(e: React.MouseEvent<HTMLAnchorElement>) {
    e.preventDefault();
    setAnswer(true);
    await register(true);
    if (here && rec.kind === "revisar" && onPracticeHere) onPracticeHere(rec.dificuldade ?? 1);
    else if (!here) window.location.assign(href);
  }

  function dismiss() {
    setAnswer(false);
    void register(false);
  }

  return (
    <aside className={`recommendation rec-${rec.kind}`} aria-label="Recomendação">
      <p className="eyebrow">{KIND_LABELS[rec.kind]}</p>
      <p>{rec.reason}</p>
      {answer === false ? (
        <p className="help">Tudo bem: a recomendação continua no seu painel de progresso.</p>
      ) : (
        !(here && rec.kind !== "revisar") && (
          <div className="verdict-actions">
            <a className="btn btn-primary" href={href} onClick={follow}>
              {actionLabel(rec, here)}
            </a>
            {answer === null && (
              <button type="button" onClick={dismiss}>
                Agora não
              </button>
            )}
          </div>
        )
      )}
    </aside>
  );
}

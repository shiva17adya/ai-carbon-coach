import { Bot, CheckCircle2 } from "lucide-react";
import type { Recommendation } from "../../types/dashboard";
import { kg, titleCase } from "../../utils/formatters";

interface AIRecommendationsProps {
  recommendations: Recommendation[];
}

export function AIRecommendations({ recommendations }: AIRecommendationsProps) {
  return (
    <section className="rounded-lg border border-carbon-line bg-white p-5 shadow-panel">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h2 className="text-base font-semibold">AI recommendations</h2>
          <p className="text-sm text-carbon-muted">Personalized reduction ideas</p>
        </div>
        <Bot className="text-carbon-green" size={20} aria-hidden="true" />
      </div>
      <div className="space-y-3">
        {recommendations.map((recommendation) => (
          <article key={recommendation.id} className="rounded-md border border-carbon-line p-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="text-sm font-semibold">{recommendation.title}</h3>
                <p className="mt-1 text-sm leading-6 text-carbon-muted">{recommendation.message}</p>
              </div>
              <span className="rounded-md bg-[#e6f4ed] px-2 py-1 text-xs font-semibold text-carbon-green">
                {recommendation.priority}
              </span>
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-carbon-muted">
              <span>{titleCase(recommendation.category)}</span>
              {recommendation.estimated_monthly_saving_kg ? (
                <span>Potential saving {kg(recommendation.estimated_monthly_saving_kg)}</span>
              ) : null}
            </div>
            {recommendation.action_steps?.length ? (
              <div className="mt-3 space-y-2">
                {recommendation.action_steps.slice(0, 2).map((step) => (
                  <div key={step} className="flex gap-2 text-sm">
                    <CheckCircle2 className="mt-0.5 shrink-0 text-carbon-green" size={16} aria-hidden="true" />
                    <span>{step}</span>
                  </div>
                ))}
              </div>
            ) : null}
          </article>
        ))}
      </div>
    </section>
  );
}

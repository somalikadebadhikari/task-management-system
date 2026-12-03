import { Link } from "react-router-dom";
import { getData } from "../api";
import { useFetch } from "../useFetch";
import { fmtDateTime } from "../utils";
import { Loading, ErrorBox } from "./States";

const LEVEL = {
  HIGH: { label: "High risk", cls: "bg-danger-tint text-danger", mark: "▲" },
  MEDIUM: { label: "Medium risk", cls: "bg-amber-tint text-amber-ink", mark: "◆" },
  LOW: { label: "Low risk", cls: "bg-ok-tint text-ok", mark: "●" },
};

// Open tasks most likely to be finished late, from the trained risk model. Shows only HIGH and MEDIUM.
export default function RiskPanel({ limit = 6 }) {
  const { data, error, loading, reload } = useFetch(() => getData("/ml/risk?limit=30"), []);
  const items = (data?.items || []).filter((i) => i.level !== "LOW").slice(0, limit);

  return (
    <section className="panel overflow-hidden" aria-label="Tasks likely to be late">
      <div className="border-b border-line px-4 py-3">
        <h2 className="text-xl">Likely to be late</h2>
        <p className="text-sm text-muted">Open tasks the model rates as most at risk. A guide for a conversation, not a verdict.</p>
      </div>
      {loading ? <Loading /> : error ? <ErrorBox message={error} onRetry={reload} /> : items.length === 0 ? (
        <p className="p-5 text-sm text-muted">No open task is currently rated medium or high risk.</p>
      ) : (
        <ul className="divide-y divide-line">
          {items.map((t) => {
            const lv = LEVEL[t.level];
            return (
              <li key={t.task_id}>
                <Link to={`/tasks/${t.task_id}`} className="block px-4 py-3 hover:bg-navy-tint/60">
                  <span className="flex flex-wrap items-baseline justify-between gap-2">
                    <span className="min-w-0 font-medium">{t.title}</span>
                    <span className={`whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ${lv.cls}`}>
                      <span aria-hidden="true">{lv.mark} </span>{lv.label}, {Math.round(t.risk * 100)}%
                    </span>
                  </span>
                  <span className="mt-0.5 block text-sm text-muted">
                    {t.assignee}, due {fmtDateTime(t.deadline)}
                    {t.reasons.length > 0 && <> &middot; {t.reasons.join(", ")}</>}
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}

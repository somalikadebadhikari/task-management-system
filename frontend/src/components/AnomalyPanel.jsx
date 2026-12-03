import { getData } from "../api";
import { useFetch } from "../useFetch";
import { Loading, ErrorBox } from "./States";

const KIND = {
  DROP: { label: "Dropped", cls: "bg-danger-tint text-danger", mark: "↓" },
  RISE: { label: "Improved", cls: "bg-ok-tint text-ok", mark: "↑" },
};

// People or departments whose recent on-time rate differs from their own usual pattern, beyond what the
// whole institution moved by. Empty means nobody stands out, which is the normal case.
export default function AnomalyPanel() {
  const { data, error, loading, reload } = useFetch(() => getData("/insights/anomalies"), []);
  const rows = [...(data?.departments || []), ...(data?.people || [])];

  return (
    <section className="panel overflow-hidden" aria-label="Unusual changes">
      <div className="border-b border-line px-4 py-3">
        <h2 className="text-xl">Unusual changes</h2>
        <p className="text-sm text-muted">
          Compared with each person's own earlier record
          {data && data.institution_shift_points !== 0 ? `, after allowing for the institution moving ${data.institution_shift_points > 0 ? "+" : ""}${data.institution_shift_points} points overall` : ""}.
        </p>
      </div>
      {loading ? <Loading /> : error ? <ErrorBox message={error} onRetry={reload} /> : rows.length === 0 ? (
        <p className="p-5 text-sm text-muted">Nobody's recent record stands out from their usual pattern.</p>
      ) : (
        <ul className="divide-y divide-line">
          {rows.map((r) => {
            const k = KIND[r.status];
            return (
              <li key={(r.user_id || r.department_id)} className="flex items-start gap-3 px-4 py-3 text-sm">
                <span className={`mt-0.5 whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ${k.cls}`}><span aria-hidden="true">{k.mark} </span>{k.label}</span>
                <span>{r.message}</span>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}

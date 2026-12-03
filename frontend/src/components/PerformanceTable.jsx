import { useState } from "react";
import { getData } from "../api";
import { useFetch } from "../useFetch";
import { Loading, ErrorBox } from "./States";

const FLAG = {
  AT_RISK: { label: "At risk", cls: "bg-danger-tint text-danger" },
  DECLINING: { label: "Declining", cls: "bg-amber-tint text-amber-ink" },
  OVERLOADED: { label: "Overloaded", cls: "bg-amber-tint text-amber-ink" },
  IMPROVING: { label: "Improving", cls: "bg-ok-tint text-ok" },
  HIGH_PERFORMER: { label: "High performer", cls: "bg-ok-tint text-ok" },
};
const ARROW = { up: "↑", down: "↓", flat: "→", unknown: "" };
const pct = (x) => (x == null ? "-" : `${Math.round(x * 100)}%`);

function Flags({ flags }) {
  if (!flags.length) return <span className="text-muted">-</span>;
  return (
    <span className="flex flex-wrap gap-1">
      {flags.map((f) => (
        <span key={f} className={`whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ${FLAG[f]?.cls || ""}`}>{FLAG[f]?.label || f}</span>
      ))}
    </span>
  );
}

// Weakest first, so the people who need a conversation are at the top.
export default function PerformanceTable({ days = 30 }) {
  const { data, error, loading, reload } = useFetch(() => getData(`/insights/people?days=${days}`), [days]);
  const [all, setAll] = useState(false);

  if (loading) return <section className="panel"><Loading /></section>;
  if (error) return <section className="panel"><ErrorBox message={error} onRetry={reload} /></section>;
  const rows = (data || []).filter((r) => r.current.due_tasks > 0);
  const shown = all ? rows : rows.slice(0, 8);

  return (
    <section className="panel overflow-hidden" aria-label="Team performance">
      <div className="border-b border-line px-4 py-3">
        <h2 className="text-xl">Team performance, last {days} days</h2>
        <p className="text-sm text-muted">Score out of 100 combines on-time work, task priority, completion, escalations and delay. Lowest first.</p>
      </div>
      {rows.length === 0 ? (
        <p className="p-6 text-sm text-muted">No tasks fell due in this period.</p>
      ) : (
        <>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-muted">
                <tr>
                  <th className="px-4 py-2 font-medium">Person</th>
                  <th className="px-2 py-2 text-right font-medium">Score</th>
                  <th className="px-2 py-2 text-right font-medium">On time</th>
                  <th className="px-2 py-2 text-right font-medium">Due</th>
                  <th className="px-2 py-2 text-right font-medium">Open</th>
                  <th className="px-4 py-2 font-medium">Flags</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {shown.map((r) => (
                  <tr key={r.user_id}>
                    <td className="px-4 py-2"><span className="block font-medium">{r.name}</span><span className="text-xs text-muted">{r.department}</span></td>
                    <td className="px-2 py-2 text-right font-semibold">{r.current.score ?? "-"}</td>
                    <td className="whitespace-nowrap px-2 py-2 text-right">
                      {pct(r.current.on_time_rate)}{" "}
                      <span className="text-muted" title={`Previous period: ${pct(r.previous.on_time_rate)}`}>
                        {ARROW[r.trend.direction]}{r.trend.change_points != null && r.trend.direction !== "flat" ? ` ${Math.abs(r.trend.change_points)} pts` : ""}
                      </span>
                    </td>
                    <td className="px-2 py-2 text-right text-muted">{r.current.due_tasks}</td>
                    <td className="px-2 py-2 text-right text-muted">{r.current.workload}</td>
                    <td className="px-4 py-2"><Flags flags={r.flags} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {rows.length > 8 && (
            <button className="w-full border-t border-line px-4 py-2 text-sm font-medium text-navy hover:bg-navy-tint/60" onClick={() => setAll(!all)}>
              {all ? "Show fewer" : `Show all ${rows.length}`}
            </button>
          )}
        </>
      )}
    </section>
  );
}

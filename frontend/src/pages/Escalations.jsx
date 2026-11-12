import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, getEscalations } from "../api";
import { useAuth } from "../auth";
import { PageHeader } from "../components/Page";
import Pagination from "../components/Pagination";
import { Empty, ErrorBox, Loading } from "../components/States";
import { useNotifications } from "../notifications";
import { useToast } from "../toast";
import { useFetch } from "../useFetch";
import { usePageTitle } from "../usePageTitle";
import { errorText, fmtDateTime } from "../utils";

const PAGE = 25;

export default function Escalations() {
  usePageTitle("Escalations");
  const { user } = useAuth();
  const toast = useToast();
  const { refresh } = useNotifications();
  const [params, setParams] = useSearchParams();
  const offset = Number(params.get("offset") || 0);
  const { data, error, loading, reload } = useFetch(() => getEscalations({ limit: PAGE, offset }), [offset]);
  const [running, setRunning] = useState(false);
  const canRun = ["DIRECTOR", "SUPERADMIN"].includes(user.role);

  async function runCheck() {
    setRunning(true);
    try {
      const { data: res } = await api.post("/escalations/run");
      toast(res.created ? `${res.created} new escalation${res.created === 1 ? "" : "s"} created` : "No new escalations. Nothing is overdue by long enough.", res.created ? "alert" : "info");
      reload();
      refresh();
    } catch (err) {
      toast(errorText(err), "error");
    } finally {
      setRunning(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Escalations"
        subtitle="A task is escalated when its deadline passes with no update. It goes to the assignee's superior first, then one level higher each time it stays unattended."
        actions={canRun && <button className="btn" onClick={runCheck} disabled={running}>{running ? "Checking..." : "Run escalation check now"}</button>}
      />

      <div className="panel overflow-hidden">
        {loading ? <Loading /> : error ? <ErrorBox message={error} onRetry={reload} /> : data.items.length === 0 ? (
          <Empty title="No escalations">Nothing in your area has been escalated.</Empty>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[44rem] text-left text-sm">
                <thead className="border-b border-line text-muted">
                  <tr>
                    <th className="px-4 py-3 font-medium">Task</th>
                    <th className="px-3 py-3 font-medium">Assigned to</th>
                    <th className="px-3 py-3 font-medium">Escalated to</th>
                    <th className="px-3 py-3 font-medium">Past deadline</th>
                    <th className="px-3 py-3 font-medium">Escalated on</th>
                    <th className="px-4 py-3 font-medium">Outcome</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {data.items.map((e) => (
                    <tr key={e.id} className="hover:bg-brand-tint/60">
                      <td className="max-w-[18rem] px-4 py-3"><Link to={`/tasks/${e.task_id}`} className="font-medium hover:underline">{e.task_title}</Link></td>
                      <td className="px-3 py-3">{e.assignee_name}</td>
                      <td className="px-3 py-3">{e.escalated_to_name}</td>
                      <td className="px-3 py-3 whitespace-nowrap">{e.delay_days} day{e.delay_days === 1 ? "" : "s"}</td>
                      <td className="px-3 py-3 whitespace-nowrap">{fmtDateTime(e.escalated_at)}</td>
                      <td className="px-4 py-3">
                        {e.resolved_at
                          ? <span className="text-ok">Resolved {fmtDateTime(e.resolved_at)}</span>
                          : <span className="font-medium text-amber-ink">Still open</span>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination total={data.total} limit={PAGE} offset={offset} onChange={(o) => setParams(o ? { offset: String(o) } : {})} />
          </>
        )}
      </div>
    </div>
  );
}

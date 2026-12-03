import { Link } from "react-router-dom";
import { getData, getTasks } from "../api";
import { useAuth } from "../auth";
import { Loading, ErrorBox } from "../components/States";
import { PriorityText } from "../components/Badges";
import AiSummary from "../components/AiSummary";
import RiskPanel from "../components/RiskPanel";
import AnomalyPanel from "../components/AnomalyPanel";
import PerformanceTable from "../components/PerformanceTable";
import { useNotifications } from "../notifications";
import { useFetch } from "../useFetch";
import { OPEN, ROLE_LABEL, STATUS, STATUS_ORDER, TONE_TEXT, dueInfo } from "../utils";

const TITLE = {
  DIRECTOR: "Institution overview",
  PRINCIPAL: "Department overview",
  HOD: "Your department",
  STAFF: "Your tasks",
  SUPERADMIN: "Administration",
};

function WorkloadBar({ byStatus, total }) {
  if (!total) return <p className="text-sm text-muted">No tasks yet.</p>;
  return (
    <div>
      <div className="flex h-3 overflow-hidden rounded-full bg-line" role="img" aria-label="Tasks by status">
        {STATUS_ORDER.map((s) => byStatus[s] ? (
          <span key={s} title={`${STATUS[s].label}: ${byStatus[s]}`} style={{ width: `${(byStatus[s] / total) * 100}%`, background: STATUS[s].bar }} />
        ) : null)}
      </div>
      <ul className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1 text-sm">
        {STATUS_ORDER.map((s) => (
          <li key={s} className="flex items-center justify-between gap-2">
            <span className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-sm" style={{ background: STATUS[s].bar }} />{STATUS[s].label}</span>
            <span className="tabular-nums text-muted">{byStatus[s] || 0}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function AttentionRow({ task, forStaff }) {
  const due = dueInfo(task);
  const edge = due.tone === "overdue" ? "border-l-danger" : due.tone === "soon" ? "border-l-amber" : "border-l-transparent";
  return (
    <li className={`border-l-4 ${edge}`}>
      <Link to={`/tasks/${task.id}`} className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 px-4 py-3 hover:bg-navy-tint/60">
        <span className="min-w-0">
          <span className="block truncate font-medium">{task.title}</span>
          <span className="text-sm text-muted">
            {forStaff ? `Assigned by ${task.assigner_name}` : `${task.assignee_name}${task.department_name ? `, ${task.department_name}` : ""}`}
          </span>
        </span>
        <span className="flex items-baseline gap-4 text-sm">
          <PriorityText priority={task.priority} />
          <span className={`whitespace-nowrap ${TONE_TEXT[due.tone]}`}>{due.text}</span>
        </span>
      </Link>
    </li>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const { items: alerts } = useNotifications();
  const sum = useFetch(() => getData("/tasks/summary"), []);
  const list = useFetch(() => getTasks({ limit: 12 }), []);

  const escalated = alerts.filter((n) => n.type === "ESCALATION");
  const attention = (list.data?.items || []).filter((t) => OPEN.includes(t.status)).slice(0, 8);
  const s = sum.data;
  const isStaff = user.role === "STAFF";

  return (
    <div>
      <h1 className="text-3xl">{TITLE[user.role] || "Dashboard"}</h1>
      <p className="mt-1 text-muted">
        {user.name}, {ROLE_LABEL[user.role]}{user.department_name ? `, ${user.department_name}` : ""}
        {user.team_size > 0 ? `. ${user.team_size} people report to you.` : ""}
      </p>

      {user.role === "SUPERADMIN" && (
        <p className="panel mt-6 p-5 text-sm text-muted">Administrator accounts manage users and settings. Tasks are assigned and tracked by the Director, Principal and Heads of Department.</p>
      )}

      {escalated.length > 0 && (
        <section className="mt-6 rounded-lg border border-amber bg-amber-tint p-4" aria-label="Escalated to you">
          <h2 className="text-xl text-amber-ink">Escalated to you ({escalated.length})</h2>
          <p className="text-sm text-amber-ink/80">These tasks passed their deadline with no update, so they came to you.</p>
          <ul className="mt-3 divide-y divide-amber/30">
            {escalated.slice(0, 5).map((n) => (
              <li key={n.escalation_id}><Link to={`/tasks/${n.task_id}`} className="block py-2 text-sm hover:underline">{n.message}</Link></li>
            ))}
          </ul>
          {escalated.length > 5 && <Link to="/escalations" className="mt-2 inline-block text-sm font-medium text-amber-ink underline">See all {escalated.length}</Link>}
        </section>
      )}

      {user.role !== "SUPERADMIN" && (
        <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] items-start">
          <section className="panel overflow-hidden">
            <div className="flex items-baseline justify-between border-b border-line px-4 py-3">
              <h2 className="text-xl">{isStaff ? "Open tasks, soonest first" : "Needs attention"}</h2>
              <Link to="/tasks" className="text-sm font-medium text-navy hover:underline">All tasks</Link>
            </div>
            {list.loading ? <Loading /> : list.error ? <ErrorBox message={list.error} onRetry={list.reload} /> : attention.length === 0 ? (
              <p className="p-6 text-sm text-muted">{isStaff ? "You have no open tasks." : "No open tasks in your area right now."}</p>
            ) : (
              <ul className="divide-y divide-line">{attention.map((t) => <AttentionRow key={t.id} task={t} forStaff={isStaff} />)}</ul>
            )}
          </section>

          <div className="space-y-6">
            <AiSummary />
            <RiskPanel />
            <section className="panel p-4">
              <h2 className="text-xl">Workload</h2>
              {sum.loading ? <Loading /> : sum.error ? <ErrorBox message={sum.error} onRetry={sum.reload} /> : (
                <>
                  <p className="mb-4 mt-1 text-sm">
                    <strong className="font-semibold">{s.open}</strong> open
                    {s.overdue > 0 ? <>, <strong className="font-semibold text-danger">{s.overdue} overdue</strong></> : ", none overdue"}
                    {s.due_soon > 0 ? `, ${s.due_soon} due within a week` : ""}.
                  </p>
                  <WorkloadBar byStatus={s.by_status} total={s.total} />
                  {s.open_escalations > 0 && (
                    <Link to="/escalations" className="mt-4 block rounded-md bg-amber-tint px-3 py-2 text-sm text-amber-ink hover:underline">
                      {s.open_escalations} escalation{s.open_escalations === 1 ? " is" : "s are"} still unresolved
                    </Link>
                  )}
                </>
              )}
            </section>

            {s && s.groups.length > 0 && (
              <section className="panel overflow-hidden">
                <h2 className="border-b border-line px-4 py-3 text-xl">{s.group_by === "department" ? "By department" : "By team member"}</h2>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="text-muted">
                      <tr><th className="px-4 py-2 font-medium">{s.group_by === "department" ? "Department" : "Person"}</th><th className="px-2 py-2 text-right font-medium">Open</th><th className="px-2 py-2 text-right font-medium">Overdue</th><th className="px-4 py-2 text-right font-medium">Done</th></tr>
                    </thead>
                    <tbody className="divide-y divide-line">
                      {s.groups.map((g) => (
                        <tr key={g.label}>
                          <td className="px-4 py-2">{g.label}</td>
                          <td className="px-2 py-2 text-right">{g.open}</td>
                          <td className={`px-2 py-2 text-right ${g.overdue ? "font-semibold text-danger" : "text-muted"}`}>{g.overdue}</td>
                          <td className="px-4 py-2 text-right text-muted">{g.done}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}

          </div>
        </div>
      )}

      {!isStaff && user.role !== "SUPERADMIN" && <div className="mt-6 space-y-6"><AnomalyPanel /><PerformanceTable /></div>}
    </div>
  );
}

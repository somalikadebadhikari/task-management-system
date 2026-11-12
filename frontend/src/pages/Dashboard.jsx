import { Link } from "react-router-dom";
import { getData, getTasks } from "../api";
import { useAuth } from "../auth";
import { PriorityText } from "../components/Badges";
import Icon from "../components/Icon";
import { Card, CardEmpty, CardLink, PageHeader } from "../components/Page";
import { ErrorBox, Loading } from "../components/States";
import { useNotifications } from "../notifications";
import { useFetch } from "../useFetch";
import { usePageTitle } from "../usePageTitle";
import { CAN_ASSIGN, OPEN, ROLE_LABEL, STATUS, STATUS_ORDER, TONE_TEXT, dueInfo } from "../utils";

// What the team list is called for each role that assigns work.
const TEAM_TITLE = {
  DIRECTOR: "Open tasks across the institution",
  PRINCIPAL: "Open tasks across departments",
  HOD: "Your department's open tasks",
};
const OWN_SUBTITLE = {
  STAFF: "Given to you, soonest deadline first.",
  HOD: "Given to you by the Principal or Director, soonest deadline first.",
  PRINCIPAL: "Given to you by the Director, soonest deadline first.",
};
const ROW_LIMIT = 8;

function StatTile({ label, value, tone, to }) {
  const color = tone === "danger" ? "text-danger" : tone === "amber" ? "text-amber-ink" : "text-ink";
  const body = (
    <>
      <p className="text-sm text-muted">{label}</p>
      <p className={`mt-1 font-display text-3xl font-semibold tabular-nums ${color}`}>{value}</p>
    </>
  );
  return to
    ? <Link to={to} className="panel block px-5 py-4 transition-colors hover:border-brand/40">{body}</Link>
    : <div className="panel px-5 py-4">{body}</div>;
}

function StatusBreakdown({ byStatus, total }) {
  if (!total) return <CardEmpty>No tasks yet.</CardEmpty>;
  return (
    <div className="px-5 py-4">
      <div className="flex h-3 overflow-hidden rounded-full bg-line" role="img" aria-label="Tasks by status">
        {STATUS_ORDER.map((s) => byStatus[s] ? (
          <span key={s} title={`${STATUS[s].label}: ${byStatus[s]}`} style={{ width: `${(byStatus[s] / total) * 100}%`, background: STATUS[s].bar }} />
        ) : null)}
      </div>
      <ul className="mt-4 space-y-2 text-sm">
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

function TaskRow({ task, own }) {
  const due = dueInfo(task);
  const edge = due.tone === "overdue" ? "border-l-danger" : due.tone === "soon" ? "border-l-amber" : "border-l-transparent";
  return (
    <li className={`border-l-4 ${edge}`}>
      <Link to={`/tasks/${task.id}`} className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 px-5 py-3 hover:bg-brand-tint/60">
        <span className="min-w-0">
          <span className="block truncate font-medium">{task.title}</span>
          <span className="text-sm text-muted">
            {own ? `Assigned by ${task.assigner_name}` : `${task.assignee_name}${task.department_name ? `, ${task.department_name}` : ""}`}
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

function TaskList({ state, tasks, own, empty }) {
  if (state.loading) return <Loading />;
  if (state.error) return <ErrorBox message={state.error} onRetry={state.reload} />;
  if (tasks.length === 0) return <CardEmpty>{empty}</CardEmpty>;
  return <ul className="divide-y divide-line">{tasks.slice(0, ROW_LIMIT).map((t) => <TaskRow key={t.id} task={t} own={own} />)}</ul>;
}

export default function Dashboard() {
  usePageTitle("Dashboard");
  const { user } = useAuth();
  const { items: alerts } = useNotifications();
  const role = user.role;
  const isAdmin = role === "SUPERADMIN";
  const assigns = CAN_ASSIGN.includes(role);
  const hasOwn = Boolean(OWN_SUBTITLE[role]);   // people who are given tasks

  const sum = useFetch(() => (isAdmin ? Promise.resolve(null) : getData("/tasks/summary")), [isAdmin]);
  const mine = useFetch(() => (hasOwn ? getTasks({ mine: true, limit: 50 }) : Promise.resolve(null)), [hasOwn]);
  const team = useFetch(() => (assigns ? getTasks({ team: true, limit: 30 }) : Promise.resolve(null)), [assigns]);

  const escalated = alerts.filter((n) => n.type === "ESCALATION");
  const myOpen = (mine.data?.items || []).filter((t) => OPEN.includes(t.status));
  const teamOpen = (team.data?.items || []).filter((t) => OPEN.includes(t.status) && t.assignee_id !== user.id);
  const s = sum.data;

  const subtitle = `${user.name}, ${ROLE_LABEL[role]}${user.department_name ? `, ${user.department_name}` : ""}`
    + (user.team_size > 0 ? ` · ${user.team_size} ${user.team_size === 1 ? "person reports" : "people report"} to you` : "");

  return (
    <div>
      <PageHeader
        title="Dashboard"
        subtitle={subtitle}
        actions={assigns && <Link to="/tasks/new" className="btn btn-primary"><Icon name="plus" />New task</Link>}
      />

      {isAdmin && (
        <Card>
          <p className="p-5 text-sm text-muted">Administrator accounts manage users and settings. Tasks are assigned and tracked by the Director, Principal and Heads of Department.</p>
        </Card>
      )}

      {!isAdmin && (
        <div className="space-y-6">
          {/* 1. The numbers at a glance */}
          {sum.error ? <Card><ErrorBox message={sum.error} onRetry={sum.reload} /></Card> : (
            <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
              <StatTile label="Open tasks" value={s ? s.open : "–"} to="/tasks" />
              <StatTile label="Overdue" value={s ? s.overdue : "–"} tone={s?.overdue ? "danger" : null} />
              <StatTile label="Due within a week" value={s ? s.due_soon : "–"} tone={s?.due_soon ? "amber" : null} />
              <StatTile label="Unresolved escalations" value={s ? s.open_escalations : "–"} tone={s?.open_escalations ? "amber" : null} to="/escalations" />
            </div>
          )}

          {/* 2. Anything that has come up the chain to this person */}
          {escalated.length > 0 && (
            <Card
              tone="amber"
              title={`Escalated to you (${escalated.length})`}
              subtitle="These tasks passed their deadline with no update, so they came to you."
              action={escalated.length > 5 && <CardLink to="/escalations">See all</CardLink>}
            >
              <ul className="divide-y divide-line">
                {escalated.slice(0, 5).map((n) => (
                  <li key={n.escalation_id}><Link to={`/tasks/${n.task_id}`} className="block px-5 py-3 text-sm hover:bg-amber-tint/60">{n.message}</Link></li>
                ))}
              </ul>
            </Card>
          )}

          {/* 3. Task lists on the left, breakdowns on the right */}
          <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
            <div className="space-y-6">
              {hasOwn && (
                <Card
                  title="Your tasks"
                  subtitle={OWN_SUBTITLE[role]}
                  action={myOpen.length > ROW_LIMIT && <CardLink to="/tasks">See all {myOpen.length}</CardLink>}
                >
                  <TaskList state={mine} tasks={myOpen} own empty="You have no open tasks." />
                </Card>
              )}
              {assigns && (
                <Card
                  title={TEAM_TITLE[role]}
                  subtitle="Soonest deadline first. Overdue tasks are marked in red."
                  action={<CardLink to="/tasks">All tasks</CardLink>}
                >
                  <TaskList state={team} tasks={teamOpen} empty="No open tasks in your area right now." />
                </Card>
              )}
            </div>

            <div className="space-y-6">
              <Card title="Tasks by status">
                {sum.loading ? <Loading /> : s && <StatusBreakdown byStatus={s.by_status} total={s.total} />}
              </Card>

              {s && s.groups.length > 0 && (
                <Card title={s.group_by === "department" ? "By department" : "By team member"}>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead className="bg-paper text-muted">
                        <tr>
                          <th className="px-5 py-2 font-medium">{s.group_by === "department" ? "Department" : "Person"}</th>
                          <th className="px-2 py-2 text-right font-medium">Open</th>
                          <th className="px-2 py-2 text-right font-medium">Overdue</th>
                          <th className="px-5 py-2 text-right font-medium">Done</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-line">
                        {s.groups.map((g) => (
                          <tr key={g.label}>
                            <td className="px-5 py-2.5">{g.label}</td>
                            <td className="px-2 py-2.5 text-right">{g.open}</td>
                            <td className={`px-2 py-2.5 text-right ${g.overdue ? "font-semibold text-danger" : "text-muted"}`}>{g.overdue}</td>
                            <td className="px-5 py-2.5 text-right text-muted">{g.done}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { getTasks } from "../api";
import { PriorityText, StatusBadge } from "../components/Badges";
import Pagination from "../components/Pagination";
import { PageHeader } from "../components/Page";
import { Empty, ErrorBox, Loading } from "../components/States";
import { useAuth } from "../auth";
import { useFetch } from "../useFetch";
import { usePageTitle } from "../usePageTitle";
import { CAN_ASSIGN, STATUS, STATUS_ORDER, TONE_TEXT, dueInfo, fmtDateTime } from "../utils";

const PAGE = 25;

// Which lists each role has. People in the middle of the chain get both, as separate tabs.
const TEAM_LABEL = { DIRECTOR: "All tasks", PRINCIPAL: "Team tasks", HOD: "Department tasks" };
function viewsFor(role) {
  const views = [];
  if (role !== "DIRECTOR") views.push({ key: "mine", label: "Your tasks", hint: "Tasks given to you." });
  if (TEAM_LABEL[role]) views.push({ key: "team", label: TEAM_LABEL[role], hint: role === "HOD" ? "Tasks given to staff in your department." : "Tasks given to people who report to you." });
  return views;
}

export default function Tasks() {
  usePageTitle("Tasks");
  const { user } = useAuth();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const status = params.get("status") || "";
  const offset = Number(params.get("offset") || 0);
  const views = viewsFor(user.role);
  const view = views.find((v) => v.key === params.get("view")) || views[0];
  const own = view?.key === "mine";

  const { data, error, loading, reload } = useFetch(
    () => getTasks({ limit: PAGE, offset, [view?.key || "mine"]: true, ...(status ? { status } : {}) }),
    [status, offset, view?.key]
  );

  const update = (changes) => {
    const next = new URLSearchParams(params);
    Object.entries(changes).forEach(([k, v]) => (v ? next.set(k, v) : next.delete(k)));
    setParams(next);
  };

  return (
    <div>
      <PageHeader
        title="Tasks"
        subtitle={`${view?.hint || ""} Open tasks come first, soonest deadline on top.`}
        actions={<>
          <div>
            <label htmlFor="status" className="field-label">Show</label>
            <select id="status" className="field !w-auto" value={status} onChange={(e) => update({ status: e.target.value, offset: "" })}>
              <option value="">All tasks</option>
              {STATUS_ORDER.map((s) => <option key={s} value={s}>{STATUS[s].label}</option>)}
            </select>
          </div>
          {CAN_ASSIGN.includes(user.role) && <Link to="/tasks/new" className="btn btn-primary">New task</Link>}
        </>}
      />

      {views.length > 1 && (
        <div role="tablist" aria-label="Which tasks" className="mb-4 inline-flex rounded-lg border border-line bg-white p-1">
          {views.map((v) => (
            <button key={v.key} role="tab" aria-selected={v.key === view.key}
              className={`rounded-md px-4 py-1.5 text-sm font-medium transition-colors ${v.key === view.key ? "bg-brand text-white" : "text-muted hover:text-ink"}`}
              onClick={() => update({ view: v.key, offset: "", status: "" })}>
              {v.label}
            </button>
          ))}
        </div>
      )}

      <div className="panel overflow-hidden">
        {loading ? <Loading /> : error ? <ErrorBox message={error} onRetry={reload} /> : data.items.length === 0 ? (
          <Empty title="No tasks found">{status ? "Nothing has this status. Try another filter." : (own ? "Tasks given to you will appear here." : "Tasks given to people who report to you will appear here.")}</Empty>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[44rem] text-left text-sm">
                <thead className="border-b border-line text-muted">
                  <tr>
                    <th className="px-4 py-3 font-medium">Task</th>
                    <th className="px-3 py-3 font-medium">{own ? "Assigned by" : "Assigned to"}</th>
                    <th className="px-3 py-3 font-medium">Priority</th>
                    <th className="px-3 py-3 font-medium">Deadline</th>
                    <th className="px-4 py-3 font-medium">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {data.items.map((t) => {
                    const due = dueInfo(t);
                    return (
                      <tr key={t.id} className="cursor-pointer hover:bg-brand-tint/60" onClick={() => navigate(`/tasks/${t.id}`)}>
                        <td className="max-w-[22rem] px-4 py-3">
                          <Link to={`/tasks/${t.id}`} className="font-medium hover:underline" onClick={(e) => e.stopPropagation()}>{t.title}</Link>
                          {t.category && <span className="block text-xs text-muted">{t.category.charAt(0) + t.category.slice(1).toLowerCase()}</span>}
                        </td>
                        <td className="px-3 py-3">{own ? t.assigner_name : <>{t.assignee_name}{t.department_name && <span className="block text-xs text-muted">{t.department_name}</span>}</>}</td>
                        <td className="px-3 py-3"><PriorityText priority={t.priority} /></td>
                        <td className="px-3 py-3 whitespace-nowrap">
                          {fmtDateTime(t.deadline)}
                          <span className={`block text-xs ${TONE_TEXT[due.tone]}`}>{due.text}</span>
                        </td>
                        <td className="px-4 py-3"><StatusBadge status={t.status} /></td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <Pagination total={data.total} limit={PAGE} offset={offset} onChange={(o) => update({ offset: o ? String(o) : "" })} />
          </>
        )}
      </div>
    </div>
  );
}

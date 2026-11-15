import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, getData } from "../api";
import { PriorityText, StatusBadge } from "../components/Badges";
import Icon from "../components/Icon";
import { Card, PageHeader } from "../components/Page";
import { ProgressBar, ProgressCard } from "../components/Progress";
import { ErrorBox, Loading } from "../components/States";
import { useNotifications } from "../notifications";
import { useToast } from "../toast";
import { useFetch } from "../useFetch";
import { usePageTitle } from "../usePageTitle";
import { ACTION, ROLE_LABEL, TONE_TEXT, dueInfo, errorText, fmtDateTime, parseUtc } from "../utils";

// One chronological story: who did what, with escalations marked in amber.
function buildActivity(task) {
  const items = task.history.map((h, i) => {
    const who = h.changed_by_name;
    let text;
    if (!h.old_status) text = `Assigned by ${who}`;
    else if (h.old_status === "ASSIGNED" && h.new_status === "IN_PROGRESS") text = `${who} started work`;
    else if (h.old_status === "SUBMITTED" && h.new_status === "IN_PROGRESS") text = `${who} sent it back for rework`;
    else if (h.new_status === "SUBMITTED") text = `${who} submitted it for review`;
    else if (h.new_status === "VERIFIED") text = `${who} verified it`;
    else if (h.new_status === "CLOSED") text = `${who} closed it`;
    else text = `${who} changed the status to ${h.new_status}`;
    return { key: `s${i}`, kind: "status", time: h.changed_at, text };
  });
  task.escalations.forEach((e) =>
    items.push({
      key: `e${e.id}`, kind: "escalation", time: e.escalated_at,
      text: `Escalated to ${e.escalated_to_name}, ${ROLE_LABEL[e.escalated_to_role] || e.escalated_to_role}`,
      sub: `${e.delay_days} day${e.delay_days === 1 ? "" : "s"} past the deadline with no update. ${e.resolved_at ? `Resolved ${fmtDateTime(e.resolved_at)}.` : "Still unresolved."}`,
    })
  );
  task.updates.forEach((u) => {
    const proof = u.attachments.length + (u.link ? 1 : 0);
    items.push({
      key: `u${u.id}`, kind: "update", time: u.created_at,
      text: `${u.author_name} posted progress${u.progress_percent !== null ? ` (${u.progress_percent}%)` : ""}`,
      sub: proof ? `With ${proof} piece${proof === 1 ? "" : "s"} of proof.` : null,
    });
  });
  return items.sort((a, b) => parseUtc(a.time) - parseUtc(b.time));
}

function Row({ label, children }) {
  return (
    <div className="grid grid-cols-[8.5rem_1fr] gap-3 py-2.5">
      <dt className="text-muted">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}

export default function TaskDetail() {
  const { id } = useParams();
  const toast = useToast();
  const { refresh } = useNotifications();
  const { data: task, error, loading, reload } = useFetch(() => getData(`/tasks/${id}`), [id]);
  const [busy, setBusy] = useState(null);
  usePageTitle(task?.title || "Task");

  async function act(next) {
    setBusy(next);
    try {
      await api.patch(`/tasks/${id}/status`, { new_status: next });
      toast(ACTION[`${task.status}>${next}`]?.done || "Status updated", "success");
      reload();
      refresh();
    } catch (err) {
      toast(errorText(err), "error");
    } finally {
      setBusy(null);
    }
  }

  if (loading && !task) return <Loading />;
  if (error) {
    return (
      <div>
        <Link to="/tasks" className="text-sm font-medium text-brand hover:underline">Back to tasks</Link>
        <div className="panel mt-4"><ErrorBox message={error === "We couldn't find what you were looking for." ? "This task does not exist, or you don't have access to it." : error} /></div>
      </div>
    );
  }

  const due = dueInfo(task);
  const activity = buildActivity(task);

  return (
    <div>
      <PageHeader
        title={task.title}
        subtitle={<span className="flex flex-wrap items-center gap-3"><StatusBadge status={task.status} /><span className={TONE_TEXT[due.tone]}>{due.text}</span></span>}
        back={{ to: "/tasks", label: "Back to tasks" }}
        actions={task.allowed_next.length > 0 && task.allowed_next.map((next) => {
          const a = ACTION[`${task.status}>${next}`] || { button: next };
          const sendBack = task.status === "SUBMITTED" && next === "IN_PROGRESS";
          return (
            <button key={next} className={`btn ${sendBack ? "btn-warn" : "btn-primary"}`} disabled={!!busy} onClick={() => act(next)}>
              {busy === next ? "Saving..." : a.button}
            </button>
          );
        })}
      />

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <div className="space-y-6">
        <Card title="Details">
          {task.description && <p className="border-b border-line px-5 py-4 text-sm">{task.description}</p>}
          <dl className="divide-y divide-line px-5 text-sm">
            <Row label="Assigned to">{task.assignee_name}{task.department_name ? `, ${task.department_name}` : ""}</Row>
            <Row label="Assigned by">{task.assigner_name}</Row>
            <Row label="Deadline">{fmtDateTime(task.deadline)}<span className={`ml-2 ${TONE_TEXT[due.tone]}`}>{due.text}</span></Row>
            <Row label="Progress">{task.progress_percent !== null ? <ProgressBar value={task.progress_percent} /> : <span className="text-muted">Not reported yet</span>}</Row>
            <Row label="Priority"><PriorityText priority={task.priority} /></Row>
            <Row label="Category">{task.category ? task.category.charAt(0) + task.category.slice(1).toLowerCase() : "Not set"}</Row>
            {task.estimated_hours && <Row label="Estimated effort">{Number(task.estimated_hours)} hours</Row>}
            <Row label="Assigned on">{fmtDateTime(task.assigned_at)}</Row>
            {task.completed_at && <Row label="Submitted on">{fmtDateTime(task.completed_at)}</Row>}
          </dl>
        </Card>

        <ProgressCard task={task} onPosted={() => { reload(); refresh(); }} />
        </div>

        <Card title="Activity">
          <ol className="relative mx-5 my-5 ml-7 border-l-2 border-line">
            {activity.map((a) => (
              <li key={a.key} className="relative pb-5 pl-6 last:pb-0">
                {a.kind === "escalation" ? (
                  <span className="absolute -left-[0.8rem] top-0 grid h-6 w-6 place-items-center rounded-full bg-amber text-ink"><Icon name="up" size={14} /></span>
                ) : a.kind === "update" ? (
                  <span className="absolute -left-[0.45rem] top-1.5 h-3 w-3 rounded-full bg-brand" />
                ) : (
                  <span className="absolute -left-[0.45rem] top-1.5 h-3 w-3 rounded-full border-2 border-brand bg-white" />
                )}
                <p className={`text-sm ${a.kind === "escalation" ? "font-semibold text-amber-ink" : ""}`}>{a.text}</p>
                {a.sub && <p className="text-sm text-muted">{a.sub}</p>}
                <p className="text-xs text-muted">{fmtDateTime(a.time)}</p>
              </li>
            ))}
          </ol>
        </Card>
      </div>
    </div>
  );
}

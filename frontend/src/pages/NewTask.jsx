import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, getData } from "../api";
import { PageHeader } from "../components/Page";
import { ErrorBox, Loading } from "../components/States";
import { useNotifications } from "../notifications";
import { useToast } from "../toast";
import { useFetch } from "../useFetch";
import { usePageTitle } from "../usePageTitle";
import TaskAssist from "../components/TaskAssist";
import { ROLE_LABEL, errorText } from "../utils";

const CATEGORIES = ["TEACHING", "ADMIN", "GRADING", "RESEARCH", "COMPLIANCE", "OTHER"];
const pad = (n) => String(n).padStart(2, "0");
const toLocalInput = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;

function defaultDeadline() {
  const d = new Date();
  d.setDate(d.getDate() + 7);
  d.setHours(17, 0, 0, 0);
  return toLocalInput(d);
}

export default function NewTask() {
  usePageTitle("New task");
  const navigate = useNavigate();
  const toast = useToast();
  const { refresh } = useNotifications();
  const team = useFetch(() => getData("/users/team"), []);
  const [form, setForm] = useState({ title: "", description: "", category: "", priority: "MEDIUM", hours: "", deadline: defaultDeadline(), assignee: "" });
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  function validate() {
    const e = {};
    if (form.title.trim().length < 3) e.title = "Give the task a title of at least 3 characters.";
    if (!form.assignee) e.assignee = "Choose who this task is for.";
    if (!form.deadline) e.deadline = "Choose a deadline.";
    else if (new Date(form.deadline) <= new Date()) e.deadline = "The deadline must be in the future.";
    if (form.hours && Number(form.hours) <= 0) e.hours = "Enter a number of hours above 0, or leave it empty.";
    return e;
  }

  async function submit(ev) {
    ev.preventDefault();
    const e = validate();
    setErrors(e);
    if (Object.keys(e).length) return;
    setBusy(true);
    try {
      const { data } = await api.post("/tasks", {
        title: form.title.trim(),
        description: form.description.trim() || null,
        category: form.category || null,
        priority: form.priority,
        estimated_hours: form.hours ? Number(form.hours) : null,
        deadline: new Date(form.deadline).toISOString().slice(0, 19),   // the API stores UTC
        assignee_id: form.assignee,
      });
      toast(`Task assigned to ${data.assignee_name}`, "success");
      refresh();
      navigate(`/tasks/${data.id}`);
    } catch (err) {
      setErrors({ form: errorText(err) });
    } finally {
      setBusy(false);
    }
  }

  const err = (k) => errors[k] && <p className="mt-1 text-sm text-danger" role="alert">{errors[k]}</p>;

  return (
    <div className="max-w-2xl">
      <PageHeader
        title="New task"
        subtitle="You can assign tasks to anyone who reports to you, directly or through someone else."
        back={{ to: "/tasks", label: "Back to tasks" }}
      />

      <div className="mb-6"><TaskAssist form={form} setForm={setForm} team={team.data || []} /></div>
      <div className="panel p-5 sm:p-6">
        {team.loading ? <Loading /> : team.error ? <ErrorBox message={team.error} onRetry={team.reload} /> : team.data.length === 0 ? (
          <p className="text-sm text-muted">Nobody reports to you yet, so there is no one to assign tasks to.</p>
        ) : (
          <form onSubmit={submit} className="space-y-5" noValidate>
            <div>
              <label htmlFor="title" className="field-label">Title</label>
              <input id="title" className="field" value={form.title} onChange={set("title")} placeholder="Submit internal marks for CS301" />
              {err("title")}
            </div>
            <div>
              <label htmlFor="description" className="field-label">Details (optional)</label>
              <textarea id="description" rows={3} className="field" value={form.description} onChange={set("description")} />
            </div>
            <div>
              <label htmlFor="assignee" className="field-label">Assign to</label>
              <select id="assignee" className="field" value={form.assignee} onChange={set("assignee")}>
                <option value="">Choose a person</option>
                {team.data.map((m) => (
                  <option key={m.id} value={m.id}>{m.name}, {ROLE_LABEL[m.role]}{m.department ? `, ${m.department}` : ""}</option>
                ))}
              </select>
              {err("assignee")}
            </div>
            <div className="grid gap-5 sm:grid-cols-2">
              <div>
                <label htmlFor="deadline" className="field-label">Deadline</label>
                <input id="deadline" type="datetime-local" className="field" value={form.deadline} onChange={set("deadline")} />
                {err("deadline")}
              </div>
              <div>
                <label htmlFor="hours" className="field-label">Estimated hours (optional)</label>
                <input id="hours" type="number" min="0" step="0.5" className="field" value={form.hours} onChange={set("hours")} />
                {err("hours")}
              </div>
            </div>
            <fieldset>
              <legend className="field-label">Priority</legend>
              <div className="inline-flex overflow-hidden rounded-md border border-[#d6cdc4]">
                {[["LOW", "Low"], ["MEDIUM", "Medium"], ["HIGH", "High"]].map(([v, label]) => (
                  <label key={v} className={`cursor-pointer px-4 py-2 text-sm font-medium has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-brand ${form.priority === v ? "bg-brand text-white" : "bg-white hover:bg-brand-tint"}`}>
                    <input type="radio" name="priority" value={v} checked={form.priority === v} onChange={set("priority")} className="sr-only" />
                    {label}
                  </label>
                ))}
              </div>
            </fieldset>
            <div>
              <label htmlFor="category" className="field-label">Category (optional)</label>
              <select id="category" className="field sm:max-w-xs" value={form.category} onChange={set("category")}>
                <option value="">Not set</option>
                {CATEGORIES.map((c) => <option key={c} value={c}>{c.charAt(0) + c.slice(1).toLowerCase()}</option>)}
              </select>
            </div>

            {errors.form && <p role="alert" className="rounded-md bg-danger-tint p-3 text-sm text-danger">{errors.form}</p>}
            <div className="flex gap-3">
              <button type="submit" className="btn btn-primary" disabled={busy}>{busy ? "Assigning..." : "Assign task"}</button>
              <Link to="/tasks" className="btn">Cancel</Link>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}

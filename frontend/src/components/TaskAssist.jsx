import { useState } from "react";
import { api, getData } from "../api";
import { parseUtc, errorText } from "../utils";

const pad = (n) => String(n).padStart(2, "0");
const toLocalInput = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
const RISK_CLS = { HIGH: "text-danger", MEDIUM: "text-amber-ink", LOW: "text-ok" };
const FIELD_NAMES = { title: "title", assignee: "assignee", deadline: "deadline" };

// Sits above the New task form: describe the task in one sentence and the form fills in; ask who is best placed.
// Nothing is saved here. The person reviews and changes the form as usual.
export default function TaskAssist({ form, setForm, team }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState("");
  const [note, setNote] = useState(null);
  const [choices, setChoices] = useState([]);
  const [suggest, setSuggest] = useState(null);
  const [error, setError] = useState(null);

  async function fill() {
    setBusy("parse"); setError(null); setNote(null); setChoices([]);
    try {
      const { data: r } = await api.post("/assist/parse", { text });
      const patch = {};
      const filled = [];
      if (r.title) { patch.title = r.title; filled.push("title"); }
      if (r.assignee) { patch.assignee = r.assignee.id; filled.push("assignee"); }
      if (r.deadline) { patch.deadline = toLocalInput(parseUtc(r.deadline)); filled.push("deadline"); }
      patch.priority = r.priority; if (r.priority_source === "stated") filled.push("priority");
      if (r.category) { patch.category = r.category; filled.push("category"); }
      if (r.estimated_hours) { patch.hours = String(r.estimated_hours); filled.push("hours"); }
      setForm((f) => ({ ...f, ...patch }));
      setChoices(r.assignee ? [] : r.assignee_candidates);
      setNote({
        filled,
        check: r.missing.map((m) => FIELD_NAMES[m]),
        defaulted: r.priority_source === "default",
      });
    } catch (e) { setError(errorText(e)); } finally { setBusy(""); }
  }

  async function categorize() {
    setBusy("cat"); setError(null);
    try {
      const { data: r } = await api.post("/assist/categorize", { title: form.title, description: form.description });
      if (r.category) setForm((f) => ({ ...f, category: r.category }));
      else setError("No category matched this title. Choose one yourself.");
    } catch (e) { setError(errorText(e)); } finally { setBusy(""); }
  }

  async function ask() {
    setBusy("suggest"); setError(null);
    try {
      const params = { deadline: new Date(form.deadline).toISOString().slice(0, 19), priority: form.priority };
      if (form.category) params.category = form.category;
      if (form.hours) params.estimated_hours = form.hours;
      setSuggest(await getData("/assist/suggest-assignee?" + new URLSearchParams(params)));
    } catch (e) { setError(errorText(e)); } finally { setBusy(""); }
  }

  const pick = (id) => setForm((f) => ({ ...f, assignee: id }));
  if (!team.length) return null;

  return (
    <section className="panel mt-6 p-5" aria-label="Task assistant">
      <h2 className="text-xl">Describe it in a sentence</h2>
      <p className="mt-1 text-sm text-muted">For example: Ask Lakshmi Gowda to upload the NAAC data by 15 Dec, high priority. The form below fills in and you check it.</p>
      <div className="mt-3 flex flex-col gap-2 sm:flex-row">
        <input className="field flex-1" aria-label="Task in one sentence" value={text} onChange={(e) => setText(e.target.value)}
               onKeyDown={(e) => { if (e.key === "Enter" && text.trim().length >= 3) { e.preventDefault(); fill(); } }} placeholder="Ask ... to ... by ..." />
        <button type="button" className="btn btn-primary" onClick={fill} disabled={busy !== "" || text.trim().length < 3}>{busy === "parse" ? "Reading..." : "Fill the form"}</button>
      </div>

      {note && (
        <p className="mt-3 text-sm" role="status">
          {note.filled.length > 0 && <>Filled in: {note.filled.join(", ")}. </>}
          {note.defaulted && <>Priority was not mentioned, so it is Medium. </>}
          {note.check.length > 0 && <strong className="font-semibold text-amber-ink">Please set the {note.check.join(" and ")} yourself.</strong>}
        </p>
      )}
      {choices.length > 0 && (
        <div className="mt-2 text-sm" role="group" aria-label="Which person?">
          <span className="text-muted">More than one person matches. Who did you mean? </span>
          {choices.map((c) => <button key={c.id} type="button" className="btn mr-2 mt-1" onClick={() => { pick(c.id); setChoices([]); }}>{c.name}</button>)}
        </div>
      )}

      <div className="mt-4 flex flex-wrap gap-2 border-t border-line pt-4">
        <button type="button" className="btn" onClick={categorize} disabled={busy !== "" || form.title.trim().length < 3}>{busy === "cat" ? "Checking..." : "Suggest category from title"}</button>
        <button type="button" className="btn" onClick={ask} disabled={busy !== "" || !form.deadline}>{busy === "suggest" ? "Working it out..." : "Who is best placed?"}</button>
      </div>
      {error && <p className="mt-3 text-sm text-danger" role="alert">{error}</p>}

      {suggest && (
        <div className="mt-3">
          <p className="text-sm text-muted">Ranked by how likely each person is to finish a task like this late. Pick one, or ignore this.</p>
          {suggest.some((s) => s.rough) && (
            <p className="mt-1 text-sm text-amber-ink" role="note">This deadline or workload is outside what the model has seen, so treat these percentages as rough.</p>
          )}
          <ul className="mt-2 divide-y divide-line rounded-md border border-line">
            {suggest.map((s, i) => (
              <li key={s.user_id} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 text-sm">
                <span><span className="font-medium">{i + 1}. {s.name}</span><span className="text-muted"> &middot; {s.reasons.join(", ")}</span></span>
                <span className="flex items-center gap-3">
                  <span className={`whitespace-nowrap ${RISK_CLS[s.level]}`}>{Math.round(s.predicted_late_risk * 100)}% late risk</span>
                  <button type="button" className="btn" onClick={() => pick(s.user_id)} aria-pressed={form.assignee === s.user_id}>{form.assignee === s.user_id ? "Chosen" : "Choose"}</button>
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

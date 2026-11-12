import { useRef, useState } from "react";
import { api } from "../api";
import { useToast } from "../toast";
import { errorText, fmtDateTime } from "../utils";
import { Card, CardEmpty } from "./Page";

const MAX_FILES = 5;
const MAX_MB = 5;
const ACCEPT = ".pdf,.png,.jpg,.jpeg,.gif,.webp,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.csv";
const VIEWABLE = ["application/pdf", "image/png", "image/jpeg", "image/gif", "image/webp"];

export function fileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function ProgressBar({ value }) {
  return (
    <span className="flex items-center gap-3">
      <span className="h-2 w-32 overflow-hidden rounded-full bg-line" role="progressbar" aria-valuenow={value} aria-valuemin={0} aria-valuemax={100}>
        <span className="block h-full rounded-full bg-brand" style={{ width: `${value}%` }} />
      </span>
      <span className="tabular-nums">{value}%</span>
    </span>
  );
}

// Files need the sign-in token, so fetch them through the API, then open (PDF, images) or save (everything else).
async function openFile(taskId, file, toast) {
  // Open the tab during the click itself, or pop-up blockers stop it once the download has finished.
  const tab = VIEWABLE.includes(file.content_type) ? window.open("", "_blank") : null;
  try {
    const res = await api.get(`/tasks/${taskId}/attachments/${file.id}`, { responseType: "blob" });
    const url = URL.createObjectURL(new Blob([res.data], { type: file.content_type }));
    if (tab) {
      tab.location.href = url;
    } else {
      const a = document.createElement("a");
      a.href = url;
      a.download = file.filename;
      a.click();
    }
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
  } catch (err) {
    tab?.close();
    toast(errorText(err), "error");
  }
}

function UpdateForm({ taskId, onPosted }) {
  const toast = useToast();
  const fileInput = useRef(null);
  const [note, setNote] = useState("");
  const [percent, setPercent] = useState("");
  const [link, setLink] = useState("");
  const [files, setFiles] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function pickFiles(e) {
    const chosen = [...files, ...Array.from(e.target.files)];
    e.target.value = "";
    const tooBig = chosen.find((f) => f.size > MAX_MB * 1024 * 1024);
    if (tooBig) return setError(`${tooBig.name} is larger than ${MAX_MB} MB.`);
    if (chosen.length > MAX_FILES) return setError(`You can attach up to ${MAX_FILES} files at a time.`);
    setError("");
    setFiles(chosen);
  }

  async function submit(e) {
    e.preventDefault();
    if (!note.trim() && !link.trim() && files.length === 0) return setError("Write a note, add a link, or attach proof.");
    if (link.trim() && !/^https?:\/\//i.test(link.trim())) return setError("The link must start with http:// or https://");
    const body = new FormData();
    body.append("note", note.trim());
    if (percent !== "") body.append("progress_percent", percent);
    if (link.trim()) body.append("link", link.trim());
    files.forEach((f) => body.append("files", f));
    setBusy(true);
    setError("");
    try {
      await api.post(`/tasks/${taskId}/updates`, body);
      toast("Progress update posted", "success");
      setNote(""); setPercent(""); setLink(""); setFiles([]);
      onPosted();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4 border-b border-line bg-paper/60 px-5 py-5" noValidate>
      <div>
        <label htmlFor="note" className="field-label">What have you done so far?</label>
        <textarea id="note" rows={3} className="field" value={note} onChange={(e) => setNote(e.target.value)}
          placeholder="Collected attendance sheets for 3 of 5 sections." />
      </div>
      <div className="grid gap-4 sm:grid-cols-[10rem_1fr]">
        <div>
          <label htmlFor="percent" className="field-label">How far along?</label>
          <select id="percent" className="field" value={percent} onChange={(e) => setPercent(e.target.value)}>
            <option value="">Not set</option>
            {[10, 20, 30, 40, 50, 60, 70, 80, 90, 100].map((p) => <option key={p} value={p}>{p}%</option>)}
          </select>
        </div>
        <div>
          <label htmlFor="link" className="field-label">Link to proof (optional)</label>
          <input id="link" type="url" className="field" value={link} onChange={(e) => setLink(e.target.value)} placeholder="https://drive.google.com/..." />
        </div>
      </div>
      <div>
        <p className="field-label">Proof files (optional)</p>
        <input ref={fileInput} type="file" multiple accept={ACCEPT} className="sr-only" id="files" onChange={pickFiles} />
        <label htmlFor="files" className="btn cursor-pointer">Choose files</label>
        <p className="field-hint">Up to {MAX_FILES} files, {MAX_MB} MB each. PDF, images, Word, Excel, PowerPoint, text or CSV.</p>
        {files.length > 0 && (
          <ul className="mt-2 space-y-1 text-sm">
            {files.map((f, i) => (
              <li key={`${f.name}${i}`} className="flex items-center justify-between gap-3 rounded-md border border-line bg-white px-3 py-1.5">
                <span className="min-w-0 truncate">{f.name} <span className="text-muted">({fileSize(f.size)})</span></span>
                <button type="button" className="text-sm text-muted hover:text-danger" onClick={() => setFiles(files.filter((_, j) => j !== i))}>Remove</button>
              </li>
            ))}
          </ul>
        )}
      </div>
      {error && <p role="alert" className="rounded-md bg-danger-tint p-3 text-sm text-danger">{error}</p>}
      <button type="submit" className="btn btn-primary" disabled={busy}>{busy ? "Posting..." : "Post update"}</button>
    </form>
  );
}

export function ProgressCard({ task, onPosted }) {
  const toast = useToast();
  const updates = [...task.updates].reverse();     // newest first
  const subtitle = task.can_post_update
    ? "Post what you have done and attach proof. Your reviewer sees everything here."
    : `Posted by ${task.assignee_name}, newest first.`;

  return (
    <Card title="Progress and proof" subtitle={subtitle}>
      {task.can_post_update && <UpdateForm taskId={task.id} onPosted={onPosted} />}
      {updates.length === 0 ? (
        <CardEmpty>{task.can_post_update ? "You have not posted any progress yet." : "No progress has been posted yet."}</CardEmpty>
      ) : (
        <ol className="divide-y divide-line">
          {updates.map((u) => (
            <li key={u.id} className="px-5 py-4">
              <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                <p className="text-sm font-medium">{u.author_name}</p>
                <p className="text-xs text-muted">{fmtDateTime(u.created_at)}</p>
              </div>
              {u.progress_percent !== null && <div className="mt-2 text-sm"><ProgressBar value={u.progress_percent} /></div>}
              {u.note && <p className="mt-2 whitespace-pre-wrap text-sm">{u.note}</p>}
              {u.link && (
                <a href={u.link} target="_blank" rel="noopener noreferrer" className="mt-2 block truncate text-sm font-medium text-brand hover:underline">{u.link}</a>
              )}
              {u.attachments.length > 0 && (
                <ul className="mt-3 flex flex-wrap gap-2">
                  {u.attachments.map((f) => (
                    <li key={f.id}>
                      <button type="button" onClick={() => openFile(task.id, f, toast)}
                        className="inline-flex max-w-[16rem] items-center gap-2 rounded-md border border-line bg-white px-3 py-1.5 text-sm hover:border-brand/40 hover:bg-brand-tint/50">
                        <span className="truncate">{f.filename}</span>
                        <span className="shrink-0 text-xs text-muted">{fileSize(f.size_bytes)}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ol>
      )}
    </Card>
  );
}

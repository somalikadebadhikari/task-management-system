// Everything the screens share: names, colours, and date formatting.
export const APP_NAME = "AcadTrack";   // change the product name here

export const ROLE_LABEL = {
  DIRECTOR: "Director",
  PRINCIPAL: "Principal",
  HOD: "Head of Department",
  STAFF: "Staff",
  SUPERADMIN: "Administrator",
};

export const CAN_ASSIGN = ["DIRECTOR", "PRINCIPAL", "HOD"];   // may create tasks
export const OPEN = ["ASSIGNED", "IN_PROGRESS"];               // tasks still waiting on the assignee

export const STATUS = {
  ASSIGNED:    { label: "Assigned",    cls: "bg-[#efe9ee] text-[#5a4b56]",       bar: "#b9a9b5" },
  IN_PROGRESS: { label: "In progress", cls: "bg-brand-tint text-brand",             bar: "#5e2750" },
  SUBMITTED:   { label: "Submitted",   cls: "bg-amber-tint text-amber-ink",       bar: "#e5a12f" },
  VERIFIED:    { label: "Verified",    cls: "bg-ok-tint text-ok",                 bar: "#35577d" },
  CLOSED:      { label: "Closed",      cls: "bg-[#ece8e4] text-[#5d5650]",        bar: "#d3ccc4" },
};
export const STATUS_ORDER = ["ASSIGNED", "IN_PROGRESS", "SUBMITTED", "VERIFIED", "CLOSED"];

// What each button is called, and what the confirmation says. Same words in both places.
export const ACTION = {
  "ASSIGNED>IN_PROGRESS":  { button: "Start work",           done: "Work started" },
  "IN_PROGRESS>SUBMITTED": { button: "Submit for review",    done: "Submitted for review" },
  "SUBMITTED>VERIFIED":    { button: "Verify",               done: "Task verified" },
  "SUBMITTED>IN_PROGRESS": { button: "Send back for rework", done: "Sent back for rework" },
  "VERIFIED>CLOSED":       { button: "Close task",           done: "Task closed" },
};

// The API sends UTC times without a "Z"; add it so the browser shows the viewer's local time.
export function parseUtc(s) {
  if (!s) return null;
  return new Date(/[zZ]$|[+-]\d\d:\d\d$/.test(s) ? s : s + "Z");
}

const dateTime = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit" });
const dateOnly = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric" });
export const fmtDateTime = (s) => (s ? dateTime.format(parseUtc(s)) : "-");
export const fmtDate = (s) => (s ? dateOnly.format(parseUtc(s)) : "-");

export function spanText(ms) {
  const minutes = Math.round(ms / 60000);
  if (minutes < 60) return `${Math.max(minutes, 1)} min`;
  const hours = Math.round(minutes / 60);
  if (hours < 48) return `${hours} hour${hours === 1 ? "" : "s"}`;
  return `${Math.round(hours / 24)} days`;
}

// How a task's deadline should read, and how urgent it is: overdue, soon, normal or done.
export function dueInfo(task) {
  if (!OPEN.includes(task.status)) {
    return { text: task.completed_at ? `Submitted ${fmtDate(task.completed_at)}` : `Was due ${fmtDate(task.deadline)}`, tone: "done" };
  }
  const diff = parseUtc(task.deadline).getTime() - Date.now();
  if (diff < 0) return { text: `${spanText(-diff)} overdue`, tone: "overdue" };
  return { text: `Due in ${spanText(diff)}`, tone: diff < 48 * 3600e3 ? "soon" : "normal" };
}

export const TONE_TEXT = { overdue: "text-danger font-medium", soon: "text-amber-ink font-medium", normal: "text-ink", done: "text-muted" };

// Turn an API error into a sentence a person can act on.
export function errorText(err) {
  if (!err?.response) return "Cannot reach the server. Check that the backend is running and that the address in the .env file is right.";
  const detail = err.response.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((d) => `${(d.loc || []).slice(1).join(" ") || "Input"}: ${d.msg}`).join("; ");
  return `Something went wrong (error ${err.response.status}).`;
}

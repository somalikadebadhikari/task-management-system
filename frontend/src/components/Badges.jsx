import { STATUS } from "../utils";

export function StatusBadge({ status }) {
  const s = STATUS[status] || { label: status, cls: "bg-[#efe9ee] text-[#5a4b56]" };
  return <span className={`inline-block whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-medium ${s.cls}`}>{s.label}</span>;
}

const PRIORITY = {
  HIGH: { label: "High", cls: "text-danger font-medium" },
  MEDIUM: { label: "Medium", cls: "text-ink" },
  LOW: { label: "Low", cls: "text-muted" },
};

export function PriorityText({ priority }) {
  const p = PRIORITY[priority] || { label: priority, cls: "" };
  return <span className={p.cls}>{p.label}</span>;
}

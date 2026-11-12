import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useNotifications } from "../notifications";
import Icon from "./Icon";

const GROUPS = [
  { type: "ESCALATION", title: "Escalated to you", tone: "text-amber-ink" },
  { type: "OVERDUE", title: "Overdue", tone: "text-danger" },
  { type: "REMINDER", title: "Due soon", tone: "text-brand" },
];

export default function Bell() {
  const { items, refresh } = useNotifications();
  const [open, setOpen] = useState(false);
  const box = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    const onClick = (e) => box.current && !box.current.contains(e.target) && setOpen(false);
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onClick); document.removeEventListener("keydown", onKey); };
  }, [open]);

  return (
    <div className="relative" ref={box}>
      <button
        className="btn relative !px-2.5"
        aria-label={`Alerts, ${items.length} waiting`}
        aria-expanded={open}
        onClick={() => { setOpen((o) => !o); if (!open) refresh(); }}
      >
        <Icon name="bell" />
        {items.length > 0 && (
          <span className="absolute -right-1.5 -top-1.5 grid h-5 min-w-5 place-items-center rounded-full bg-amber px-1 text-xs font-semibold text-ink">
            {items.length > 99 ? "99+" : items.length}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 z-40 mt-2 w-[26rem] max-w-[calc(100vw-2rem)] rounded-lg border border-line bg-white shadow-lg" role="dialog" aria-label="Alerts">
          {items.length === 0 ? (
            <p className="p-5 text-sm text-muted">Nothing needs your attention right now.</p>
          ) : (
            <div className="max-h-[70vh] overflow-y-auto">
              {GROUPS.map((g) => {
                const rows = items.filter((n) => n.type === g.type);
                if (!rows.length) return null;
                return (
                  <section key={g.type} className="border-b border-line last:border-0">
                    <h3 className={`px-4 pt-3 text-sm font-semibold ${g.tone}`}>{g.title} ({rows.length})</h3>
                    <ul>
                      {rows.map((n) => (
                        <li key={`${n.type}${n.task_id}${n.escalation_id || ""}`}>
                          <Link to={`/tasks/${n.task_id}`} onClick={() => setOpen(false)} className="block px-4 py-2.5 text-sm hover:bg-brand-tint">
                            {n.message}
                          </Link>
                        </li>
                      ))}
                    </ul>
                  </section>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

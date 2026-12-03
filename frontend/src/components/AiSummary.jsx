import { useCallback, useEffect, useRef, useState } from "react";
import { api, getData } from "../api";
import { fmtDateTime, errorText } from "../utils";

const POLL_MS = 4000;
const MAX_POLLS = 20;   // stop checking after ~80 seconds; the person can press Refresh

// The written summary for the signed-in person's area. It shows something straight away; if a newer
// AI version is being written in the background, this checks back every few seconds until it arrives.
export default function AiSummary({ days = 30 }) {
  const [sum, setSum] = useState(null);
  const [error, setError] = useState(null);
  const polls = useRef(0);
  const timer = useRef(null);

  const load = useCallback(async (path) => {
    try {
      const data = path === "refresh"
        ? (await api.post("/insights/summary/refresh", null, { params: { days } })).data
        : await getData(`/insights/summary?days=${days}`);
      setSum(data);
      setError(null);
      return data;
    } catch (e) {
      setError(errorText(e));
      return null;
    }
  }, [days]);

  const schedule = useCallback((data) => {
    clearTimeout(timer.current);
    if (data?.refreshing && polls.current < MAX_POLLS) {
      polls.current += 1;
      timer.current = setTimeout(async () => schedule(await load()), POLL_MS);
    }
  }, [load]);

  useEffect(() => {
    polls.current = 0;
    load().then(schedule);
    return () => clearTimeout(timer.current);
  }, [load, schedule]);

  const refresh = async () => { polls.current = 0; schedule(await load("refresh")); };

  return (
    <section className="panel p-4" aria-label="Summary">
      <div className="flex items-baseline justify-between gap-3">
        <h2 className="text-xl">Summary, last {days} days</h2>
        <button className="btn" onClick={refresh} disabled={sum?.refreshing}>
          {sum?.refreshing ? "Updating..." : "Refresh"}
        </button>
      </div>

      {error && <p className="mt-3 text-sm text-danger" role="alert">{error}</p>}
      {!sum && !error && <p className="mt-3 text-sm text-muted" role="status">Loading...</p>}

      {sum && (
        <>
          <p className="mt-3 text-[0.95rem] leading-relaxed">{sum.text}</p>
          <p className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
            {sum.source === "llm" ? (
              <span className="rounded-full bg-ok-tint px-2 py-0.5 font-medium text-ok">
                AI-written, checked against the data
              </span>
            ) : (
              <span className="rounded-full bg-navy-tint px-2 py-0.5 font-medium text-navy">Facts from the data</span>
            )}
            <span>Updated {fmtDateTime(sum.generated_at)}</span>
            {sum.refreshing && <span role="status">A new version is being written...</span>}
          </p>
          {sum.source === "template" && sum.check_note && !sum.refreshing && (
            <p className="mt-2 text-xs text-muted">
              {sum.check_note.startsWith("AI unavailable")
                ? "The AI model could not be reached, so the plain facts are shown."
                : "The AI wording did not match the data exactly, so the plain facts are shown."}
            </p>
          )}
        </>
      )}
    </section>
  );
}

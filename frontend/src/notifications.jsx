import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { getData } from "./api";
import { useAuth } from "./auth";
import { useToast } from "./toast";

const NotificationsContext = createContext({ items: [], refresh: () => {} });
export const useNotifications = () => useContext(NotificationsContext);

const keyOf = (n) => `${n.type}:${n.task_id}:${n.escalation_id || ""}`;

// Checks for alerts every 30 seconds and pops up a message for anything new.
export function NotificationsProvider({ children }) {
  const { user } = useAuth();
  const toast = useToast();
  const [items, setItems] = useState([]);
  const seen = useRef(null);

  const refresh = useCallback(async () => {
    try {
      const data = await getData("/notifications");
      setItems(data);
      if (seen.current === null) {
        if (data.length) toast(`You have ${data.length} alert${data.length === 1 ? "" : "s"}. Open the bell to read them.`, "alert");
      } else {
        data.filter((n) => !seen.current.has(keyOf(n))).slice(0, 3)
          .forEach((n) => toast(n.message, n.type === "ESCALATION" ? "alert" : "info"));
      }
      seen.current = new Set(data.map(keyOf));
    } catch {
      /* a failed check is not worth interrupting anyone; the next one will try again */
    }
  }, [toast]);

  useEffect(() => {
    if (!user) return undefined;
    refresh();
    const id = setInterval(refresh, 30000);
    return () => clearInterval(id);
  }, [user, refresh]);

  return <NotificationsContext.Provider value={{ items, refresh }}>{children}</NotificationsContext.Provider>;
}

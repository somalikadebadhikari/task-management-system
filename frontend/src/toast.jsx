import { createContext, useCallback, useContext, useRef, useState } from "react";

const ToastContext = createContext(() => {});
export const useToast = () => useContext(ToastContext);

const KIND = {
  info: "border-l-brand",
  success: "border-l-ok",
  alert: "border-l-amber",
  error: "border-l-danger",
};

export function ToastProvider({ children }) {
  const [items, setItems] = useState([]);
  const next = useRef(1);

  const dismiss = useCallback((id) => setItems((list) => list.filter((t) => t.id !== id)), []);
  const toast = useCallback((message, kind = "info") => {
    const id = next.current++;
    setItems((list) => [...list, { id, message, kind }].slice(-4));
    setTimeout(() => dismiss(id), 7000);
  }, [dismiss]);

  return (
    <ToastContext.Provider value={toast}>
      {children}
      <div aria-live="polite" className="pointer-events-none fixed right-4 top-4 z-50 flex w-[22rem] max-w-[calc(100vw-2rem)] flex-col gap-2">
        {items.map((t) => (
          <div key={t.id} className={`toast-in pointer-events-auto flex items-start gap-3 rounded-md border border-line border-l-4 bg-white p-3 text-sm shadow-md ${KIND[t.kind] || KIND.info}`}>
            <p className="flex-1">{t.message}</p>
            <button onClick={() => dismiss(t.id)} aria-label="Dismiss message" className="text-muted hover:text-ink">&times;</button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

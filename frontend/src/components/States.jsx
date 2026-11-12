export function Loading({ label = "Loading" }) {
  return (
    <div className="flex items-center gap-3 p-6 text-sm text-muted" role="status">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-line border-t-brand" />
      {label}...
    </div>
  );
}

export function ErrorBox({ message, onRetry }) {
  return (
    <div className="m-4 rounded-md border border-danger/30 bg-danger-tint p-4 text-sm text-danger" role="alert">
      <p>{message}</p>
      {onRetry && <button className="btn mt-3" onClick={onRetry}>Try again</button>}
    </div>
  );
}

export function Empty({ title, children }) {
  return (
    <div className="p-8 text-center">
      <p className="font-display text-lg">{title}</p>
      {children && <p className="mx-auto mt-1 max-w-md text-sm text-muted">{children}</p>}
    </div>
  );
}

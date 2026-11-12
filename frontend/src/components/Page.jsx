import { Link } from "react-router-dom";

// The same heading block on every page: optional back link, title, one line of context, actions on the right.
export function PageHeader({ title, subtitle, back, actions }) {
  return (
    <header className="mb-6 border-b border-line pb-5">
      {back && <Link to={back.to} className="text-sm font-medium text-brand hover:underline">{back.label}</Link>}
      <div className={`flex flex-wrap items-end justify-between gap-4 ${back ? "mt-2" : ""}`}>
        <div className="min-w-0">
          <h1 className="text-3xl leading-tight">{title}</h1>
          {subtitle && <p className="mt-1 max-w-2xl text-muted">{subtitle}</p>}
        </div>
        {actions && <div className="flex flex-wrap items-end gap-3">{actions}</div>}
      </div>
    </header>
  );
}

// A titled section. Every card has the same header so sections read as distinct blocks.
export function Card({ title, subtitle, action, tone, children, className = "" }) {
  const toned = tone === "amber" ? "border-amber/60 border-l-4 border-l-amber" : "";
  return (
    <section className={`panel overflow-hidden ${toned} ${className}`}>
      {title && (
        <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-1 border-b border-line px-5 py-4">
          <div className="min-w-0">
            <h2 className={`text-lg leading-snug ${tone === "amber" ? "text-amber-ink" : ""}`}>{title}</h2>
            {subtitle && <p className="text-sm text-muted">{subtitle}</p>}
          </div>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

export function CardEmpty({ children }) {
  return <p className="px-5 py-8 text-center text-sm text-muted">{children}</p>;
}

export function CardLink({ to, children }) {
  return <Link to={to} className="whitespace-nowrap text-sm font-medium text-brand hover:underline">{children}</Link>;
}

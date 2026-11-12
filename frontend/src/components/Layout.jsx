import { NavLink, Outlet, Link } from "react-router-dom";
import { useAuth } from "../auth";
import { NotificationsProvider } from "../notifications";
import { APP_NAME, CAN_ASSIGN, ROLE_LABEL } from "../utils";
import Bell from "./Bell";
import Icon from "./Icon";

const NAV = [
  { to: "/", label: "Dashboard", icon: "grid", end: true },
  { to: "/tasks", label: "Tasks", icon: "list" },
  { to: "/escalations", label: "Escalations", icon: "up" },
];

const linkClass = ({ isActive }) =>
  `flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
    isActive ? "bg-white/15 text-white" : "text-white/75 hover:bg-white/10 hover:text-white"
  }`;

export default function Layout() {
  const { user, logout } = useAuth();
  const canAssign = CAN_ASSIGN.includes(user.role);

  return (
    <NotificationsProvider>
      <div className="min-h-screen md:grid md:grid-cols-[15rem_1fr]">
        {/* Side rail on wide screens */}
        <aside className="hidden flex-col bg-brand-deep p-4 text-white md:flex md:sticky md:top-0 md:h-screen">
          <Link to="/" className="mb-8 mt-1 flex items-center gap-2.5 px-2 font-display text-2xl">
            <span className="grid h-8 w-8 place-items-center rounded-md bg-white/10 text-amber"><Icon name="up" size={20} /></span>
            {APP_NAME}
          </Link>
          <nav className="flex flex-col gap-1" aria-label="Main">
            {NAV.map((n) => (
              <NavLink key={n.to} to={n.to} end={n.end} className={linkClass}><Icon name={n.icon} />{n.label}</NavLink>
            ))}
          </nav>
          {canAssign && (
            <Link to="/tasks/new" className="btn mt-6 !border-amber !bg-amber !text-ink hover:!bg-[#ecb350]"><Icon name="plus" />New task</Link>
          )}
          <div className="mt-auto border-t border-white/15 pt-4">
            <p className="font-medium">{user.name}</p>
            <p className="text-sm text-white/70">{ROLE_LABEL[user.role]}{user.department_name ? `, ${user.department_name}` : ""}</p>
            {user.reports_to_name && <p className="mt-1 text-xs text-white/55">Reports to {user.reports_to_name}</p>}
            <button onClick={logout} className="mt-3 flex items-center gap-2 text-sm text-white/75 hover:text-white"><Icon name="out" size={16} />Sign out</button>
          </div>
        </aside>

        <div className="min-w-0">
          {/* Top bar: brand and navigation on small screens, alerts everywhere */}
          <header className="sticky top-0 z-30 border-b border-line bg-paper/95 backdrop-blur">
            <div className="flex items-center justify-between px-4 py-3 md:justify-end md:px-8">
              <Link to="/" className="font-display text-xl text-brand-deep md:hidden">{APP_NAME}</Link>
              <div className="flex items-center gap-3">
                <span className="hidden text-sm text-muted sm:inline md:hidden">{user.name}</span>
                <Bell />
                <button onClick={logout} className="btn md:hidden" aria-label="Sign out"><Icon name="out" size={16} /></button>
              </div>
            </div>
            <nav className="flex gap-1 overflow-x-auto px-3 pb-2 md:hidden" aria-label="Main">
              {NAV.map((n) => (
                <NavLink key={n.to} to={n.to} end={n.end}
                  className={({ isActive }) => `whitespace-nowrap rounded-md px-3 py-1.5 text-sm font-medium ${isActive ? "bg-brand text-white" : "text-brand-deep"}`}>
                  {n.label}
                </NavLink>
              ))}
              {canAssign && <NavLink to="/tasks/new" className="whitespace-nowrap rounded-md px-3 py-1.5 text-sm font-medium text-amber-ink">New task</NavLink>}
            </nav>
          </header>
          <main className="mx-auto max-w-6xl px-4 py-6 md:px-8 md:py-8"><Outlet /></main>
        </div>
      </div>
    </NotificationsProvider>
  );
}

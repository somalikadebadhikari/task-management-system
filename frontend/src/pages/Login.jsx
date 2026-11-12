import { useEffect, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import { APP_NAME, errorText } from "../utils";

const SHOW_DEMO = import.meta.env.VITE_SHOW_DEMO_LOGINS === "true";
const DEMO = [
  { label: "Director", email: "director@synthetic-college.com" },
  { label: "Principal", email: "principal@synthetic-college.com" },
  { label: "Head of Department, Computer Science", email: "hod.cs@synthetic-college.com" },
  { label: "Staff, Computer Science", email: "staff.cs1@synthetic-college.com" },
];
const DEMO_PASSWORD = "synthetic123";

export default function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    if (!busy) { setSlow(false); return undefined; }
    const id = setTimeout(() => setSlow(true), 4000);
    return () => clearTimeout(id);
  }, [busy]);

  if (user) return <Navigate to={location.state?.from || "/"} replace />;

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(email.trim(), password);
      navigate(location.state?.from || "/", { replace: true });
    } catch (err) {
      setError(err.response?.status === 401 ? "That email and password do not match. Check both and try again." : errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen">
      <section className="flex min-h-screen items-center justify-center px-5 py-10">
        <div className="w-full max-w-sm">
          <p className="font-display text-2xl text-brand-deep">{APP_NAME}</p>
          <h2 className="mt-2 text-3xl">Sign in</h2>
          <p className="mt-1 text-sm text-muted">Use the email address your institution registered for you.</p>

          <form onSubmit={submit} className="mt-6 space-y-4" noValidate>
            <div>
              <label htmlFor="email" className="field-label">Email</label>
              <input id="email" type="email" autoComplete="username" required className="field" value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>
            <div>
              <label htmlFor="password" className="field-label">Password</label>
              <input id="password" type="password" autoComplete="current-password" required className="field" value={password} onChange={(e) => setPassword(e.target.value)} />
            </div>
            {error && <p role="alert" className="rounded-md bg-danger-tint p-3 text-sm text-danger">{error}</p>}
            <button type="submit" className="btn btn-primary w-full !py-2.5" disabled={busy || !email || !password}>
              {busy ? "Signing in..." : "Sign in"}
            </button>
            {slow && <p className="text-sm text-muted" role="status">The server may be waking up. On a free hosting plan this can take up to a minute.</p>}
          </form>

          {SHOW_DEMO && (
            <div className="mt-8 border-t border-line pt-5">
              <p className="text-sm font-medium">Demo accounts</p>
              <p className="mb-3 text-sm text-muted">Choose one to fill in the form, then sign in.</p>
              <div className="flex flex-col gap-2">
                {DEMO.map((d) => (
                  <button key={d.email} type="button" className="btn !justify-start" onClick={() => { setEmail(d.email); setPassword(DEMO_PASSWORD); }}>
                    {d.label}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

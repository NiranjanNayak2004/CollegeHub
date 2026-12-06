import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Navigate,
  Link,
  useLocation,
  useNavigate,
} from "react-router-dom";
import {
  ArrowRight,
  Bell,
  ChevronRight,
  Eye,
  EyeOff,
  LogOut,
  Menu,
  X,
  PanelLeft,
  LockKeyhole,
} from "lucide-react";
import "@fontsource/dm-sans/400.css";
import "@fontsource/dm-sans/500.css";
import "@fontsource/dm-sans/600.css";
import "@fontsource/dm-sans/700.css";
import "@fontsource/instrument-serif/400.css";
import "@fontsource/instrument-serif/400-italic.css";
import "./style.css";
import { Brand, nav, titles, Loading } from "./components/shared";
import Dashboard from "./pages/Dashboard";
import Records from "./pages/Records";
import { api, message } from "./services/api";
function Login({ login }) {
  const [email, setEmail] = useState(""),
    [password, setPass] = useState(""),
    [show, toggle] = useState(false),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  async function submit(e) {
    e.preventDefault();
    wait(true);
    fail("");
    try {
      const { data } = await api.post("/auth/login", { email, password });
      sessionStorage.setItem("collegehub-token", data.token);
      login(data.user);
    } catch (e) {
      fail(message(e));
    } finally {
      wait(false);
    }
  }
  return (
    <main className="login">
      <section className="loginart">
        <Brand />
        <div>
          <span className="overline">THE CAMPUS WORKSPACE</span>
          <h1>
            Campus life,
            <br />
            <em>in one place.</em>
          </h1>
          <p>Classrooms, coursework and conversations.</p>
        </div>
        <img src="/campus.png" alt="Illustration of a college clock tower" />
      </section>
      <section className="loginform">
        <Brand />
        <form className="form" onSubmit={submit}>
          <div className="loginlock">
            <LockKeyhole size={22} />
          </div>
          <h1>Welcome back.</h1>
          <p className="muted">Sign in to your CollegeHub workspace.</p>
          <label>
            College email
            <input
              autoComplete="username"
              type="email"
              required
              placeholder="you@college.edu"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </label>
          <label>
            Password
            <div className="password">
              <input
                autoComplete="current-password"
                type={show ? "text" : "password"}
                required
                value={password}
                onChange={(e) => setPass(e.target.value)}
              />
              <button
                type="button"
                aria-label={show ? "Hide password" : "Show password"}
                onClick={() => toggle(!show)}
              >
                {show ? <EyeOff size={17} /> : <Eye size={17} />}
              </button>
            </div>
          </label>
          {error && <p role="alert">{error}</p>}
          <button className="primary" disabled={busy}>
            {busy ? "Signing in…" : "Sign in"}
            <ArrowRight size={16} />
          </button>
        </form>
      </section>
    </main>
  );
}
function App() {
  const [user, set] = useState(null),
    [ready, init] = useState(false),
    [drawer, open] = useState(false),
    [notice, toast] = useState(""),
    [initError, setError] = useState("");
  const location = useLocation(),
    navigate = useNavigate(),
    section = location.pathname.split("/")[1] || "dashboard";
  useEffect(() => {
    const ended = () => {
      set(null);
      init(true);
    };
    window.addEventListener("session-ended", ended);
    if (sessionStorage.getItem("collegehub-token"))
      api
        .get("/auth/me")
        .then((r) => set(r.data))
        .catch((e) => {
          if (e.response?.status !== 401) setError(message(e));
        })
        .finally(() => init(true));
    else init(true);
    return () => window.removeEventListener("session-ended", ended);
  }, []);
  useEffect(() => {
    open(false);
  }, [location.pathname]);
  useEffect(() => {
    if (!notice) return;
    const t = setTimeout(() => toast(""), 4500);
    return () => clearTimeout(t);
  }, [notice]);
  if (!ready) return <Loading />;
  if (initError)
    return (
      <div className="empty">
        {initError}
        <button className="secondary" onClick={() => window.location.reload()}>
          Retry
        </button>
      </div>
    );
  if (!user)
    return (
      <Login
        login={(u) => {
          set(u);
          navigate("/dashboard");
        }}
      />
    );
  const allowed = nav.filter(
    ([k]) =>
      !["users", "departments"].includes(k) ||
      ["principal", "hod"].includes(user.role),
  );
  const initials = user.name
    .split(" ")
    .map((s) => s[0])
    .slice(0, 2)
    .join("");
  async function logout() {
    try {
      await api.post("/auth/logout");
      sessionStorage.removeItem("collegehub-token");
      set(null);
      navigate("/login");
    } catch (e) {
      toast(message(e));
    }
  }
  return (
    <div className="app">
      {drawer && (
        <button
          aria-label="Close menu"
          className="scrim"
          onClick={() => open(false)}
        />
      )}
      <aside className={drawer ? "sidebar visible" : "sidebar"}>
        <Link to="/dashboard">
          <Brand />
        </Link>
        <button
          aria-label="Close navigation"
          className="mobileclose iconbtn"
          onClick={() => open(false)}
        >
          <X size={16} />
        </button>
        <nav>
          {[
            ["Workspace", 0, 5],
            ["Campus", 5, 8],
            ["Administration", 8, 10],
          ].map(([group, start, end]) => {
            const links = nav
              .slice(start, end)
              .filter((n) => allowed.includes(n));
            return links.length ? (
              <section key={group}>
                <h3>{group}</h3>
                {links.map(([k, name, Icon]) => (
                  <NavLink to={"/" + k} key={k}>
                    <Icon size={18} />
                    {name}
                  </NavLink>
                ))}
              </section>
            ) : null;
          })}
        </nav>
        <div className="sidebottom">
          <Link to="/profile" className="account">
            <i className="avatar">{initials}</i>
            <div>
              <b>{user.name}</b>
              <small>{user.role === "hod" ? "HOD" : user.role}</small>
            </div>
            <ChevronRight size={15} />
          </Link>
          <button onClick={logout}>
            <LogOut size={15} /> Sign out
          </button>
        </div>
      </aside>
      <main className="workspace">
        <header className="top">
          <button
            aria-label="Open navigation"
            className="mobilemenu iconbtn"
            onClick={() => open(true)}
          >
            <Menu size={20} />
          </button>
          <span className="crumb">
            <PanelLeft size={16} /> Workspace <ChevronRight size={13} />
          </span>
          <strong>{titles[section] || "Overview"}</strong>
          <div className="topright">
            <Link to="/announcements" aria-label="Campus announcements">
              <Bell size={18} />
            </Link>
            <Link to="/profile" className="avatar">
              {initials}
            </Link>
          </div>
        </header>
        <div className="content">
          <Routes>
            <Route path="/dashboard" element={<Dashboard user={user} />} />
            {allowed
              .filter(([k]) => !["profile", "dashboard"].includes(k))
              .map(([k]) => (
                <Route
                  key={k}
                  path={"/" + k}
                  element={
                    <Records key={k} kind={k} user={user} toast={toast} />
                  }
                />
              ))}
            <Route
              path="/profile"
              element={
                <>
                  <div className="pagehead">
                    <h1>My profile</h1>
                  </div>
                  <section className="card profile">
                    <i className="avatar">{initials}</i>
                    <h2>{user.name}</h2>
                    <dl>
                      {Object.entries({
                        Email: user.email,
                        Role: user.role,
                        Department: user.department || "Institution-wide",
                      }).map(([k, v]) => (
                        <React.Fragment key={k}>
                          <dt>{k}</dt>
                          <dd>{v}</dd>
                        </React.Fragment>
                      ))}
                    </dl>
                  </section>
                </>
              }
            />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </div>
      </main>
      {notice && (
        <div role="status" className="toast">
          {notice}
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
);

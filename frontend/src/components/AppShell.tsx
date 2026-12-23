import React from "react";
import { NavLink, Link } from "react-router-dom";
import {
  Activity,
  Compass,
  Cpu,
  LayoutDashboard,
  LogOut,
  Shield,
  Waves,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

interface AppShellProps {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}

export const AppShell: React.FC<AppShellProps> = ({ title, subtitle, children }) => {
  const { user, logout, logoutAll } = useAuth();

  return (
    <div className="workspace-shell">
      <header className="top-bar">
        <Link to="/" style={{ display: "flex", alignItems: "center", gap: "0.75rem", textDecoration: "none" }}>
          <div className="nav-brand-badge">
            <Waves size={20} />
          </div>
          <div>
            <div style={{ fontWeight: 800, color: "#0c4a6e" }}>ARGO AI SYSTEM</div>
            <div style={{ fontSize: "0.78rem", color: "#64748b" }}>
              {user?.full_name || user?.username} • FastAPI + SQLite
            </div>
          </div>
        </Link>

        <nav className="workspace-nav" aria-label="Workspace Navigation">
          <NavLink
            to="/dashboard"
            className={({ isActive }) => `workspace-link ${isActive ? "active" : ""}`}
          >
            <LayoutDashboard size={15} />
            <span>Overview</span>
          </NavLink>
          <NavLink
            to="/floats"
            className={({ isActive }) => `workspace-link ${isActive ? "active" : ""}`}
          >
            <Compass size={15} />
            <span>Floats &amp; Proximity</span>
          </NavLink>
          <NavLink
            to="/analytics"
            className={({ isActive }) => `workspace-link ${isActive ? "active" : ""}`}
          >
            <Activity size={15} />
            <span>Profiles &amp; NetCDF</span>
          </NavLink>
          <NavLink
            to="/ai-lab"
            className={({ isActive }) => `workspace-link ${isActive ? "active" : ""}`}
          >
            <Cpu size={15} />
            <span>NL Query &amp; ML</span>
          </NavLink>
        </nav>

        <div style={{ display: "flex", alignItems: "center", gap: "0.55rem", flexWrap: "wrap" }}>
          <span className="role-pill">
            <Shield size={13} />
            <span>{user?.role}</span>
          </span>
          <button type="button" className="secondary-btn" onClick={() => void logoutAll()}>
            <LogOut size={14} />
            <span>Logout All</span>
          </button>
          <button type="button" className="secondary-btn" onClick={() => void logout()}>
            <LogOut size={14} />
            <span>Sign Out</span>
          </button>
        </div>
      </header>

      <div className="page-intro">
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>

      {children}
    </div>
  );
};

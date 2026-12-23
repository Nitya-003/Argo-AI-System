import React from "react";
import { motion } from "framer-motion";
import { Compass, ShieldCheck, Waves } from "lucide-react";
import { Link } from "react-router-dom";

interface AuthLayoutProps {
  eyebrow: string;
  title: string;
  subtitle: string;
  children: React.ReactNode;
}

export const AuthLayout: React.FC<AuthLayoutProps> = ({
  eyebrow,
  title,
  subtitle,
  children,
}) => {
  return (
    <div className="auth-page">
      <section className="auth-showcase" aria-label="ARGO AI Platform Overview">
        <Link to="/" className="brand-row" style={{ textDecoration: "none", color: "inherit" }}>
          <div className="brand-icon">
            <Waves size={22} color="#ffffff" />
          </div>
          <div>
            <div className="brand-title">ARGO AI SYSTEM</div>
            <div className="brand-sub">Ocean Intelligence Platform</div>
          </div>
        </Link>

        <motion.div
          className="showcase-copy"
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
        >
          <div className="showcase-badge">
            <ShieldCheck size={14} />
            <span>SQLite + JWT Secured Workspace</span>
          </div>
          <h1>Precision Ocean Telemetry &amp; Autonomous Float Analytics.</h1>
          <p>
            Authenticate to inspect Indian Ocean ARGO float trajectories, ingest NetCDF profiles,
            run natural-language SQL queries, and manage active research sessions.
          </p>

          <div className="showcase-metrics">
            <div className="showcase-metric-card">
              <div className="showcase-metric-val">2,000m</div>
              <div className="showcase-metric-lbl">Vertical Profiling</div>
            </div>
            <div className="showcase-metric-card">
              <div className="showcase-metric-val">RBAC</div>
              <div className="showcase-metric-lbl">Role-Protected APIs</div>
            </div>
            <div className="showcase-metric-card">
              <div className="showcase-metric-val">JWT</div>
              <div className="showcase-metric-lbl">Rotating Sessions</div>
            </div>
          </div>
        </motion.div>

        <div className="showcase-footer">
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
            <Compass size={15} /> Indian Ocean Observatory • Independent FastAPI + React Stack
          </span>
        </div>

        <svg className="auth-showcase-wave" viewBox="0 0 1440 160" preserveAspectRatio="none">
          <path
            d="M0 72 Q 180 28, 360 72 T 720 72 T 1080 72 T 1440 72 L 1440 160 L 0 160 Z"
            fill="#ffffff"
          />
        </svg>
        <svg
          className="auth-showcase-wave auth-showcase-wave-2"
          viewBox="0 0 1440 160"
          preserveAspectRatio="none"
        >
          <path
            d="M0 86 Q 240 42, 480 86 T 960 86 T 1440 86 L 1440 160 L 0 160 Z"
            fill="#e0f2fe"
          />
        </svg>
      </section>

      <main className="auth-form-panel">
        <motion.div
          className="auth-card"
          initial={{ opacity: 0, y: 16, scale: 0.985 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
        >
          <div className="auth-card-eyebrow">{eyebrow}</div>
          <h2>{title}</h2>
          <p className="auth-card-sub">{subtitle}</p>
          {children}
        </motion.div>
      </main>
    </div>
  );
};

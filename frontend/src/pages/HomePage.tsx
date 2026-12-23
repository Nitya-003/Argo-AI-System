import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  Activity,
  ArrowRight,
  Compass,
  Cpu,
  Database,
  Play,
  ShieldCheck,
  Waves,
} from "lucide-react";
import { Link } from "react-router-dom";
import { mlService, ModelInfoResponse } from "../api/client";
import { BoatIntroOverlay } from "../components/BoatIntroOverlay";
import { useAuth } from "../context/AuthContext";

const INTRO_SESSION_KEY = "argo_intro_seen";

const features = [
  {
    icon: Database,
    title: "Normalized SQLite Telemetry",
    description:
      "SQLAlchemy 2.0 ORM backed by Alembic migrations storing floats, cycles, depth levels, trajectories, and audit logs.",
  },
  {
    icon: Cpu,
    title: "Deterministic CTD & Anomaly ML",
    description:
      "Trained HistGradientBoosting temperature/salinity modeling and IsolationForest screening on real IFREMER ARGO data.",
  },
  {
    icon: Activity,
    title: "NetCDF (.nc) & BGC Pipelines",
    description:
      "Streaming NetCDF-3/HDF5 ingestion with header verification, Pearson BGC correlations, and formula-safe CSV export.",
  },
  {
    icon: ShieldCheck,
    title: "JWT Rotation & RBAC Security",
    description:
      "PBKDF2-SHA256 password hashing, rotating refresh sessions, rate limiting, security headers, and strict role guards.",
  },
];

export const HomePage: React.FC = () => {
  const { isAuthenticated } = useAuth();
  const [showIntro, setShowIntro] = useState<boolean>(() => {
    try {
      return window.sessionStorage.getItem(INTRO_SESSION_KEY) !== "1";
    } catch {
      return true;
    }
  });
  const [modelInfo, setModelInfo] = useState<ModelInfoResponse | null>(null);

  useEffect(() => {
    void mlService
      .getModelInfo()
      .then(setModelInfo)
      .catch(() => {
        // Non-blocking on public landing page
      });
  }, []);

  const handleIntroComplete = () => {
    try {
      window.sessionStorage.setItem(INTRO_SESSION_KEY, "1");
    } catch {
      // Ignore storage failures cleanly
    }
    setShowIntro(false);
  };

  const tempR2 = modelInfo?.metrics?.ctd_regression?.overall?.temperature?.r2;
  const trainRows = modelInfo?.metrics?.clean_qc_rows;

  return (
    <div className="home-shell">
      <BoatIntroOverlay visible={showIntro} onComplete={handleIntroComplete} />

      <header className="home-nav-wrap">
        <div className="home-nav">
          <Link to="/" className="home-brand">
            <span className="nav-brand-badge">
              <Waves size={20} />
            </span>
            <span>
              <strong>ARGO AI SYSTEM</strong>
              <small>Ocean Intelligence Platform</small>
            </span>
          </Link>

          <nav className="home-nav-links" aria-label="Primary Navigation">
            <a href="#capabilities">Capabilities</a>
            <a href="#architecture">Architecture</a>
            <button
              type="button"
              className="link-btn"
              style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem", fontSize: "0.86rem" }}
              onClick={() => setShowIntro(true)}
            >
              <Play size={13} />
              <span>Replay Voyage</span>
            </button>
          </nav>

          <div className="home-nav-actions">
            {isAuthenticated ? (
              <Link to="/dashboard" className="primary-btn home-cta-btn">
                <span>Open Dashboard</span>
                <ArrowRight size={16} />
              </Link>
            ) : (
              <>
                <Link to="/login" className="secondary-btn" style={{ textDecoration: "none" }}>
                  Sign In
                </Link>
                <Link to="/register" className="primary-btn home-cta-btn">
                  <span>Get Started</span>
                  <ArrowRight size={16} />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main>
        <section className="home-hero">
          <motion.div
            className="home-hero-copy"
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          >
            <span className="home-eyebrow">
              <Compass size={14} />
              <span>Indian Ocean Autonomous Observatory</span>
            </span>
            <h1>Autonomous ARGO Telemetry Meets Real Ocean AI.</h1>
            <p>
              Monitor profiling floats across 0–2,000 dbar, ingest NetCDF ocean profiles into SQLite, ask
              natural-language analytical questions, and evaluate live observations with trained CTD &amp; anomaly
              models.
            </p>
            <div className="home-hero-ctas">
              <Link to={isAuthenticated ? "/dashboard" : "/register"} className="primary-btn home-cta-btn">
                <span>{isAuthenticated ? "Launch Intelligence Dashboard" : "Create Researcher Account"}</span>
                <ArrowRight size={16} />
              </Link>
              <Link to="/login" className="secondary-btn" style={{ textDecoration: "none", padding: "0.72rem 1.2rem" }}>
                Sign In to Workspace
              </Link>
            </div>
          </motion.div>

          <motion.div
            className="home-hero-panel"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.08 }}
          >
            <div className="home-stat-grid">
              <div className="home-stat-card">
                <div className="kpi-label">QC-Clean Training Rows</div>
                <div className="kpi-value">{trainRows != null ? trainRows.toLocaleString("en-US") : "—"}</div>
                <div className="kpi-sub">IFREMER ARGO ERDDAP</div>
              </div>
              <div className="home-stat-card">
                <div className="kpi-label">CTD Temp R² (Test)</div>
                <div className="kpi-value">{tempR2 != null ? tempR2.toFixed(4) : "—"}</div>
                <div className="kpi-sub">Unseen-float validation</div>
              </div>
              <div className="home-stat-card">
                <div className="kpi-label">Vertical Domain</div>
                <div className="kpi-value">0–2,000m</div>
                <div className="kpi-sub">Surface, thermocline &amp; deep</div>
              </div>
              <div className="home-stat-card">
                <div className="kpi-label">API Security</div>
                <div className="kpi-value">JWT + RBAC</div>
                <div className="kpi-sub">Session-backed FastAPI</div>
              </div>
            </div>
          </motion.div>
        </section>

        <section id="capabilities" className="home-section">
          <div className="home-section-head">
            <h2>Engineered for Scientific Precision</h2>
            <p>
              Every dashboard chart, natural-language query, and prediction connects cleanly to FastAPI, SQLite,
              and deterministic scikit-learn models.
            </p>
          </div>
          <div className="home-feature-grid">
            {features.map((feat, idx) => {
              const Icon = feat.icon;
              return (
                <motion.article
                  key={feat.title}
                  className="surface-card home-feature-card"
                  initial={{ opacity: 0, y: 14 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.2 }}
                  transition={{ duration: 0.38, delay: idx * 0.06 }}
                >
                  <div className="home-feature-icon">
                    <Icon size={20} color="#0284c7" />
                  </div>
                  <h3>{feat.title}</h3>
                  <p>{feat.description}</p>
                </motion.article>
              );
            })}
          </div>
        </section>

        <section id="architecture" className="home-section">
          <div className="surface-card home-arch-banner">
            <div>
              <h2 style={{ marginTop: 0 }}>Ready for Docker &amp; SQLite Deployment</h2>
              <p style={{ marginBottom: 0, color: "#475569", lineHeight: 1.65 }}>
                Independent React + Recharts frontend, FastAPI backend with Alembic migrations, and WAL-enabled SQLite
                storage — verified by Pytest and Vitest integration suites.
              </p>
            </div>
            <Link to={isAuthenticated ? "/dashboard" : "/login"} className="primary-btn home-cta-btn">
              <span>{isAuthenticated ? "Go to Overview" : "Access Workspace"}</span>
              <ArrowRight size={16} />
            </Link>
          </div>
        </section>
      </main>
    </div>
  );
};

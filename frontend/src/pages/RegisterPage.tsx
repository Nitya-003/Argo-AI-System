import React, { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  BadgeCheck,
  Eye,
  EyeOff,
  Loader2,
  Lock,
  Mail,
  User,
} from "lucide-react";
import { ApiError } from "../api/client";
import { AuthLayout } from "../components/AuthLayout";
import { useAuth } from "../context/AuthContext";

function computeStrength(pwd: string): number {
  let score = 0;
  if (pwd.length >= 8) score += 1;
  if (/[A-Z]/.test(pwd) && /[a-z]/.test(pwd)) score += 1;
  if (/\d/.test(pwd)) score += 1;
  if (/[^A-Za-z0-9]/.test(pwd)) score += 1;
  return score;
}

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const strength = useMemo(() => computeStrength(password), [password]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!username.trim() || !email.trim() || !password) {
      setError("Username, email, and password are required.");
      return;
    }
    if (username.trim().length < 3) {
      setError("Username must be at least 3 characters.");
      return;
    }
    if (password.length < 8 || strength < 4) {
      setError("Password must be 8+ chars with uppercase, lowercase, digit, and special character.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setSubmitting(true);
    try {
      await register({
        full_name: fullName.trim() || undefined,
        username: username.trim(),
        email: email.trim(),
        password,
      });
      navigate("/dashboard", { replace: true });
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Registration failed. Please verify the API server is running.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout
      eyebrow="Researcher Onboarding"
      title="Create your account"
      subtitle="Join the ARGO AI observatory with SQLite-backed session security."
    >
      {error && (
        <div className="alert-error" role="alert">
          <AlertCircle size={17} />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} noValidate>
        <div className="field-group">
          <label className="field-label" htmlFor="reg-fullname">
            Full Name (optional)
          </label>
          <div className="input-wrap">
            <span className="input-icon">
              <BadgeCheck size={17} />
            </span>
            <input
              id="reg-fullname"
              type="text"
              autoComplete="name"
              className="field-input"
              placeholder="Dr. Ananya Rao"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </div>
        </div>

        <div className="field-group">
          <label className="field-label" htmlFor="reg-username">
            Username
          </label>
          <div className="input-wrap">
            <span className="input-icon">
              <User size={17} />
            </span>
            <input
              id="reg-username"
              type="text"
              autoComplete="username"
              className="field-input"
              placeholder="ananya.ocean"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
          </div>
        </div>

        <div className="field-group">
          <label className="field-label" htmlFor="reg-email">
            Email Address
          </label>
          <div className="input-wrap">
            <span className="input-icon">
              <Mail size={17} />
            </span>
            <input
              id="reg-email"
              type="email"
              autoComplete="email"
              className="field-input"
              placeholder="ananya@incois.org"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
        </div>

        <div className="field-group">
          <label className="field-label" htmlFor="reg-password">
            Password
          </label>
          <div className="input-wrap">
            <span className="input-icon">
              <Lock size={17} />
            </span>
            <input
              id="reg-password"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              className="field-input"
              placeholder="Minimum 8 characters"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            <button
              type="button"
              className="toggle-pass-btn"
              aria-label={showPassword ? "Hide password" : "Show password"}
              onClick={() => setShowPassword((prev) => !prev)}
            >
              {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
            </button>
          </div>
          <div className="strength-bar" aria-hidden="true">
            {[1, 2, 3, 4].map((level) => (
              <div key={level} className={`strength-seg ${strength >= level ? "active" : ""}`} />
            ))}
          </div>
        </div>

        <div className="field-group">
          <label className="field-label" htmlFor="reg-confirm">
            Confirm Password
          </label>
          <div className="input-wrap">
            <span className="input-icon">
              <Lock size={17} />
            </span>
            <input
              id="reg-confirm"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              className="field-input"
              placeholder="Re-enter password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
            />
          </div>
        </div>

        <button type="submit" className="primary-btn" disabled={submitting}>
          {submitting ? (
            <>
              <Loader2 size={18} className="spin" />
              <span>Creating account...</span>
            </>
          ) : (
            <>
              <span>Create Account</span>
              <ArrowRight size={17} />
            </>
          )}
        </button>
      </form>

      <div className="auth-switch">
        Already registered? <Link to="/login">Sign in instead</Link>
      </div>
    </AuthLayout>
  );
};

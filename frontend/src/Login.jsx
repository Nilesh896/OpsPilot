import { useState } from "react";
import {
  Activity,
  AlertCircle,
  Eye,
  EyeOff,
  Loader2,
  Lock,
  Mail,
  ShieldCheck,
} from "lucide-react";

const API = "http://127.0.0.1:8000";

function Login({ onLogin }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleLogin(e) {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      const response = await fetch(`${API}/api/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ email, password }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Login failed");
      }

      onLogin(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-page">
      <div className="login-shell">
        <aside className="login-brand-panel" aria-hidden="false">
          <div className="login-brand-grid" />
          <div className="login-brand-content">
            <div className="brand-lockup">
              <div className="brand-mark">
                <ShieldCheck size={24} strokeWidth={2} />
              </div>
              <div>
                <span className="brand-name">TransVigil</span>
                <span className="brand-tag">Intelligence Suite</span>
              </div>
            </div>

            <div className="login-hero">
              <span className="login-eyebrow">Financial Risk Operations</span>
              <h1>Precision vigilance across every transaction.</h1>
              <p>
                Transaction Vigilance &amp; Intelligence Platform built for rapid
                anomaly triage, deterministic rule scoring, and auditable
                case resolution.
              </p>
            </div>

            <div className="login-highlights">
              <div className="login-highlight-item">
                <div className="highlight-icon">
                  <Activity size={18} />
                </div>
                <div>
                  <strong>Live Transaction Explorer</strong>
                  <span>Filter high-value flows, types, and flagged records.</span>
                </div>
              </div>

              <div className="login-highlight-item">
                <div className="highlight-icon">
                  <ShieldCheck size={18} />
                </div>
                <div>
                  <strong>Automated Risk Scoring</strong>
                  <span>Instant rule triggers, scorecards, and review status.</span>
                </div>
              </div>

              <div className="login-highlight-item">
                <div className="highlight-icon">
                  <Lock size={18} />
                </div>
                <div>
                  <strong>Role-Governed Access</strong>
                  <span>Scoped workspace permissions for Analysts, Managers &amp; Admins.</span>
                </div>
              </div>
            </div>
          </div>

          <div className="login-brand-footer">
            <span className="security-dot" />
            <span>JWT Protected Session · Authorized Personnel Only</span>
          </div>
        </aside>

        <section className="login-form-panel">
          <div className="login-card">
            <div className="login-mobile-brand">
              <div className="brand-mark small">
                <ShieldCheck size={20} />
              </div>
              <span>TransVigil</span>
            </div>

            <div className="login-card-header">
              <h2>Sign in to workspace</h2>
              <p className="subtitle">
                Enter your TransVigil credentials to access operations.
              </p>
            </div>

            <form className="login-form" onSubmit={handleLogin}>
              <div className="field-group">
                <label htmlFor="login-email">Work Email</label>
                <div className="input-with-icon">
                  <Mail size={17} className="input-icon" />
                  <input
                    id="login-email"
                    type="email"
                    autoComplete="username"
                    placeholder="analyst@transvigil.io"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                  />
                </div>
              </div>

              <div className="field-group">
                <label htmlFor="login-password">Password</label>
                <div className="input-with-icon">
                  <Lock size={17} className="input-icon" />
                  <input
                    id="login-password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="current-password"
                    placeholder="Enter your password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                  />
                  <button
                    type="button"
                    className="password-toggle"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                  >
                    {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
              </div>

              {error && (
                <div className="alert-banner alert-warning-neutral" role="alert">
                  <AlertCircle size={17} />
                  <span>{error}</span>
                </div>
              )}

              <button type="submit" className="btn-primary login-submit" disabled={loading}>
                {loading ? (
                  <>
                    <Loader2 size={17} className="spin" />
                    <span>Signing in...</span>
                  </>
                ) : (
                  <span>Sign In</span>
                )}
              </button>
            </form>

            <div className="login-card-footer">
              <p>Access is provisioned by your TransVigil Administrator.</p>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}

export default Login;

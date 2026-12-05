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
    ArrowRight,
} from "lucide-react";
const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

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
        <div className="login-page login-premium">
            <div className="login-shell">
                <aside className="login-brand-panel" aria-label="About TransVigil">

                    <div className="login-brand-content">
                        <div className="brand-lockup">
                            <span className="editorial-wordmark">transvigil<span>.</span></span>
                        </div>

                        <div className="login-hero">
                            <span className="login-eyebrow">The intelligence workspace</span>
                            <h1>Clarity in every<br />transaction<span>.</span></h1>
                            <p>
                                Explore transactions, uncover risk and resolve cases with a single intelligence workspace.
                            </p>
                        </div>

                        <div className="login-flow-art" aria-hidden="true">
                            <svg viewBox="0 0 560 150" fill="none" xmlns="http://www.w3.org/2000/svg">
                                <g stroke="#9BAE9B" strokeOpacity=".18">
                                    <path d="M0 30H560M0 75H560M0 120H560M70 0V150M210 0V150M350 0V150M490 0V150" strokeDasharray="2 6" />
                                </g>
                                <g stroke="#9BAE9B" strokeWidth="1.4">
                                    <path d="M22 30H106Q136 30 158 53L211 75H349L402 52Q425 30 453 30H538" />
                                    <path d="M22 75H538" />
                                    <path d="M22 120H106Q136 120 158 97L211 75H349L402 98Q425 120 453 120H538" />
                                </g>
                                <path d="M22 75H210M350 75H538" stroke="#D6C191" strokeWidth="2" strokeDasharray="4 7" />
                                {[30, 75, 120].map((y) => <g key={y}><circle cx="22" cy={y} r="5" fill="#B7C6AD" /><circle cx="538" cy={y} r="5" fill="#D6C191" /></g>)}
                                <circle cx="280" cy="75" r="55" stroke="#9BAE9B" strokeOpacity=".5" />
                                <circle cx="280" cy="75" r="44" fill="#304C3B" stroke="#C9B786" />
                                <path d="M280 49L301 57V76C301 91 291 99 280 105C269 99 259 91 259 76V57L280 49Z" stroke="#F7F5EF" strokeWidth="2" strokeLinejoin="round" />
                                <path d="M270 76L277 83L291 68" stroke="#D6C191" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
                            </svg>
                            <div className="login-flow-labels"><span>Transaction signals</span><span>Risk intelligence</span><span>Case resolution</span></div>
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
                            <span className="editorial-wordmark">transvigil<span>.</span></span>
                        </div>

                        <div className="login-card-header">
                            <span className="login-form-eyebrow">SECURE WORKSPACE ACCESS</span>
                            <h2>Welcome back.</h2>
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
                                    <> <span>Sign In</span><ArrowRight size={17} aria-hidden="true" /> </>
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

import { useEffect, useState } from "react";
import {
  Activity,
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  FileSearch,
  Filter,
  Layers,
  LayoutDashboard,
  Loader2,
  LogOut,
  RefreshCw,
  RotateCcw,
  Search,
  SearchCheck,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
  UserPlus,
  Users,
  X,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import Login from "./Login";
import "./App.css";

const API = "http://127.0.0.1:8000";
const PAGE_SIZE = 10;

const CHART_COLORS = [
  "#0f2544",
  "#0284c7",
  "#0d9488",
  "#0ea5e9",
  "#1e3a5f",
];

function TypeDistributionTooltip({ active, payload, label, formatNumber }) {
  if (!active || !payload || !payload.length) return null;

  return (
    <div className="chart-tooltip">
      <p className="chart-tooltip-label">{label}</p>
      <p className="chart-tooltip-value">
        {formatNumber(payload[0].value)} transactions
      </p>
    </div>
  );
}

function App() {
  const [auth, setAuth] = useState(() => {
    try {
      return JSON.parse(sessionStorage.getItem("transvigil_auth")) || null;
    } catch {
      return null;
    }
  });

  const [dashboard, setDashboard] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [search, setSearch] = useState("");
  const [type, setType] = useState("");
  const [fraudOnly, setFraudOnly] = useState(false);
  const [minAmount, setMinAmount] = useState("");
  const [maxAmount, setMaxAmount] = useState("");

  const [page, setPage] = useState(0);
  const [total, setTotal] = useState(0);

  const [selectedTransaction, setSelectedTransaction] = useState(null);
  const [investigation, setInvestigation] = useState(null);
  const [investigationLoading, setInvestigationLoading] = useState(false);
  const [investigationError, setInvestigationError] = useState("");

  const [detailsLoading, setDetailsLoading] = useState(false);
  const [detailsError, setDetailsError] = useState("");

  // Investigation History state
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState("");
  const [historyTransactionId, setHistoryTransactionId] = useState("");
  const [historyPage, setHistoryPage] = useState(0);
  const [historyTotal, setHistoryTotal] = useState(0);
  const [activePage, setActivePage] = useState("dashboard");

  const [users, setUsers] = useState([]);
  const [backendConnected, setBackendConnected] = useState(false);
  const [usersLoading, setUsersLoading] = useState(false);
  const [usersError, setUsersError] = useState("");

  const [newUser, setNewUser] = useState({
    username: "",
    email: "",
    password: "",
    role: "Analyst",
  });

  const [createUserLoading, setCreateUserLoading] = useState(false);
  const [createUserError, setCreateUserError] = useState("");
  const [createUserSuccess, setCreateUserSuccess] = useState("");

  function handleLogin(data) {
    const authData = {
      access_token: data.access_token,
      user: data.user,
    };

    sessionStorage.setItem(
      "transvigil_auth",
      JSON.stringify(authData)
    );

    setAuth(authData);
  }

  function handleLogout() {
    sessionStorage.removeItem("transvigil_auth");
    setAuth(null);
  }

  async function authFetch(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      headers: {
        ...options.headers,
        Authorization: `Bearer ${auth.access_token}`,
      },
    });

    if (response.status === 401) {
      handleLogout();
      throw new Error("Session expired. Please login again.");
    }

    return response;
  }

  const formatNumber = (value) =>
    new Intl.NumberFormat("en-IN", {
      maximumFractionDigits: 2,
    }).format(value ?? 0);

  const formatDate = (value) => {
    if (!value) return "N/A";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return value;

    return date.toLocaleString("en-IN", {
      dateStyle: "medium",
      timeStyle: "short",
    });
  };

  async function loadDashboard() {
    const response = await authFetch(`${API}/api/dashboard`);

    if (!response.ok) {
      throw new Error("Dashboard loading failed");
    }

    setDashboard(await response.json());
  }

  async function loadTransactions() {
    const params = new URLSearchParams({
      limit: String(PAGE_SIZE),
      offset: String(page * PAGE_SIZE),
    });

    if (search.trim()) params.set("search", search.trim());
    if (type) params.set("transaction_type", type);
    if (fraudOnly) params.set("fraud_only", "true");
    if (minAmount !== "") params.set("min_amount", minAmount);
    if (maxAmount !== "") params.set("max_amount", maxAmount);

    const response = await authFetch(
      `${API}/api/transactions?${params.toString()}`
    );

    if (!response.ok) {
      throw new Error("Transaction loading failed");
    }

    const data = await response.json();

    setTransactions(data.transactions);
    setTotal(data.total ?? data.count);
  }

  // Fetch investigation history
  async function loadInvestigationHistory() {
    setHistoryLoading(true);
    setHistoryError("");

    try {
      const params = new URLSearchParams({
        limit: String(PAGE_SIZE),
        offset: String(historyPage * PAGE_SIZE),
      });

      if (historyTransactionId.trim()) {
        params.set("transaction_id", historyTransactionId.trim());
      }

      const response = await authFetch(
        `${API}/api/investigations?${params.toString()}`
      );

      if (!response.ok) {
        throw new Error("Failed to load investigation history");
      }

      const data = await response.json();

      setHistory(data.investigations ?? []);
      setHistoryTotal(data.total ?? 0);
    } catch (err) {
      setHistoryError(err.message);
    } finally {
      setHistoryLoading(false);
    }
  }

  async function checkBackendHealth() {
    try {
      const response = await fetch(`${API}/health`);
      setBackendConnected(response.ok);
    } catch (err) {
      setBackendConnected(false);
    }
  }

  async function loadUsers() {
    const response = await authFetch(`${API}/api/users`);

    if (!response.ok) {
      throw new Error("Failed to load users");
    }

    const data = await response.json();
    setUsers(data.users ?? []);
  }

  async function handleCreateUser(e) {
    e.preventDefault();

    setCreateUserLoading(true);
    setCreateUserError("");
    setCreateUserSuccess("");

    try {
      const response = await authFetch(`${API}/api/users`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(newUser),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to create user");
      }

      setCreateUserSuccess("User created successfully!");

      setNewUser({
        username: "",
        email: "",
        password: "",
        role: "Analyst",
      });

      await loadUsers();
    } catch (err) {
      setCreateUserError(err.message);
    } finally {
      setCreateUserLoading(false);
    }
  }

  async function handleRoleChange(userId, newRole) {
    try {
      const response = await authFetch(
        `${API}/api/users/${userId}/role?role=${encodeURIComponent(newRole)}`,
        {
          method: "PATCH",
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to update role");
      }

      await loadUsers();
    } catch (err) {
      setUsersError(err.message);
      await loadUsers();
    }
  }

  async function handleUserStatusChange(userId, isActive) {
    try {
      const response = await authFetch(
        `${API}/api/users/${userId}/status?is_active=${isActive ? 1 : 0}`,
        {
          method: "PATCH",
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to update user status");
      }

      await loadUsers();
    } catch (err) {
      setUsersError(err.message);
      await loadUsers();
    }
  }

  const updateInvestigationStatus = async (investigationId, newStatus) => {
    try {
      const response = await authFetch(
        `${API}/api/investigations/${investigationId}/status?status=${encodeURIComponent(newStatus)}`,
        {
          method: "PATCH",
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to update status");
      }

      await loadInvestigationHistory();
    } catch (error) {
      alert(error.message);
    }
  };

  async function loadTransactionDetails(id) {
    setDetailsLoading(true);
    setDetailsError("");
    setSelectedTransaction(null);
    setInvestigation(null);
    setInvestigationError("");

    try {
      const response = await authFetch(`${API}/api/transactions/${id}`);

      if (!response.ok) {
        throw new Error("Failed to load transaction details");
      }

      const data = await response.json();
      setSelectedTransaction(data);
    } catch (err) {
      setDetailsError(err.message);
    } finally {
      setDetailsLoading(false);
    }
  }

  async function investigateTransaction(id) {
    setInvestigationLoading(true);
    setInvestigationError("");
    setInvestigation(null);

    try {
      const response = await authFetch(
        `${API}/api/transactions/${id}/investigate`,
        { method: "POST" }
      );

      if (!response.ok) {
        throw new Error("Investigation failed");
      }

      const data = await response.json();

      setInvestigation(data.investigation);

      // Refresh history after a successful investigation
      await loadInvestigationHistory();
    } catch (err) {
      setInvestigationError(err.message);
    } finally {
      setInvestigationLoading(false);
    }
  }

  useEffect(() => {
    async function initialize() {
      if (!auth) return;

      try {
        await loadDashboard();
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    initialize();
  }, [auth]);

  useEffect(() => {
    async function updateTransactions() {
      if (!auth) return;

      try {
        await loadTransactions();
      } catch (err) {
        setError(err.message);
      }
    }

    updateTransactions();
  }, [auth, search, type, fraudOnly, minAmount, maxAmount, page]);

  useEffect(() => {
    if (!auth) return;

    loadInvestigationHistory();
  }, [auth, historyPage, historyTransactionId]);

  useEffect(() => {
    if (!auth || auth.user.role !== "Admin" || activePage !== "users") {
      return;
    }

    async function fetchUsers() {
      setUsersLoading(true);
      setUsersError("");

      try {
        await loadUsers();
      } catch (err) {
        setUsersError(err.message);
      } finally {
        setUsersLoading(false);
      }
    }

    fetchUsers();
  }, [auth, activePage]);

  useEffect(() => {
    checkBackendHealth();

    const interval = setInterval(checkBackendHealth, 10000);

    return () => clearInterval(interval);
  }, []);

  function resetFilters() {
    setSearch("");
    setType("");
    setFraudOnly(false);
    setMinAmount("");
    setMaxAmount("");
    setPage(0);
  }

  if (!auth) {
    return <Login onLogin={handleLogin} />;
  }

  if (loading) {
    return (
      <div className="app-state-screen">
        <div className="app-state-card">
          <div className="brand-mark">
            <ShieldCheck size={24} />
          </div>
          <h2>Loading TransVigil</h2>
          <p>Connecting to financial intelligence workspace...</p>
          <Loader2 size={22} className="spin state-spinner" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="app-state-screen">
        <div className="app-state-card">
          <div className="brand-mark muted">
            <AlertCircle size={24} />
          </div>
          <h2>Unable to load workspace</h2>
          <p className="error-text">Error: {error}</p>
          <div className="state-actions">
            <button
              type="button"
              className="btn-primary"
              onClick={() => window.location.reload()}
            >
              Retry
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={handleLogout}
            >
              Logout
            </button>
          </div>
        </div>
      </div>
    );
  }

  const totalTypeCount =
    dashboard?.transaction_types?.reduce(
      (sum, item) => sum + (item.count ?? 0),
      0
    ) || 0;

  const userInitial = (auth.user?.username || "U").charAt(0).toUpperCase();

  return (
    <div className="app">
      <aside className="app-sidebar">
        <div className="sidebar-brand">
          <div className="brand-mark">
            <ShieldCheck size={22} strokeWidth={2} />
          </div>
          <div>
            <h1>TransVigil</h1>
            <p>Intelligence Platform</p>
          </div>
        </div>

        <div className="sidebar-section-label">Workspace</div>
        <nav className="sidebar" aria-label="Primary Navigation">
          <button
            type="button"
            className={activePage === "dashboard" ? "active" : ""}
            onClick={() => setActivePage("dashboard")}
          >
            <LayoutDashboard size={18} />
            <span>Dashboard</span>
          </button>

          {auth.user.role === "Admin" && (
            <button
              type="button"
              className={activePage === "users" ? "active" : ""}
              onClick={() => setActivePage("users")}
            >
              <Users size={18} />
              <span>User Management</span>
            </button>
          )}
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-health">
            <span
              className={`status ${
                backendConnected ? "connected" : "disconnected"
              }`}
            >
              <span className="status-dot" />
              {backendConnected ? "Backend Connected" : "Backend Disconnected"}
            </span>
          </div>

          <div className="sidebar-user-card">
            <div className="user-avatar">{userInitial}</div>
            <div className="sidebar-user-meta">
              <strong>{auth.user.username}</strong>
              <span>{auth.user.role}</span>
            </div>
            <button
              type="button"
              className="icon-btn"
              onClick={handleLogout}
              title="Logout"
              aria-label="Logout"
            >
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>

      <div className="app-workspace">
        <header className="header">
          <div className="header-title-group">
            <span className="header-eyebrow">
              TransVigil · Transaction Vigilance &amp; Intelligence
            </span>
            <h2 className="header-page-title">
              {activePage === "dashboard"
                ? "Operations Overview"
                : "User Management"}
            </h2>
          </div>

          <div className="header-actions">
            <span
              className={`status ${
                backendConnected ? "connected" : "disconnected"
              }`}
            >
              <span className="status-dot" />
              {backendConnected ? "Backend Connected" : "Backend Disconnected"}
            </span>

            <div className="user-info">
              <div className="user-pill">
                <span className="user-pill-avatar">{userInitial}</span>
                <span>
                  {auth.user.username} ({auth.user.role})
                </span>
              </div>

              <button type="button" onClick={handleLogout}>
                <LogOut size={15} />
                <span>Logout</span>
              </button>
            </div>
          </div>
        </header>

        <main>
          {activePage === "dashboard" && (
            <div className="page-transition" key="dashboard-view">
              <div className="page-intro">
                <div>
                  <h2>Operations Overview</h2>
                  <p className="subtitle">
                    Financial transaction monitoring, risk triage, and investigation intelligence workspace
                  </p>
                </div>
              </div>

              {dashboard && (
                <section className="stats" aria-label="Key Metrics">
                  <div className="stat-card accent-blue">
                    <div className="stat-card-top">
                      <p>Total Transactions</p>
                      <span className="stat-icon blue">
                        <Layers size={18} />
                      </span>
                    </div>
                    <h2>{formatNumber(dashboard.total_transactions)}</h2>
                    <span className="stat-caption">Monitored ledger volume</span>
                  </div>

                  <div className="stat-card accent-navy">
                    <div className="stat-card-top">
                      <p>Fraud Transactions</p>
                      <span className="stat-icon navy">
                        <ShieldAlert size={18} />
                      </span>
                    </div>
                    <h2>{formatNumber(dashboard.fraud_count)}</h2>
                    <span className="stat-caption">Flagged high-priority records</span>
                  </div>

                  <div className="stat-card accent-teal">
                    <div className="stat-card-top">
                      <p>Normal Transactions</p>
                      <span className="stat-icon teal">
                        <CheckCircle2 size={18} />
                      </span>
                    </div>
                    <h2>{formatNumber(dashboard.normal_count)}</h2>
                    <span className="stat-caption">Cleared baseline activity</span>
                  </div>

                  <div className="stat-card accent-cyan">
                    <div className="stat-card-top">
                      <p>Fraud Rate</p>
                      <span className="stat-icon cyan">
                        <Activity size={18} />
                      </span>
                    </div>
                    <h2>{dashboard.fraud_rate}%</h2>
                    <span className="stat-caption">Dataset anomaly ratio</span>
                  </div>
                </section>
              )}

              {dashboard && (
                <section className="panel">
                  <div className="panel-header">
                    <div>
                      <h2>Transaction Type Distribution</h2>
                      <p className="subtitle">
                        Volume breakdown across payment channels and transfer types
                      </p>
                    </div>
                    <span className="panel-badge">
                      {dashboard.transaction_types.length} Channels
                    </span>
                  </div>

                  <div className="distribution-grid">
                    <div className="chart-container">
                      <ResponsiveContainer width="100%" height={260}>
                        <BarChart
                          data={dashboard.transaction_types}
                          margin={{ top: 10, right: 12, left: 0, bottom: 4 }}
                        >
                          <CartesianGrid
                            strokeDasharray="3 3"
                            stroke="#e2e8f0"
                            vertical={false}
                          />
                          <XAxis
                            dataKey="type"
                            tick={{ fill: "#475569", fontSize: 12 }}
                            axisLine={{ stroke: "#cbd5e1" }}
                            tickLine={false}
                          />
                          <YAxis
                            tick={{ fill: "#64748b", fontSize: 12 }}
                            axisLine={false}
                            tickLine={false}
                            tickFormatter={(val) =>
                              val >= 1000 ? `${Math.round(val / 1000)}k` : val
                            }
                          />
                          <Tooltip
                            cursor={{ fill: "#f0f9ff" }}
                            content={
                              <TypeDistributionTooltip
                                formatNumber={formatNumber}
                              />
                            }
                          />
                          <Bar dataKey="count" radius={[6, 6, 0, 0]} maxBarSize={52}>
                            {dashboard.transaction_types.map((entry, index) => (
                              <Cell
                                key={entry.type}
                                fill={CHART_COLORS[index % CHART_COLORS.length]}
                              />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>

                    <div className="type-list">
                      {dashboard.transaction_types.map((item, index) => {
                        const pct = totalTypeCount
                          ? ((item.count / totalTypeCount) * 100).toFixed(1)
                          : "0.0";
                        const barColor =
                          CHART_COLORS[index % CHART_COLORS.length];

                        return (
                          <div className="type-row" key={item.type}>
                            <div className="type-row-head">
                              <span className="type-name">
                                <span
                                  className="type-swatch"
                                  style={{ backgroundColor: barColor }}
                                />
                                {item.type}
                              </span>
                              <div className="type-values">
                                <strong>{formatNumber(item.count)}</strong>
                                <span className="type-pct">{pct}%</span>
                              </div>
                            </div>
                            <div className="type-progress-track">
                              <div
                                className="type-progress-fill"
                                style={{
                                  width: `${pct}%`,
                                  backgroundColor: barColor,
                                }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </section>
              )}

              <section className="panel">
                <div className="panel-header">
                  <div>
                    <h2>Transaction Explorer</h2>
                    <p className="subtitle">
                      Search and filter transactions for deep-dive investigation
                    </p>
                  </div>
                  <span className="panel-badge">
                    {formatNumber(total)} Records
                  </span>
                </div>

                <div className="filters">
                  <div className="filter-search">
                    <Search size={16} className="filter-icon" />
                    <input
                      placeholder="Search sender or receiver ID..."
                      value={search}
                      onChange={(e) => {
                        setSearch(e.target.value);
                        setPage(0);
                      }}
                    />
                  </div>

                  <div className="filter-select-wrap">
                    <Filter size={15} className="filter-icon" />
                    <select
                      value={type}
                      onChange={(e) => {
                        setType(e.target.value);
                        setPage(0);
                      }}
                    >
                      <option value="">All Transaction Types</option>
                      <option value="PAYMENT">PAYMENT</option>
                      <option value="TRANSFER">TRANSFER</option>
                      <option value="CASH_OUT">CASH_OUT</option>
                      <option value="CASH_IN">CASH_IN</option>
                      <option value="DEBIT">DEBIT</option>
                    </select>
                  </div>

                  <input
                    type="number"
                    placeholder="Minimum amount"
                    value={minAmount}
                    onChange={(e) => {
                      setMinAmount(e.target.value);
                      setPage(0);
                    }}
                  />

                  <input
                    type="number"
                    placeholder="Maximum amount"
                    value={maxAmount}
                    onChange={(e) => {
                      setMaxAmount(e.target.value);
                      setPage(0);
                    }}
                  />

                  <label className={`fraud-filter ${fraudOnly ? "checked" : ""}`}>
                    <input
                      type="checkbox"
                      checked={fraudOnly}
                      onChange={(e) => {
                        setFraudOnly(e.target.checked);
                        setPage(0);
                      }}
                    />
                    <span>Fraud-labelled only</span>
                  </label>

                  <button
                    type="button"
                    className="reset-btn"
                    onClick={resetFilters}
                  >
                    <RotateCcw size={15} />
                    <span>Reset Filters</span>
                  </button>
                </div>

                <p className="result-count">
                  Showing <strong>{transactions.length}</strong> records on this page
                  {total > PAGE_SIZE
                    ? ` · ${formatNumber(total)} matching records in total`
                    : ""}
                </p>

                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Type</th>
                        <th>Amount</th>
                        <th>Sender</th>
                        <th>Receiver</th>
                        <th>Dataset Label</th>
                        <th aria-label="Action" />
                      </tr>
                    </thead>

                    <tbody>
                      {transactions.length > 0 ? (
                        transactions.map((tx) => (
                          <tr
                            key={tx.id}
                            className="clickable-row"
                            onClick={() => loadTransactionDetails(tx.id)}
                          >
                            <td className="mono-cell">#{tx.id}</td>
                            <td>
                              <span className="tx-type-badge">{tx.type}</span>
                            </td>
                            <td className="amount-cell">
                              {formatNumber(tx.amount)}
                            </td>
                            <td className="mono-cell">{tx.nameOrig}</td>
                            <td className="mono-cell">{tx.nameDest}</td>
                            <td>
                              <span className={tx.isFraud ? "fraud" : "normal"}>
                                {tx.isFraud ? (
                                  <ShieldAlert size={13} />
                                ) : (
                                  <CheckCircle2 size={13} />
                                )}
                                <span>{tx.isFraud ? "Fraud" : "Normal"}</span>
                              </span>
                            </td>
                            <td className="row-action-cell">
                              <span className="row-inspect-hint">
                                Inspect <ArrowRight size={14} />
                              </span>
                            </td>
                          </tr>
                        ))
                      ) : (
                        <tr>
                          <td colSpan="7" className="empty-table-cell">
                            <div className="empty-state-inline">
                              <FileSearch size={22} />
                              <span>No matching transactions found.</span>
                            </div>
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>

                <div className="pagination">
                  <button
                    type="button"
                    disabled={page === 0}
                    onClick={() => setPage((p) => p - 1)}
                  >
                    <ChevronLeft size={16} />
                    <span>Previous</span>
                  </button>

                  <span>
                    Page <strong>{page + 1}</strong> of{" "}
                    <strong>{Math.max(1, Math.ceil(total / PAGE_SIZE))}</strong>
                    {" · "}
                    {formatNumber(total)} matching transactions
                  </span>

                  <button
                    type="button"
                    disabled={(page + 1) * PAGE_SIZE >= total}
                    onClick={() => setPage((p) => p + 1)}
                  >
                    <span>Next</span>
                    <ChevronRight size={16} />
                  </button>
                </div>
              </section>

              {/* Investigation History */}
              <section className="panel">
                <div className="panel-header">
                  <div>
                    <h2>Investigation History</h2>
                    <p className="subtitle">
                      Review previously investigated transactions, risk scores, and case status
                    </p>
                  </div>
                  <span className="panel-badge">
                    {formatNumber(historyTotal)} Cases
                  </span>
                </div>

                <div className="filters">
                  <div className="filter-search">
                    <Search size={16} className="filter-icon" />
                    <input
                      type="number"
                      min="1"
                      placeholder="Filter by Transaction ID"
                      value={historyTransactionId}
                      onChange={(e) => {
                        setHistoryTransactionId(e.target.value);
                        setHistoryPage(0);
                      }}
                    />
                  </div>

                  <button
                    type="button"
                    className="reset-btn"
                    onClick={() => {
                      setHistoryTransactionId("");
                      setHistoryPage(0);
                    }}
                  >
                    <RotateCcw size={15} />
                    <span>Clear Filter</span>
                  </button>

                  <button
                    type="button"
                    className="btn-secondary"
                    onClick={loadInvestigationHistory}
                    disabled={historyLoading}
                  >
                    <RefreshCw
                      size={15}
                      className={historyLoading ? "spin" : ""}
                    />
                    <span>
                      {historyLoading ? "Refreshing..." : "Refresh History"}
                    </span>
                  </button>
                </div>

                {historyError && (
                  <div className="alert-banner alert-warning-neutral" role="alert">
                    <AlertCircle size={16} />
                    <span>{historyError}</span>
                  </div>
                )}

                {historyLoading ? (
                  <div className="inline-loading">
                    <Loader2 size={20} className="spin" />
                    <span>Loading investigation history...</span>
                  </div>
                ) : (
                  <>
                    <p className="result-count">
                      <strong>{formatNumber(historyTotal)}</strong> investigation records found
                    </p>

                    <div className="table-wrap">
                      <table>
                        <thead>
                          <tr>
                            <th>Investigation ID</th>
                            <th>Transaction ID</th>
                            <th>Risk Score</th>
                            <th>Risk Level</th>
                            <th>Triggered Rules</th>
                            <th>Recommendation</th>
                            <th>Status</th>
                            <th>Date &amp; Time</th>
                          </tr>
                        </thead>

                        <tbody>
                          {history.length > 0 ? (
                            history.map((item) => {
                              const riskClass =
                                item.investigation.risk_level.toLowerCase();
                              const scoreValue = Math.min(
                                100,
                                Math.max(0, item.investigation.risk_score ?? 0)
                              );

                              return (
                                <tr key={item.id}>
                                  <td className="mono-cell">#{item.id}</td>
                                  <td className="mono-cell">
                                    TX-{item.transaction_id}
                                  </td>
                                  <td>
                                    <div className="score-cell">
                                      <div className="score-bar-track">
                                        <div
                                          className={`score-bar-fill ${riskClass}`}
                                          style={{ width: `${scoreValue}%` }}
                                        />
                                      </div>
                                      <span className="score-value">
                                        {item.investigation.risk_score}/100
                                      </span>
                                    </div>
                                  </td>
                                  <td>
                                    <span className={`risk-pill ${riskClass}`}>
                                      {item.investigation.risk_level}
                                    </span>
                                  </td>
                                  <td className="rules-cell">
                                    {item.investigation.triggered_rules.length >
                                    0 ? (
                                      <div className="rule-chips">
                                        {item.investigation.triggered_rules.map(
                                          (rule, idx) => (
                                            <span
                                              className="rule-chip"
                                              key={idx}
                                            >
                                              {rule}
                                            </span>
                                          )
                                        )}
                                      </div>
                                    ) : (
                                      <span className="muted-label">None</span>
                                    )}
                                  </td>
                                  <td>
                                    <span className="recommendation-pill">
                                      {item.investigation.recommendation}
                                    </span>
                                  </td>
                                  <td>
                                    <select
                                      value={item.status || "Pending"}
                                      onChange={(e) =>
                                        updateInvestigationStatus(
                                          item.id,
                                          e.target.value
                                        )
                                      }
                                    >
                                      <option value="Pending">Pending</option>
                                      <option value="Reviewed">Reviewed</option>
                                      <option value="Escalated">
                                        Escalated
                                      </option>
                                      <option value="Resolved">Resolved</option>
                                    </select>
                                  </td>
                                  <td className="date-cell">
                                    <Clock size={13} />
                                    <span>{formatDate(item.created_at)}</span>
                                  </td>
                                </tr>
                              );
                            })
                          ) : (
                            <tr>
                              <td colSpan="8" className="empty-table-cell">
                                <div className="empty-state-inline">
                                  <FileSearch size={22} />
                                  <span>No investigation history found.</span>
                                </div>
                              </td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>

                    <div className="pagination">
                      <button
                        type="button"
                        disabled={historyPage === 0}
                        onClick={() => setHistoryPage((p) => p - 1)}
                      >
                        <ChevronLeft size={16} />
                        <span>Previous</span>
                      </button>

                      <span>
                        Page <strong>{historyPage + 1}</strong> of{" "}
                        <strong>
                          {Math.max(1, Math.ceil(historyTotal / PAGE_SIZE))}
                        </strong>
                      </span>

                      <button
                        type="button"
                        disabled={
                          (historyPage + 1) * PAGE_SIZE >= historyTotal
                        }
                        onClick={() => setHistoryPage((p) => p + 1)}
                      >
                        <span>Next</span>
                        <ChevronRight size={16} />
                      </button>
                    </div>
                  </>
                )}
              </section>

              {detailsLoading && (
                <div className="modal-overlay">
                  <div className="modal modal-compact">
                    <div className="inline-loading">
                      <Loader2 size={22} className="spin" />
                      <span>Loading transaction details...</span>
                    </div>
                  </div>
                </div>
              )}

              {detailsError && (
                <div className="modal-overlay">
                  <div className="modal modal-compact">
                    <div className="alert-banner alert-warning-neutral">
                      <AlertCircle size={18} />
                      <span>{detailsError}</span>
                    </div>
                    <div className="modal-compact-actions">
                      <button
                        type="button"
                        className="btn-primary"
                        onClick={() => setDetailsError("")}
                      >
                        Close
                      </button>
                    </div>
                  </div>
                </div>
              )}

              {selectedTransaction && (
                <div
                  className="modal-overlay"
                  onClick={() => setSelectedTransaction(null)}
                >
                  <div
                    className="modal"
                    role="dialog"
                    aria-modal="true"
                    aria-labelledby="tx-modal-title"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <div className="modal-header">
                      <div>
                        <span className="modal-eyebrow">
                          Transaction Intelligence Dossier
                        </span>
                        <h2 id="tx-modal-title">
                          Transaction #{selectedTransaction.id}
                        </h2>
                      </div>
                      <div className="modal-header-right">
                        <span
                          className={
                            selectedTransaction.isFraud ? "fraud" : "normal"
                          }
                        >
                          {selectedTransaction.isFraud ? "Fraud" : "Normal"}
                        </span>
                        <button
                          type="button"
                          className="modal-close-btn"
                          onClick={() => setSelectedTransaction(null)}
                          aria-label="Close modal"
                        >
                          <X size={18} />
                        </button>
                      </div>
                    </div>

                    <div className="details-grid">
                      <div className="detail-item">
                        <span>Type</span>
                        <strong>{selectedTransaction.type}</strong>
                      </div>
                      <div className="detail-item">
                        <span>Amount</span>
                        <strong>{formatNumber(selectedTransaction.amount)}</strong>
                      </div>
                      <div className="detail-item">
                        <span>Sender</span>
                        <strong className="mono-text">
                          {selectedTransaction.nameOrig}
                        </strong>
                      </div>
                      <div className="detail-item">
                        <span>Receiver</span>
                        <strong className="mono-text">
                          {selectedTransaction.nameDest}
                        </strong>
                      </div>
                      <div className="detail-item">
                        <span>Step</span>
                        <strong>{selectedTransaction.step}</strong>
                      </div>
                      <div className="detail-item">
                        <span>Dataset Label</span>
                        <strong>
                          {selectedTransaction.isFraud ? "Fraud" : "Normal"}
                        </strong>
                      </div>
                      <div className="detail-item">
                        <span>Sender Previous Balance</span>
                        <strong>
                          {formatNumber(selectedTransaction.oldbalanceOrg)}
                        </strong>
                      </div>
                      <div className="detail-item">
                        <span>Sender New Balance</span>
                        <strong>
                          {formatNumber(selectedTransaction.newbalanceOrig)}
                        </strong>
                      </div>
                      <div className="detail-item">
                        <span>Receiver Previous Balance</span>
                        <strong>
                          {formatNumber(selectedTransaction.oldbalanceDest)}
                        </strong>
                      </div>
                      <div className="detail-item">
                        <span>Receiver New Balance</span>
                        <strong>
                          {formatNumber(selectedTransaction.newbalanceDest)}
                        </strong>
                      </div>
                    </div>

                    <div className="investigation-section">
                      <div className="investigation-header">
                        <div>
                          <h3>Risk Investigation</h3>
                          <p>
                            Execute deterministic rule engine evaluation and record case history
                          </p>
                        </div>

                        <button
                          type="button"
                          className="btn-primary"
                          onClick={() =>
                            investigateTransaction(selectedTransaction.id)
                          }
                          disabled={investigationLoading}
                        >
                          {investigationLoading ? (
                            <>
                              <Loader2 size={16} className="spin" />
                              <span>Investigating...</span>
                            </>
                          ) : (
                            <>
                              <SearchCheck size={16} />
                              <span>Investigate Transaction</span>
                            </>
                          )}
                        </button>
                      </div>

                      {investigationError && (
                        <div
                          className="alert-banner alert-warning-neutral"
                          role="alert"
                        >
                          <AlertCircle size={16} />
                          <span>{investigationError}</span>
                        </div>
                      )}

                      {investigation && (
                        <div className="risk-result">
                          <div className="risk-result-summary">
                            <div className="risk-metric">
                              <span>Risk Score</span>
                              <strong>{investigation.risk_score}/100</strong>
                              <div className="score-bar-track wide">
                                <div
                                  className={`score-bar-fill ${investigation.risk_level.toLowerCase()}`}
                                  style={{
                                    width: `${Math.min(
                                      100,
                                      Math.max(0, investigation.risk_score ?? 0)
                                    )}%`,
                                  }}
                                />
                              </div>
                            </div>

                            <div className="risk-metric">
                              <span>Risk Level</span>
                              <span
                                className={`risk-pill ${investigation.risk_level.toLowerCase()}`}
                              >
                                {investigation.risk_level}
                              </span>
                            </div>

                            <div className="risk-metric">
                              <span>Recommendation</span>
                              <span className="recommendation-pill">
                                {investigation.recommendation}
                              </span>
                            </div>
                          </div>

                          <div className="triggered-rules-block">
                            <h4>Triggered Rules</h4>

                            {investigation.triggered_rules.length > 0 ? (
                              <ul>
                                {investigation.triggered_rules.map(
                                  (rule, index) => (
                                    <li key={index}>{rule}</li>
                                  )
                                )}
                              </ul>
                            ) : (
                              <p className="muted-label">
                                No investigation rules triggered.
                              </p>
                            )}
                          </div>

                          <small>
                            Risk indicators are for investigation purposes and
                            do not confirm fraud.
                          </small>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {activePage === "users" && auth.user.role === "Admin" && (
            <div className="page-transition" key="users-view">
              <div className="page-intro">
                <div>
                  <h2>User Management</h2>
                  <p className="subtitle">
                    Create and manage TransVigil user accounts, role permissions, and workspace access
                  </p>
                </div>
                <span className="panel-badge">
                  {users.length} Registered Accounts
                </span>
              </div>

              <section className="panel">
                <form onSubmit={handleCreateUser} className="create-user-form">
                  <div className="form-section-head">
                    <div className="form-section-icon">
                      <UserPlus size={18} />
                    </div>
                    <div>
                      <h3>Create New User</h3>
                      <p>Provision a role-scoped account for your team</p>
                    </div>
                  </div>

                  <div className="field-group">
                    <label htmlFor="new-user-username">Username</label>
                    <input
                      id="new-user-username"
                      type="text"
                      placeholder="e.g. aarav.sharma"
                      value={newUser.username}
                      onChange={(e) =>
                        setNewUser({ ...newUser, username: e.target.value })
                      }
                      required
                    />
                  </div>

                  <div className="field-group">
                    <label htmlFor="new-user-email">Work Email</label>
                    <input
                      id="new-user-email"
                      type="email"
                      placeholder="name@transvigil.io"
                      value={newUser.email}
                      onChange={(e) =>
                        setNewUser({ ...newUser, email: e.target.value })
                      }
                      required
                    />
                  </div>

                  <div className="field-group">
                    <label htmlFor="new-user-password">Temporary Password</label>
                    <input
                      id="new-user-password"
                      type="password"
                      placeholder="Password (minimum 12 characters)"
                      value={newUser.password}
                      onChange={(e) =>
                        setNewUser({ ...newUser, password: e.target.value })
                      }
                      minLength={12}
                      required
                    />
                  </div>

                  <div className="field-group">
                    <label htmlFor="new-user-role">Assigned Role</label>
                    <select
                      id="new-user-role"
                      value={newUser.role}
                      onChange={(e) =>
                        setNewUser({ ...newUser, role: e.target.value })
                      }
                    >
                      <option value="Analyst">Analyst</option>
                      <option value="Manager">Manager</option>
                      <option value="Admin">Admin</option>
                    </select>
                  </div>

                  {createUserError && (
                    <div
                      className="alert-banner alert-warning-neutral form-full-row"
                      role="alert"
                    >
                      <AlertCircle size={16} />
                      <span className="error-text">{createUserError}</span>
                    </div>
                  )}

                  {createUserSuccess && (
                    <div
                      className="alert-banner alert-success-teal form-full-row"
                      role="status"
                    >
                      <CheckCircle2 size={16} />
                      <span className="success-text">{createUserSuccess}</span>
                    </div>
                  )}

                  <div className="form-submit-row">
                    <button
                      type="submit"
                      className="btn-primary"
                      disabled={createUserLoading}
                    >
                      {createUserLoading ? (
                        <>
                          <Loader2 size={16} className="spin" />
                          <span>Creating...</span>
                        </>
                      ) : (
                        <>
                          <UserPlus size={16} />
                          <span>Create User</span>
                        </>
                      )}
                    </button>
                  </div>
                </form>

                <div className="panel-header users-table-header">
                  <div>
                    <h3>Directory &amp; Access Controls</h3>
                    <p className="subtitle">
                      Adjust user roles or activate/deactivate access in real time
                    </p>
                  </div>
                </div>

                {usersError && (
                  <div className="alert-banner alert-warning-neutral" role="alert">
                    <AlertCircle size={16} />
                    <span>{usersError}</span>
                  </div>
                )}

                {usersLoading ? (
                  <div className="inline-loading">
                    <Loader2 size={20} className="spin" />
                    <span>Loading users...</span>
                  </div>
                ) : (
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>ID</th>
                          <th>Username</th>
                          <th>Email</th>
                          <th>Role</th>
                          <th>Status</th>
                        </tr>
                      </thead>

                      <tbody>
                        {users.length > 0 ? (
                          users.map((user) => (
                            <tr key={user.id}>
                              <td className="mono-cell">#{user.id}</td>
                              <td>
                                <div className="user-cell">
                                  <span className="user-cell-avatar">
                                    {(user.username || "U")
                                      .charAt(0)
                                      .toUpperCase()}
                                  </span>
                                  <strong>{user.username}</strong>
                                </div>
                              </td>
                              <td>{user.email}</td>
                              <td>
                                <select
                                  value={user.role}
                                  onChange={(e) =>
                                    handleRoleChange(user.id, e.target.value)
                                  }
                                >
                                  <option value="Analyst">Analyst</option>
                                  <option value="Manager">Manager</option>
                                  <option value="Admin">Admin</option>
                                </select>
                              </td>
                              <td>
                                <div className="user-status-actions">
                                  <span
                                    className={
                                      user.is_active
                                        ? "user-active"
                                        : "user-inactive"
                                    }
                                  >
                                    {user.is_active ? (
                                      <UserCheck size={13} />
                                    ) : (
                                      <Clock size={13} />
                                    )}
                                    <span>
                                      {user.is_active ? "Active" : "Inactive"}
                                    </span>
                                  </span>

                                  <button
                                    type="button"
                                    className={`status-action-btn ${
                                      user.is_active
                                        ? "deactivate"
                                        : "activate"
                                    }`}
                                    onClick={() =>
                                      handleUserStatusChange(
                                        user.id,
                                        !user.is_active
                                      )
                                    }
                                  >
                                    {user.is_active ? "Deactivate" : "Activate"}
                                  </button>
                                </div>
                              </td>
                            </tr>
                          ))
                        ) : (
                          <tr>
                            <td colSpan="5" className="empty-table-cell">
                              <div className="empty-state-inline">
                                <Users size={22} />
                                <span>No users found.</span>
                              </div>
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;

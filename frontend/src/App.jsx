
import { useEffect, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";
const PAGE_SIZE = 10;

function App() {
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
    const response = await fetch(`${API}/api/dashboard`);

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

    const response = await fetch(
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

      const response = await fetch(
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

  const updateInvestigationStatus = async (investigationId, newStatus) => {
    try {
      const response = await fetch(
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
      const response = await fetch(`${API}/api/transactions/${id}`);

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
      const response = await fetch(
        `${API}/api/transactions/${id}/investigate`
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
      try {
        await loadDashboard();
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    initialize();
  }, []);

  useEffect(() => {
    async function updateTransactions() {
      try {
        await loadTransactions();
      } catch (err) {
        setError(err.message);
      }
    }

    updateTransactions();
  }, [search, type, fraudOnly, minAmount, maxAmount, page]);

  useEffect(() => {
    loadInvestigationHistory();
  }, [historyPage, historyTransactionId]);

  function resetFilters() {
    setSearch("");
    setType("");
    setFraudOnly(false);
    setMinAmount("");
    setMaxAmount("");
    setPage(0);
  }

  if (loading) {
    return <div className="app">Loading OpsPilot...</div>;
  }

  if (error) {
    return <div className="app">Error: {error}</div>;
  }

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>OpsPilot</h1>
          <p>AI-Powered Financial Operations Platform</p>
        </div>
        <span className="status">● Backend Connected</span>
      </header>

      <main>
        <h2>Operations Overview</h2>
        <p className="subtitle">
          Financial transaction monitoring workspace
        </p>

        {dashboard && (
          <section className="stats">
            <div className="stat-card">
              <p>Total Transactions</p>
              <h2>{formatNumber(dashboard.total_transactions)}</h2>
            </div>

            <div className="stat-card">
              <p>Fraud Transactions</p>
              <h2>{formatNumber(dashboard.fraud_count)}</h2>
            </div>

            <div className="stat-card">
              <p>Normal Transactions</p>
              <h2>{formatNumber(dashboard.normal_count)}</h2>
            </div>

            <div className="stat-card">
              <p>Fraud Rate</p>
              <h2>{dashboard.fraud_rate}%</h2>
            </div>
          </section>
        )}

        {dashboard && (
          <section className="panel">
            <h2>Transaction Type Distribution</h2>

            <div className="type-list">
              {dashboard.transaction_types.map((item) => (
                <div className="type-row" key={item.type}>
                  <span>{item.type}</span>
                  <strong>{formatNumber(item.count)}</strong>
                </div>
              ))}
            </div>
          </section>
        )}

        <section className="panel">
          <h2>Transaction Explorer</h2>
          <p className="subtitle">
            Search and filter transactions for investigation
          </p>

          <div className="filters">
            <input
              placeholder="Search sender or receiver ID..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(0);
              }}
            />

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

            <label className="fraud-filter">
              <input
                type="checkbox"
                checked={fraudOnly}
                onChange={(e) => {
                  setFraudOnly(e.target.checked);
                  setPage(0);
                }}
              />
              Fraud-labelled only
            </label>

            <button className="reset-btn" onClick={resetFilters}>
              Reset Filters
            </button>
          </div>

          <p className="result-count">
            Showing {transactions.length} records on this page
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
                      <td>{tx.id}</td>
                      <td>{tx.type}</td>
                      <td>{formatNumber(tx.amount)}</td>
                      <td>{tx.nameOrig}</td>
                      <td>{tx.nameDest}</td>
                      <td>
                        <span className={tx.isFraud ? "fraud" : "normal"}>
                          {tx.isFraud ? "Fraud" : "Normal"}
                        </span>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan="6">No matching transactions found.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="pagination">
            <button
              disabled={page === 0}
              onClick={() => setPage((p) => p - 1)}
            >
              Previous
            </button>

            <span>
              Page {page + 1} of {Math.max(1, Math.ceil(total / PAGE_SIZE))}
              {" | "}
              {formatNumber(total)} matching transactions
            </span>

            <button
              disabled={(page + 1) * PAGE_SIZE >= total}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </button>
          </div>
        </section>

        {/* Investigation History */}
        <section className="panel">
          <h2>Investigation History</h2>
          <p className="subtitle">
            Review previously investigated transactions and their risk results
          </p>

          <div className="filters">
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

            <button
              className="reset-btn"
              onClick={() => {
                setHistoryTransactionId("");
                setHistoryPage(0);
              }}
            >
              Clear Filter
            </button>

            <button
              onClick={loadInvestigationHistory}
              disabled={historyLoading}
            >
              {historyLoading ? "Refreshing..." : "Refresh History"}
            </button>
          </div>

          {historyError && (
            <p className="error-text">{historyError}</p>
          )}

          {historyLoading ? (
            <p>Loading investigation history...</p>
          ) : (
            <>
              <p className="result-count">
                {formatNumber(historyTotal)} investigation records found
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
                      <th>Date & Time</th>
                    </tr>
                  </thead>

                  <tbody>
                    {history.length > 0 ? (
                      history.map((item) => (
                        <tr key={item.id}>
                          <td>{item.id}</td>
                          <td>{item.transaction_id}</td>
                          <td>
                            {item.investigation.risk_score}/100
                          </td>
                          <td>
                            <span
                              className={
                                item.investigation.risk_level.toLowerCase()
                              }
                            >
                              {item.investigation.risk_level}
                            </span>
                          </td>
                          <td>
                            {item.investigation.triggered_rules.length > 0
                              ? item.investigation.triggered_rules.join(", ")
                              : "None"}
                          </td>
                          <td>
                            {item.investigation.recommendation}
                          </td>
                          <td>
                            <select
                              value={item.status || "Pending"}
                              onChange={(e) =>
                                updateInvestigationStatus(item.id, e.target.value)
                              }
                            >
                              <option value="Pending">Pending</option>
                              <option value="Reviewed">Reviewed</option>
                              <option value="Escalated">Escalated</option>
                              <option value="Resolved">Resolved</option>
                            </select>
                          </td>
                          <td>{formatDate(item.created_at)}</td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan="8">
                          No investigation history found.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>

              <div className="pagination">
                <button
                  disabled={historyPage === 0}
                  onClick={() => setHistoryPage((p) => p - 1)}
                >
                  Previous
                </button>

                <span>
                  Page {historyPage + 1} of{" "}
                  {Math.max(1, Math.ceil(historyTotal / PAGE_SIZE))}
                </span>

                <button
                  disabled={
                    (historyPage + 1) * PAGE_SIZE >= historyTotal
                  }
                  onClick={() => setHistoryPage((p) => p + 1)}
                >
                  Next
                </button>
              </div>
            </>
          )}
        </section>

        {detailsLoading && (
          <div className="modal-overlay">
            <div className="modal">
              Loading transaction details...
            </div>
          </div>
        )}

        {detailsError && (
          <div className="modal-overlay">
            <div className="modal">
              <p>{detailsError}</p>
              <button onClick={() => setDetailsError("")}>
                Close
              </button>
            </div>
          </div>
        )}

        {selectedTransaction && (
          <div
            className="modal-overlay"
            onClick={() => setSelectedTransaction(null)}
          >
            <div className="modal" onClick={(e) => e.stopPropagation()}>
              <div className="modal-header">
                <h2>Transaction Details</h2>
                <button onClick={() => setSelectedTransaction(null)}>
                  Close
                </button>
              </div>

              <h3>Transaction #{selectedTransaction.id}</h3>

              <div className="details-grid">
                <p><strong>Type:</strong> {selectedTransaction.type}</p>
                <p><strong>Amount:</strong> {formatNumber(selectedTransaction.amount)}</p>
                <p><strong>Sender:</strong> {selectedTransaction.nameOrig}</p>
                <p><strong>Receiver:</strong> {selectedTransaction.nameDest}</p>
                <p><strong>Step:</strong> {selectedTransaction.step}</p>
                <p><strong>Dataset Label:</strong> {selectedTransaction.isFraud ? "Fraud" : "Normal"}</p>

                <p><strong>Sender Previous Balance:</strong> {formatNumber(selectedTransaction.oldbalanceOrg)}</p>
                <p><strong>Sender New Balance:</strong> {formatNumber(selectedTransaction.newbalanceOrig)}</p>
                <p><strong>Receiver Previous Balance:</strong> {formatNumber(selectedTransaction.oldbalanceDest)}</p>
                <p><strong>Receiver New Balance:</strong> {formatNumber(selectedTransaction.newbalanceDest)}</p>
              </div>

              <div className="investigation-section">
                <h3>Risk Investigation</h3>

                <button
                  onClick={() => investigateTransaction(selectedTransaction.id)}
                  disabled={investigationLoading}
                >
                  {investigationLoading
                    ? "Investigating..."
                    : "Investigate Transaction"}
                </button>

                {investigationError && (
                  <p className="error-text">{investigationError}</p>
                )}

                {investigation && (
                  <div className="risk-result">
                    <p>
                      <strong>Risk Score:</strong>{" "}
                      {investigation.risk_score}/100
                    </p>

                    <p>
                      <strong>Risk Level:</strong>{" "}
                      {investigation.risk_level}
                    </p>

                    <p>
                      <strong>Recommendation:</strong>{" "}
                      {investigation.recommendation}
                    </p>

                    <h4>Triggered Rules</h4>

                    {investigation.triggered_rules.length > 0 ? (
                      <ul>
                        {investigation.triggered_rules.map((rule, index) => (
                          <li key={index}>{rule}</li>
                        ))}
                      </ul>
                    ) : (
                      <p>No investigation rules triggered.</p>
                    )}

                    <small>
                      Risk indicators are for investigation purposes and do
                      not confirm fraud.
                    </small>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;

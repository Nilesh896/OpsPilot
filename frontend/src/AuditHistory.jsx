import { useEffect, useRef, useState } from "react";
import {
    AlertCircle, ArrowUpRight, CheckCircle2, ChevronLeft, ChevronRight,
    FileSearch, Loader2, RefreshCw, ShieldCheck, X,
} from "lucide-react";
import "./AuditHistory.css";

const PAGE_SIZE = 20;
const DETAIL_SIZE = 100;
const ACTIONS = {
    GET_DASHBOARD: "Retrieve dashboard",
    GET_TRANSACTION: "Retrieve transaction",
    SEARCH_TRANSACTIONS: "Search transactions",
    INVESTIGATE_TRANSACTION: "Investigate transaction",
    GET_INVESTIGATION_HISTORY: "Retrieve investigation history",
    UPDATE_INVESTIGATION_STATUS: "Update investigation status",
};
const STAGES = {
    request: "Workflow request",
    confirmation: "Confirmation",
    execution: "Workflow outcome",
    step_start: "Step started",
    step_execution: "Step outcome",
};
const OUTCOMES = {
    ready: "Ready", success: "Success", denied: "Denied", failed: "Failed",
    confirmation_required: "Approval required", confirmed: "Confirmed",
    clarification_required: "Clarification required", execution_uncertain: "Uncertain",
    cancelled: "Cancelled", partial_failure: "Partial failure", skipped: "Skipped",
};
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const formatNumber = (value) => new Intl.NumberFormat("en-IN").format(value);

function formatDate(value) {
    if (!value) return "Not reported";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? "Not reported" : date.toLocaleString("en-IN", {
        dateStyle: "medium", timeStyle: "medium",
    });
}

function actionLabel(event) {
    return ACTIONS[event.action] ?? STAGES[event.stage] ?? "Workflow event";
}

function verificationLabel(value) {
    return value === true ? "Verified" : value === false ? "Not verified" : "Not reported";
}

function executionLabel(value) {
    return value === true ? "Executed" : value === false ? "Not executed" : "Not reported";
}

function parameterText(parameters) {
    const parts = [];
    if (parameters?.transaction_id != null) parts.push(`Transaction #${parameters.transaction_id}`);
    if (parameters?.investigation_id != null) parts.push(`Investigation #${parameters.investigation_id}`);
    if (parameters?.status != null) parts.push(`Status: ${parameters.status}`);
    return parts.join(" · ") || "No recorded parameters";
}

function Outcome({ value }) {
    const tone = value === "success" || value === "confirmed" ? "positive" :
        ["failed", "denied", "execution_uncertain", "partial_failure"].includes(value) ? "negative" :
            ["confirmation_required", "clarification_required"].includes(value) ? "attention" : "neutral";
    return <span className={`audit-outcome ${tone}`}>{OUTCOMES[value] ?? "Unknown"}</span>;
}

// Store each response with its query identity. A previous page's response
// cannot be displayed as the newly requested page, even during a refresh.
function useAuditQuery(api, authFetch, workflowId, page, pageSize, refresh) {
    const path = workflowId ? `/audit/history/${encodeURIComponent(workflowId)}` : "/audit/history";
    const url = `${api}/api/intelligence${path}?limit=${pageSize}&offset=${page * pageSize}`;
    const [settled, setSettled] = useState(null);

    useEffect(() => {
        const controller = new AbortController();
        let active = true;
        async function load() {
            try {
                const response = await authFetch(url, { signal: controller.signal });
                const payload = await response.json();
                if (!response.ok) {
                    throw new Error(typeof payload.detail === "string" ? payload.detail : "Unable to load audit history.");
                }
                if (!Array.isArray(payload.events) || !Number.isSafeInteger(payload.total) || payload.total < 0) {
                    throw new Error("Invalid audit history response.");
                }
                if (active) setSettled({ url, refresh, authFetch, data: payload, error: "" });
            } catch (err) {
                if (active && !controller.signal.aborted) {
                    setSettled({ url, refresh, authFetch, data: null, error: err.message || "Unable to load audit history." });
                }
            }
        }
        load();
        return () => { active = false; controller.abort(); };
    }, [url, refresh, authFetch]);

    const current = settled?.url === url && settled?.refresh === refresh && settled?.authFetch === authFetch;
    return {
        loading: !current,
        data: current ? settled.data : null,
        error: current ? settled.error : "",
    };
}

function Pagination({ page, pageSize, total, count, setPage }) {
    return (
        <div className="pagination audit-pagination">
            <button type="button" disabled={page === 0} onClick={() => setPage((p) => p - 1)}>
                <ChevronLeft size={16} /> Previous
            </button>
            <span>{count ? `${formatNumber(page * pageSize + 1)}–${formatNumber(page * pageSize + count)}` : "0"} of {formatNumber(total)} events</span>
            <button type="button" disabled={(page + 1) * pageSize >= total} onClick={() => setPage((p) => p + 1)}>
                Next <ChevronRight size={16} />
            </button>
        </div>
    );
}

function QueryState({ loading, error, empty, onRetry }) {
    if (loading) return <div className="inline-loading" role="status"><Loader2 size={20} className="spin" /> Loading audit records...</div>;
    if (error) return (
        <div className="audit-error" role="alert">
            <AlertCircle size={18} /><span>{error}</span>
            <button type="button" className="btn-secondary" onClick={onRetry}>Retry</button>
        </div>
    );
    if (empty) return <div className="audit-empty"><FileSearch size={25} /><h3>No audit events on this page</h3><p>Recorded intelligence workflow activity will appear here.</p></div>;
    return null;
}

function WorkflowTrail({ api, authFetch, workflowId, onClose, trailRef }) {
    const [page, setPage] = useState(0);
    const [refresh, setRefresh] = useState(0);
    const { loading, data, error } = useAuditQuery(api, authFetch, workflowId, page, DETAIL_SIZE, refresh);
    const retry = () => setRefresh((value) => value + 1);
    const events = data?.events ?? [];
    return (
        <section ref={trailRef} tabIndex={-1} style={{ scrollMarginTop: "96px" }} className="panel audit-trail" aria-labelledby="audit-trail-heading" aria-busy={loading}>
            <div className="panel-header audit-panel-header">
                <div>
                    <span className="editorial-kicker">02 / Workflow dossier</span>
                    <h2 id="audit-trail-heading">Chronological action trail</h2>
                    <p className="audit-full-reference">{workflowId}</p>
                </div>
                <div className="audit-controls">
                    <button type="button" className="btn-secondary" disabled={loading} onClick={retry}><RefreshCw size={15} /> Refresh</button>
                    <button type="button" className="btn-secondary" onClick={onClose}><X size={15} /> Close</button>
                </div>
            </div>
            <QueryState loading={loading} error={error} empty={Boolean(data && !events.length)} onRetry={retry} />
            {data && <>
                <p className="result-count">{formatNumber(data.total)} persisted events · Oldest first</p>
                <ol className="audit-timeline">
                    {events.map((event) => (
                        <li key={event.id} className="audit-timeline-item">
                            <span className="audit-node" aria-hidden="true">{event.outcome === "success" ? <CheckCircle2 size={16} /> : <span />}</span>
                            <div className="audit-event-body">
                                <div className="audit-event-heading">
                                    <div><span className="editorial-kicker">{STAGES[event.stage] ?? event.stage}{event.step_id ? ` / ${event.step_id}` : ""}</span><h3>{actionLabel(event)}</h3></div>
                                    <Outcome value={event.outcome} />
                                </div>
                                <p className="audit-parameters">{parameterText(event.parameters)}</p>
                                <div className="audit-event-meta">
                                    <span>{executionLabel(event.executed)}</span>
                                    <span>{verificationLabel(event.verified)}</span>
                                    <span>{event.user_role}</span>
                                    {event.error_code != null && <span>Error code: {event.error_code}</span>}
                                    <time dateTime={event.created_at}>{formatDate(event.created_at)}</time>
                                    <span>Event #{event.id}</span>
                                </div>
                            </div>
                        </li>
                    ))}
                </ol>
                <Pagination page={page} pageSize={DETAIL_SIZE} total={data.total} count={events.length} setPage={setPage} />
            </>}
            <p className="audit-note">A step-start record without a corresponding outcome may indicate interrupted execution or incomplete audit recording. Do not assume that a write failed or retry it blindly.</p>
        </section>
    );
}

export default function AuditHistory({ api, authFetch }) {
    const [page, setPage] = useState(0);
    const [refresh, setRefresh] = useState(0);
    const [selectedWorkflow, setSelectedWorkflow] = useState(null);
    const trailRef = useRef(null);

    // The dossier is rendered below the paginated table. Reveal it on selection.
    useEffect(() => {
        if (selectedWorkflow && trailRef.current) {
            trailRef.current.focus({ preventScroll: true });
            trailRef.current.scrollIntoView({ behavior: "instant", block: "start" });
        }
    }, [selectedWorkflow]);

    function openWorkflow(workflowId) {
        if (selectedWorkflow === workflowId && trailRef.current) {
            // Selecting an already-open workflow should also reveal the dossier.
            trailRef.current.focus({ preventScroll: true });
            trailRef.current.scrollIntoView({ behavior: "instant", block: "start" });
        } else {
            setSelectedWorkflow(workflowId);
        }
    }

    const { loading, data, error } = useAuditQuery(api, authFetch, null, page, PAGE_SIZE, refresh);
    const retry = () => setRefresh((value) => value + 1);
    const events = data?.events ?? [];

    return (
        <div className="page-transition audit-page">
            <div className="page-intro editorial-intro">
                <div><span className="editorial-kicker">Operational transparency</span><h2>Every action, accounted for.</h2><p className="subtitle">Inspect recorded intelligence workflows, execution outcomes and verification evidence.</p></div>
                <span className="audit-scope"><ShieldCheck size={16} /> Your workflow records only</span>
            </div>
            <section className="panel audit-history-panel" aria-labelledby="audit-history-heading" aria-busy={loading}>
                <div className="panel-header audit-panel-header">
                    <div><span className="editorial-kicker">01 / Activity register</span><h2 id="audit-history-heading">Recent audit events</h2><p className="subtitle">Newest first · Select a workflow to inspect its full action trail.</p></div>
                    <div className="audit-controls">
                        {data && <span className="panel-badge">{formatNumber(data.total)} Events</span>}
                        <button type="button" className="btn-secondary" onClick={retry} disabled={loading}><RefreshCw size={15} className={loading ? "spin" : ""} /> Refresh</button>
                    </div>
                </div>
                <QueryState loading={loading} error={error} empty={Boolean(data && !events.length)} onRetry={retry} />
                {data && <>
                    {events.length > 0 && <div className="table-wrap audit-table-wrap">
                        <table className="audit-table">
                            <thead><tr><th scope="col">Recorded at</th><th scope="col">Action / stage</th><th scope="col">Outcome</th><th scope="col">Verification</th><th scope="col">Workflow</th></tr></thead>
                            <tbody>{events.map((event) => (
                                <tr key={event.id}>
                                    <td><time dateTime={event.created_at}>{formatDate(event.created_at)}</time><small>Event #{event.id}</small></td>
                                    <td><strong>{actionLabel(event)}</strong><small>{STAGES[event.stage] ?? event.stage}{event.step_id ? ` · ${event.step_id}` : ""}</small><small>{parameterText(event.parameters)}</small></td>
                                    <td><Outcome value={event.outcome} /></td>
                                    <td><span className={event.verified === true ? "audit-verified" : ""}>{verificationLabel(event.verified)}</span></td>
                                    <td>{UUID_PATTERN.test(event.workflow_id ?? "") ? <button type="button" className="audit-reference-button" title={event.workflow_id} aria-label={`Inspect workflow ${event.workflow_id}`} aria-pressed={selectedWorkflow === event.workflow_id} onClick={() => openWorkflow(event.workflow_id)}>{event.workflow_id.slice(0, 8)}… <ArrowUpRight size={14} /></button> : <span>Unavailable</span>}</td>
                                </tr>
                            ))}</tbody>
                        </table>
                    </div>}
                    <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} count={events.length} setPage={setPage} />
                </>}
            </section>
            {selectedWorkflow && <WorkflowTrail key={selectedWorkflow} api={api} authFetch={authFetch} workflowId={selectedWorkflow} trailRef={trailRef} onClose={() => setSelectedWorkflow(null)} />}
            <footer className="audit-footer"><ShieldCheck size={15} /> Read-only audit records · Access scoped to your account · Recorded outcomes, not fraud determinations</footer>
        </div>
    );
}

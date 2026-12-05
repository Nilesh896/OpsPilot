import { useEffect, useRef, useState } from "react";
import {
    ArrowRight,
    ArrowUpRight,
    ShieldCheck,
    AlertCircle,
    CheckCircle2,
    Clock,
    Loader2,
    FileSearch,
} from "lucide-react";
import "./IntelligenceWorkflow.css";

const COMMANDS = [
    {
        title: "Inspect, investigate and escalate",
        message: "Inspect transaction 20, investigate its risk and escalate the case",
    },
    {
        title: "Review workspace activity",
        message: "Show financial overview and recent investigations",
    },
    {
        title: "Workspace overview",
        message: "Show dashboard",
    },
    {
        title: "Inspect a transaction",
        message: "Show transaction 20",
    },
    {
        title: "Explore large transfers",
        message: "Show transfers of at least 200000",
    },
    {
        title: "Investigate transaction",
        message: "Investigate transaction 20",
    },
    {
        title: "Review previous investigations",
        message: "Show investigation history",
    },
];

const ACTION_LABELS = {
    GET_DASHBOARD: "Retrieve dashboard",
    GET_TRANSACTION: "Retrieve transaction",
    SEARCH_TRANSACTIONS: "Search transactions",
    INVESTIGATE_TRANSACTION: "Investigate transaction",
    GET_INVESTIGATION_HISTORY: "Retrieve investigation history",
    UPDATE_INVESTIGATION_STATUS: "Update investigation status",
};

const STATUS_LABELS = {
    success: "Workflow completed",
    confirmation_required: "Confirmation required",
    clarification_required: "Clarification required",
    denied: "Permission or request denied",
    failed: "Workflow failed",
    partial_failure: "Workflow partially completed",
    skipped: "Step skipped",
    execution_uncertain: "Execution could not be verified",
    cancelled: "Cancelled locally",
};

const formatNumber = (value) =>
    value == null
        ? "N/A"
        : new Intl.NumberFormat("en-IN", {
            maximumFractionDigits: 2,
        }).format(value);

function DetailGrid({ items }) {
    return (
        <div className="details-grid">
            {items.map(([label, value]) => (
                <div className="detail-item" key={label}>
                    <span>{label}</span>
                    <strong>{value ?? "N/A"}</strong>
                </div>
            ))}
        </div>
    );
}

function ResultTable({ headers, rows }) {
    return (
        <div className="table-wrap">
            <table>
                <thead>
                    <tr>
                        {headers.map((header) => (
                            <th key={header}>{header}</th>
                        ))}
                    </tr>
                </thead>
                <tbody>
                    {rows.length ? (
                        rows.map((row, index) => (
                            <tr key={index}>
                                {row.map((value, column) => (
                                    <td key={column}>{value ?? "N/A"}</td>
                                ))}
                            </tr>
                        ))
                    ) : (
                        <tr>
                            <td
                                colSpan={headers.length}
                                className="empty-table-cell"
                            >
                                No matching records found.
                            </td>
                        </tr>
                    )}
                </tbody>
            </table>
        </div>
    );
}

function WorkflowResult({ response }) {
    const data = response.result;

    if (response.status !== "success" || !data) {
        return null;
    }

    switch (response.action) {
        case "GET_DASHBOARD":
            return (
                <>
                    <div className="intel-metrics">
                        {[
                            ["Total transactions", formatNumber(data.total_transactions)],
                            ["Fraud-labelled", formatNumber(data.fraud_count)],
                            ["Normal transactions", formatNumber(data.normal_count)],
                            ["Fraud rate", `${data.fraud_rate}%`],
                        ].map(([label, value]) => (
                            <div className="intel-metric" key={label}>
                                <span>{label}</span>
                                <strong>{value}</strong>
                            </div>
                        ))}
                    </div>

                    <DetailGrid
                        items={[
                            ["Total transaction amount", formatNumber(data.total_amount)],
                        ]}
                    />

                    <ResultTable
                        headers={["Transaction type", "Records"]}
                        rows={(data.transaction_types ?? []).map((item) => [
                            item.type,
                            formatNumber(item.count),
                        ])}
                    />
                </>
            );

        case "GET_TRANSACTION":
            return (
                <DetailGrid
                    items={[
                        ["Transaction ID", `#${data.id}`],
                        ["Type", data.type],
                        ["Amount", formatNumber(data.amount)],
                        ["Simulation step", data.step],
                        ["Sender", data.nameOrig],
                        ["Receiver", data.nameDest],
                        ["Sender previous balance", formatNumber(data.oldbalanceOrg)],
                        ["Sender new balance", formatNumber(data.newbalanceOrig)],
                        ["Receiver previous balance", formatNumber(data.oldbalanceDest)],
                        ["Receiver new balance", formatNumber(data.newbalanceDest)],
                        ["Dataset label", data.isFraud ? "Fraud" : "Normal"],
                    ]}
                />
            );

        case "SEARCH_TRANSACTIONS":
            return (
                <>
                    <p className="result-count">
                        Showing {data.count} of {formatNumber(data.total)} matching records
                    </p>

                    <ResultTable
                        headers={[
                            "ID",
                            "Type",
                            "Amount",
                            "Sender",
                            "Receiver",
                            "Dataset label",
                        ]}
                        rows={(data.transactions ?? []).map((tx) => [
                            `#${tx.id}`,
                            tx.type,
                            formatNumber(tx.amount),
                            tx.nameOrig,
                            tx.nameDest,
                            tx.isFraud ? "Fraud" : "Normal",
                        ])}
                    />
                </>
            );

        case "INVESTIGATE_TRANSACTION": {
            const risk = data.investigation;

            if (!risk) return null;

            const riskClass = risk.risk_level.toLowerCase();

            return (
                <div className="risk-result">
                    <p className="editorial-kicker">
                        Investigation #{data.investigation_id}
                        {" · "}
                        Transaction #{data.transaction_id}
                    </p>

                    <div className="intel-risk-score">
                        <strong>{risk.risk_score}/100</strong>

                        <span className={`risk-pill ${riskClass}`}>
                            {risk.risk_level} Risk
                        </span>
                    </div>

                    <div className="score-bar-track wide">
                        <div
                            className={`score-bar-fill ${riskClass}`}
                            style={{
                                width: `${Math.min(
                                    100,
                                    Math.max(0, risk.risk_score)
                                )}%`,
                            }}
                        />
                    </div>

                    <div className="triggered-rules-block">
                        <h4>Triggered risk rules</h4>

                        {risk.triggered_rules?.length ? (
                            <ul>
                                {risk.triggered_rules.map((rule, index) => (
                                    <li key={index}>{rule}</li>
                                ))}
                            </ul>
                        ) : (
                            <p className="muted-label">No rules triggered.</p>
                        )}
                    </div>

                    <div className="intel-recommendation">
                        <span>Recommendation</span>
                        <strong>{risk.recommendation}</strong>
                    </div>

                    <small>
                        Risk indicators support investigation and do not confirm fraud.
                    </small>
                </div>
            );
        }

        case "GET_INVESTIGATION_HISTORY":
            return (
                <>
                    <p className="result-count">
                        Showing {data.count} of {formatNumber(data.total)} cases
                    </p>

                    <ResultTable
                        headers={[
                            "Investigation",
                            "Transaction",
                            "Risk score",
                            "Risk level",
                            "Status",
                            "Recommendation",
                        ]}
                        rows={(data.investigations ?? []).map((item) => [
                            `#${item.id}`,
                            `#${item.transaction_id}`,
                            item.investigation?.risk_score,
                            item.investigation?.risk_level,
                            item.status,
                            item.investigation?.recommendation,
                        ])}
                    />
                </>
            );

        case "UPDATE_INVESTIGATION_STATUS":
            return (
                <DetailGrid
                    items={[
                        ["Investigation ID", `#${data.investigation_id}`],
                        ["Updated status", data.status],
                        [
                            "Database verification",
                            response.verified === true
                                ? "Verified"
                                : "Not verified",
                        ],
                    ]}
                />
            );

        default:
            return null;
    }
}

const WRITE_ACTIONS = new Set([
    "INVESTIGATE_TRANSACTION",
    "UPDATE_INVESTIGATION_STATUS",
]);

const STEP_STATUS = {
    success: "Completed",
    failed: "Failed",
    denied: "Denied",
    skipped: "Skipped",
    execution_uncertain: "Outcome uncertain",
};

const isRecord = (value) =>
    value !== null && typeof value === "object" && !Array.isArray(value);

const isId = (value) => Number.isSafeInteger(value) && value > 0;

// Client-side preview checks only. The server remains the authorization boundary.
function isApprovalPlan(plan) {
    if (
        !isRecord(plan) || plan.kind !== "workflow_plan" ||
        plan.status !== "ready" || plan.requires_confirmation !== true ||
        typeof plan.objective !== "string" || !plan.objective.trim() ||
        !Array.isArray(plan.steps) || plan.steps.length < 1 ||
        plan.steps.length > 8 || plan.step_count !== plan.steps.length
    ) return false;

    const seen = new Map();
    let hasWrite = false;

    for (const step of plan.steps) {
        if (
            !isRecord(step) || typeof step.step_id !== "string" ||
            !/^[a-z][a-z0-9_]{0,39}$/.test(step.step_id) ||
            seen.has(step.step_id) || !Object.hasOwn(ACTION_LABELS, step.action) ||
            !isRecord(step.parameters) || !isRecord(step.bindings) ||
            !Array.isArray(step.depends_on) ||
            new Set(step.depends_on).size !== step.depends_on.length ||
            !step.depends_on.every((id) => seen.has(id))
        ) return false;

        const isWrite = WRITE_ACTIONS.has(step.action);
        if (step.requires_confirmation !== isWrite) return false;
        hasWrite ||= isWrite;

        if (["GET_TRANSACTION", "INVESTIGATE_TRANSACTION"].includes(step.action)
            && !isId(step.parameters.transaction_id)) return false;

        if (step.action === "UPDATE_INVESTIGATION_STATUS") {
            if (!["Pending", "Reviewed", "Escalated", "Resolved"].includes(step.parameters.status)) return false;
            if (!Object.hasOwn(step.bindings, "investigation_id") &&
                !isId(step.parameters.investigation_id)) return false;
        }

        for (const [target, binding] of Object.entries(step.bindings)) {
            if (
                !isRecord(binding) || Object.hasOwn(step.parameters, target) ||
                step.action !== "UPDATE_INVESTIGATION_STATUS" ||
                target !== "investigation_id" || binding.result_field !== "investigation_id" ||
                !step.depends_on.includes(binding.source_step) ||
                seen.get(binding.source_step)?.action !== "INVESTIGATE_TRANSACTION"
            ) return false;
        }
        seen.set(step.step_id, step);
    }
    return hasWrite;
}

function isApprovalResponse(data, token) {
    if (
        typeof token !== "string" || !/^[A-Za-z0-9_-]{43}$/.test(token) ||
        !Number.isInteger(data.expires_in) || data.expires_in <= 0 ||
        data.expires_in > 300 || data.executed !== false
    ) return false;

    if (data.kind === "workflow_plan") return isApprovalPlan(data.plan);

    if (!WRITE_ACTIONS.has(data.action) || !isRecord(data.parameters)) return false;
    return data.action === "INVESTIGATE_TRANSACTION"
        ? isId(data.parameters.transaction_id)
        : isId(data.parameters.investigation_id) &&
        ["Pending", "Reviewed", "Escalated", "Resolved"].includes(data.parameters.status);
}

function parameterItems(parameters) {
    return Object.entries(parameters ?? {}).map(([key, value]) => [
        key.replaceAll("_", " "),
        value === null ? "N/A" : typeof value === "object" ? JSON.stringify(value) : String(value),
    ]);
}

function PlanPreview({ plan, awaitingApproval }) {
    if (!Array.isArray(plan?.steps)) return null;

    const stepNumber = (id) => {
        const index = plan.steps.findIndex((step) => step.step_id === id);
        return index >= 0 ? String(index + 1).padStart(2, "0") : id;
    };

    return (
        <section className="intel-plan" aria-label="Generated workflow plan">
            <div className="intel-plan-heading">
                <div>
                    <span className="editorial-kicker">Generated workflow</span>
                    <h3>{plan.objective}</h3>
                </div>
                <span className="intel-plan-count">{plan.steps.length} actions</span>
            </div>
            <p className="intel-plan-note">
                {awaitingApproval
                    ? "Review every planned action below. No application action has been executed yet."
                    : "Planned actions only. This is not evidence of execution."}
            </p>
            <ol className="intel-step-list">
                {plan.steps.map((step, index) => (
                    <li className="intel-step" key={step.step_id}>
                        <div className="intel-step-heading">
                            <span className="intel-step-number">{String(index + 1).padStart(2, "0")}</span>
                            <h4>{ACTION_LABELS[step.action] ?? step.action}</h4>
                            <span className={`intel-step-tag ${step.requires_confirmation ? "write" : "read"}`}>
                                {step.requires_confirmation ? "Write action" : "Read only"}
                            </span>
                        </div>
                        {Object.keys(step.parameters ?? {}).length > 0 && (
                            <DetailGrid items={parameterItems(step.parameters)} />
                        )}
                        {step.depends_on?.length > 0 && (
                            <p className="intel-step-dependency">Depends on step {step.depends_on.map(stepNumber).join(", ")}</p>
                        )}
                        {Object.entries(step.bindings ?? {}).map(([target, binding]) => (
                            <p className="intel-step-binding" key={target}>
                                {target.replaceAll("_", " ")} will be taken from the verified result of step {stepNumber(binding.source_step)}.
                            </p>
                        ))}
                    </li>
                ))}
            </ol>
        </section>
    );
}

function ExecutionTimeline({ response }) {
    const results = response.step_results;
    if (!Array.isArray(results) || !results.length) return null;

    const steps = response.plan?.steps ?? [];
    const total = response.step_count ?? (steps.length || results.length);
    const completed = response.completed_count ?? results.filter(
        (step) => step.status === "success" && step.executed === true
    ).length;

    return (
        <section className="intel-plan" aria-label="Workflow execution timeline">
            <div className="intel-plan-heading">
                <div>
                    <span className="editorial-kicker">Execution timeline</span>
                    <h3>{response.plan?.objective ?? "Workflow actions"}</h3>
                </div>
                <span className="intel-plan-count">{completed}/{total} completed</span>
            </div>
            <progress className="intel-plan-progress" aria-label="Completed workflow actions" value={completed} max={Math.max(1, total)} />
            {response.status === "partial_failure" && (
                <p className="intel-plan-note">Previously completed actions were not rolled back. Review the failed step before starting a new workflow.</p>
            )}
            {response.status === "execution_uncertain" && (
                <p className="intel-plan-note">An action may have changed the database. Check investigation history before retrying.</p>
            )}
            <ol className="intel-step-list">
                {results.map((step, index) => {
                    const planned = steps.find((item) => item.step_id === step.step_id);
                    const success = step.status === "success" && step.executed === true;
                    return (
                        <li className={`intel-step ${step.status === "skipped" ? "is-skipped" : ""}`} key={step.step_id}>
                            <div className="intel-step-heading">
                                <span className="intel-step-number">{String(index + 1).padStart(2, "0")}</span>
                                <h4>{ACTION_LABELS[step.action] ?? step.action}</h4>
                                <span className={`intel-step-tag ${success ? "is-success" : step.status === "skipped" ? "is-neutral" : "is-warning"}`}>
                                    {success ? <CheckCircle2 size={14} /> : step.status !== "skipped" ? <AlertCircle size={14} /> : null}
                                    {STEP_STATUS[step.status] ?? step.status}
                                </span>
                            </div>
                            <p className="intel-plan-note">{step.message}</p>
                            {Object.keys(step.parameters ?? {}).length > 0 && (
                                <DetailGrid items={parameterItems(step.parameters)} />
                            )}
                            {Object.entries(planned?.bindings ?? {}).map(([target, binding]) => {
                                const value = step.parameters?.[target];
                                const sourceIndex = steps.findIndex((item) => item.step_id === binding.source_step);
                                return value == null ? null : (
                                    <p className="intel-step-binding" key={target}>
                                        Resolved {target.replaceAll("_", " ")}: {String(value)} from step {sourceIndex >= 0 ? String(sourceIndex + 1).padStart(2, "0") : binding.source_step}.
                                    </p>
                                );
                            })}
                            {success && <WorkflowResult response={step} />}
                            {typeof step.verified === "boolean" && (
                                <p className={`intel-step-verification ${step.verified ? "is-verified" : ""}`}>
                                    <ShieldCheck size={15} />
                                    {step.verified ? "Database state verified" : "Database state not verified"}
                                </p>
                            )}
                        </li>
                    );
                })}
            </ol>
        </section>
    );
}

export default function Intelligence({
    api,
    authFetch,
    onHistoryRefresh,
}) {
    const [message, setMessage] = useState("");
    const [response, setResponse] = useState(null);
    const [pending, setPending] = useState(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");

    const requestLock = useRef(false);
    const resultRef = useRef(null);

    useEffect(() => {
        if (response && !busy && resultRef.current) {
            const reduceMotion = window.matchMedia(
                "(prefers-reduced-motion: reduce)"
            ).matches;

            resultRef.current.scrollIntoView({
                behavior: reduceMotion ? "instant" : "smooth",
                block: "start",
            });
        }
    }, [response, busy]);

    async function postWorkflow(endpoint, payload) {
        const res = await authFetch(
            `${api}/api/intelligence/${endpoint}`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(payload),
            }
        );

        const data = await res.json();

        if (!res.ok) {
            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Unable to process the workflow."
            );
        }

        return data;
    }

    async function runWorkflow(event) {
        event.preventDefault();

        const instruction = message.trim();

        if (!instruction || requestLock.current || pending) {
            return;
        }

        requestLock.current = true;
        setBusy(true);
        setError("");
        setResponse(null);

        try {
            const data = await postWorkflow("request", {
                message: instruction,
            });

            const { confirmation_token, ...safeResponse } = data;

            if (data.status === "confirmation_required") {
                if (!isApprovalResponse(data, confirmation_token)) {
                    throw new Error(
                        "The confirmation response is invalid."
                    );
                }

                setPending({
                    token: confirmation_token,
                    expiresAt:
                        Date.now() + data.expires_in * 1000,
                });
            }

            setResponse(safeResponse);
        } catch (err) {
            setError(err.message);
        } finally {
            requestLock.current = false;
            setBusy(false);
        }
    }

    async function confirmWorkflow() {
        if (!pending || requestLock.current) return;

        if (Date.now() >= pending.expiresAt) {
            setPending(null);

            setResponse((previous) => ({
                ...previous,
                status: "denied",
                executed: false,
                message:
                    "Confirmation expired. Submit the instruction again.",
            }));

            return;
        }

        requestLock.current = true;
        setBusy(true);
        setError("");

        const token = pending.token;

        // Prevent accidental confirmation reuse in the UI.
        setPending(null);

        try {
            const data = await postWorkflow("confirm", {
                confirmation_token: token,
            });

            const { confirmation_token: ignoredToken, ...safeResponse } = data;
            // Confirm should never issue another token; do not display or retain one.
            if (ignoredToken !== undefined || data.status === "confirmation_required") {
                throw new Error("Unexpected confirmation response.");
            }
            setResponse(safeResponse);
        } catch {
            setResponse((previous) => ({
                ...previous,
                status: "execution_uncertain",
                executed: null,
                verified: false,
                audit_recorded: null,
                message:
                    "Unable to verify the execution outcome. Check investigation history before retrying.",
            }));
        } finally {
            try {
                await onHistoryRefresh?.();
            } catch {
                setError("Unable to refresh investigation history.");
            }

            requestLock.current = false;
            setBusy(false);
        }
    }

    function cancelWorkflow() {
        if (requestLock.current) return;

        setPending(null);

        setResponse((previous) => ({
            ...previous,
            status: "cancelled",
            executed: false,
            audit_recorded: null,
            message:
                "Confirmation discarded. No execution request was sent.",
        }));
    }

    return (
        <div className="page-transition intelligence-page">
            <div className="page-intro editorial-intro">
                <div>
                    <span className="editorial-kicker">
                        Intelligent operations
                    </span>

                    <h2>From instruction to insight.</h2>

                    <p className="subtitle">
                        Explore transactions, investigate risk and execute
                        authorized workflows using natural-language commands.
                    </p>
                </div>

                <span className="intel-security">
                    <ShieldCheck size={16} />
                    Permission-controlled workspace
                </span>
            </div>

            <div className="intel-workspace">
                <section className="intel-command-section">
                    <span className="editorial-kicker">
                        01 / Your instruction
                    </span>

                    <h3>What would you like to investigate?</h3>

                    <form
                        className="intel-command-form"
                        onSubmit={runWorkflow}
                    >
                        <label htmlFor="intel-message">
                            Enter an operational instruction
                        </label>

                        <textarea
                            id="intel-message"
                            value={message}
                            onChange={(event) =>
                                setMessage(event.target.value)
                            }
                            placeholder="e.g. Investigate transaction 20"
                            maxLength={500}
                            rows={4}
                            disabled={busy || Boolean(pending)}
                            required
                        />

                        <div className="intel-command-footer">
                            <small>{message.length}/500</small>

                            <button
                                type="submit"
                                className="btn-primary"
                                disabled={
                                    busy ||
                                    Boolean(pending) ||
                                    !message.trim()
                                }
                            >
                                {busy ? (
                                    <>
                                        <Loader2 size={16} className="spin" />
                                        Processing...
                                    </>
                                ) : (
                                    <>
                                        Run workflow
                                        <ArrowRight size={16} />
                                    </>
                                )}
                            </button>
                        </div>
                    </form>
                </section>

                <aside className="intel-suggestions">
                    <span className="editorial-kicker">
                        Suggested commands
                    </span>

                    {COMMANDS.map((command) => (
                        <button
                            type="button"
                            key={command.message}
                            className="intel-suggestion"
                            disabled={busy || Boolean(pending)}
                            onClick={() => setMessage(command.message)}
                        >
                            <span>
                                <strong>{command.title}</strong>
                                <small>{command.message}</small>
                            </span>

                            <ArrowUpRight size={16} />
                        </button>
                    ))}
                </aside>
            </div>

            {error && (
                <div
                    className="alert-banner alert-warning-neutral"
                    role="alert"
                >
                    <AlertCircle size={17} />
                    <span>{error}</span>
                </div>
            )}

            <section
                ref={resultRef}
                className="panel intel-result-section"
                aria-live="polite"
                aria-busy={busy}
            >
                <div className="panel-header">
                    <div>
                        <span className="editorial-kicker">
                            02 / Execution outcome
                        </span>

                        <h2>Workflow activity</h2>
                    </div>
                </div>

                {!response && !busy && (
                    <div className="intel-empty">
                        <FileSearch size={28} />

                        <h3>Awaiting your instruction</h3>

                        <p>
                            Workflow details and database results will
                            appear here.
                        </p>
                    </div>
                )}

                {busy && (
                    <div className="inline-loading">
                        <Loader2 size={20} className="spin" />
                        Processing workflow...
                    </div>
                )}

                {response && !busy && (
                    <div className="intel-response">
                        <div
                            className={`intel-outcome ${response.status}`}
                        >
                            {response.status === "success" ? (
                                <CheckCircle2 size={22} />
                            ) : response.status === "confirmation_required" ? (
                                <Clock size={22} />
                            ) : (
                                <AlertCircle size={22} />
                            )}

                            <div>
                                <h3>
                                    {STATUS_LABELS[response.status] ??
                                        response.status}
                                </h3>

                                <p>{response.message}</p>
                            </div>
                        </div>

                        {response.action && (
                            <DetailGrid
                                items={[
                                    [
                                        "Interpreted action",
                                        ACTION_LABELS[response.action] ??
                                        response.action,
                                    ],
                                    ...Object.entries(
                                        response.parameters ?? {}
                                    ).map(([key, value]) => [
                                        key.replaceAll("_", " "),
                                        String(value),
                                    ]),
                                ]}
                            />
                        )}

                        {response.kind === "workflow_plan" && (
                            Array.isArray(response.step_results) && response.step_results.length > 0
                                ? <ExecutionTimeline response={response} />
                                : <PlanPreview plan={response.plan} awaitingApproval={Boolean(pending)} />
                        )}

                        {pending && (
                            <div className="intel-confirmation">
                                <h3>{response.kind === "workflow_plan" ? "Approve complete workflow" : "Approve this operation"}</h3>

                                <p>
                                    {response.kind === "workflow_plan"
                                        ? "This approval authorizes every listed action, including database changes. Review the sequence, parameters and dependencies before confirming."
                                        : "This action modifies the investigation database. Review the interpreted action and parameters before confirming."}
                                </p>

                                <small>
                                    Confirmation is valid for up to 5 minutes.
                                </small>

                                <div className="intel-confirm-actions">
                                    <button
                                        type="button"
                                        className="btn-primary"
                                        onClick={confirmWorkflow}
                                        disabled={busy}
                                    >
                                        <ShieldCheck size={16} />
                                        {response.kind === "workflow_plan" ? "Approve & execute workflow" : "Confirm execution"}
                                    </button>

                                    <button
                                        type="button"
                                        className="btn-secondary"
                                        onClick={cancelWorkflow}
                                        disabled={busy}
                                    >
                                        Cancel
                                    </button>
                                </div>
                            </div>
                        )}

                        {response.kind !== "workflow_plan" && <WorkflowResult response={response} />}

                        {(response.step_audit_recorded === false || response.audit_recorded === false) && (
                            <div className="alert-banner alert-warning-neutral" role="alert">
                                <AlertCircle size={17} />
                                <span>Audit recording is incomplete. Review the action history before retrying.{response.audit_failed_step ? ` Affected step: ${response.audit_failed_step}.` : ""}</span>
                            </div>
                        )}

                        <div className="intel-execution-meta">
                            <div>
                                <span>Execution</span>

                                <strong>
                                    {response.status === "partial_failure"
                                        ? "Partially completed"
                                        : response.executed === true
                                            ? "Completed"
                                            : response.executed === false
                                                ? "Not executed"
                                                : "Unknown"}
                                </strong>
                            </div>

                            <div>
                                <span>Result verification</span>

                                <strong>
                                    {response.verified === true
                                        ? "Verified"
                                        : response.verified === false
                                            ? "Not verified"
                                            : "Not reported"}
                                </strong>
                            </div>

                            <div>
                                <span>Audit recording</span>

                                <strong>
                                    {response.audit_recorded === true
                                        ? "Recorded"
                                        : response.audit_recorded === false
                                            ? "Recording failed"
                                            : "Not reported"}
                                </strong>
                            </div>
                        </div>

                        {typeof response.step_audit_recorded === "boolean" && (
                            <p className="intel-step-verification">
                                <ShieldCheck size={15} />
                                {response.step_audit_recorded ? "Individual step audit events recorded" : "Individual step audit records incomplete"}
                            </p>
                        )}

                        {response.workflow_id && (
                            <p className="intel-workflow-reference">
                                Workflow reference: {response.workflow_id}
                            </p>
                        )}
                    </div>
                )}
            </section>

            <footer className="intel-footer">
                <ShieldCheck size={15} />
                Validated actions · Human approval · Auditable execution
            </footer>
        </div>
    );
}

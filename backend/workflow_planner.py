
import re

from backend.intent_engine import (
    ID_REF,
    normalize,
    SUPPORTED_ACTIONS,
    WRITE_ACTIONS,
)


def make_step(
    step_id,
    action,
    parameters=None,
    depends_on=None,
    bindings=None,
):

    if action not in SUPPORTED_ACTIONS:
        raise ValueError("Unsupported workflow action")

    return {
        "step_id": step_id,
        "action": action,
        "parameters": parameters or {},
        "depends_on": depends_on or [],
        "bindings": bindings or {},
        "requires_confirmation": action in WRITE_ACTIONS,
    }


def make_plan(objective, steps):

    if not steps:
        raise ValueError("Workflow must contain actions")

    return {
        "status": "ready",
        "kind": "workflow_plan",
        "objective": objective,
        "steps": steps,
        "step_count": len(steps),
        "requires_confirmation": any(
            step["requires_confirmation"]
            for step in steps
        ),
    }


# Workflow 1:
# Retrieve transaction details and investigate its risk.

def plan_inspect_and_investigate(transaction_id):

    return make_plan(
        objective="Inspect and investigate transaction",
        steps=[
            make_step(
                step_id="inspect",
                action="GET_TRANSACTION",
                parameters={
                    "transaction_id": transaction_id,
                },
            ),
            make_step(
                step_id="investigate",
                action="INVESTIGATE_TRANSACTION",
                parameters={
                    "transaction_id": transaction_id,
                },
                depends_on=["inspect"],
            ),
        ],
    )


# Workflow 2:
# Investigate a transaction and escalate the resulting case.

def plan_investigate_and_escalate(
    transaction_id,
    include_details=False,
):

    steps = []

    if include_details:

        steps.append(
            make_step(
                step_id="inspect",
                action="GET_TRANSACTION",
                parameters={
                    "transaction_id": transaction_id,
                },
            )
        )

    steps.append(
        make_step(
            step_id="investigate",
            action="INVESTIGATE_TRANSACTION",
            parameters={
                "transaction_id": transaction_id,
            },
            depends_on=(
                ["inspect"] if include_details else []
            ),
        )
    )

    steps.append(
        make_step(
            step_id="escalate",
            action="UPDATE_INVESTIGATION_STATUS",
            parameters={
                "status": "Escalated",
            },
            depends_on=["investigate"],
            bindings={
                "investigation_id": {
                    "source_step": "investigate",
                    "result_field": "investigation_id",
                },
            },
        )
    )

    return make_plan(
        objective="Investigate transaction and escalate case",
        steps=steps,
    )


# Workflow 3:
# Retrieve financial overview and investigation history.

def plan_workspace_summary():

    return make_plan(
        objective="Review financial and investigation activity",
        steps=[
            make_step(
                step_id="dashboard",
                action="GET_DASHBOARD",
            ),
            make_step(
                step_id="history",
                action="GET_INVESTIGATION_HISTORY",
                parameters={
                    "limit": 10,
                    "offset": 0,
                },
            ),
        ],
    )


# Main goal-based workflow planner.

def plan_workflow(message: str):

    if not isinstance(message, str):
        return None

    if not message.strip() or len(message) > 500:
        return None

    text = normalize(message)

    # 1. Inspect, investigate and escalate.

    match = re.fullmatch(
        rf"(?:inspect|show details of) "
        rf"transaction {ID_REF},? "
        r"(?:investigate|analyze|analyse) "
        r"its risk,? and escalate "
        r"(?:the )?case",
        text,
    )

    if match:

        return plan_investigate_and_escalate(
            transaction_id=int(match.group(1)),
            include_details=True,
        )

    # 2. Investigate and escalate.

    match = re.fullmatch(
        rf"investigate transaction {ID_REF} "
        r"and escalate "
        r"(?:the case|it|the investigation)",
        text,
    )

    if match:

        return plan_investigate_and_escalate(
            transaction_id=int(match.group(1)),
        )

    # 3. Inspect and investigate.

    match = re.fullmatch(
        rf"(?:inspect|show details of|fetch details of) "
        rf"transaction {ID_REF} "
        r"and (?:investigate|analyze|analyse) "
        r"(?:it|its risk)",
        text,
    )

    if match:

        return plan_inspect_and_investigate(
            transaction_id=int(match.group(1)),
        )

    # 4. Investigate and show details.

    match = re.fullmatch(
        rf"investigate transaction {ID_REF} "
        r"and show (?:me )?its details",
        text,
    )

    if match:

        return plan_inspect_and_investigate(
            transaction_id=int(match.group(1)),
        )

    # 5. Combined workspace overview.

    if re.fullmatch(
        r"(?:show|give|get) (?:me )?"
        r"(?:a |the )?"
        r"(?:dashboard|financial overview) "
        r"and (?:recent |previous )?"
        r"investigations",
        text,
    ):

        return plan_workspace_summary()

    # No supported compound objective.
    # Existing single-action parser will handle it.

    return None


import re

from backend.action_validator import validate_action
from backend.intent_engine import (
    SUPPORTED_ACTIONS,
    WRITE_ACTIONS,
)


MAX_WORKFLOW_STEPS = 8


def reject(message, step_id=None):

    return {
        "valid": False,
        "step_id": step_id,
        "message": message,
    }


def validate_workflow(plan: dict, current_user: dict) -> dict:

    # 1. Validate workflow structure

    if not isinstance(plan, dict):
        return reject("Invalid workflow structure.")

    if plan.get("kind") != "workflow_plan":
        return reject("Invalid workflow type.")

    if plan.get("status") != "ready":
        return reject("Workflow is not ready.")

    objective = plan.get("objective")
    steps = plan.get("steps")

    if (
        not isinstance(objective, str)
        or not objective.strip()
        or len(objective) > 500
    ):
        return reject("Invalid workflow objective.")

    if (
        not isinstance(steps, list)
        or not 1 <= len(steps) <= MAX_WORKFLOW_STEPS
    ):
        return reject("Invalid number of workflow steps.")

    if plan.get("step_count") != len(steps):
        return reject("Workflow step count mismatch.")

    # 2. Validate authenticated identity

    if not isinstance(current_user, dict):
        return reject("Authentication required.")

    if not isinstance(current_user.get("role"), str):
        return reject("Invalid user role.")

    validated_steps = []
    previous_steps = {}

    # 3. Validate each workflow step

    for step in steps:

        if not isinstance(step, dict):
            return reject("Invalid workflow step.")

        step_id = step.get("step_id")
        action = step.get("action")
        parameters = step.get("parameters")
        depends_on = step.get("depends_on")
        bindings = step.get("bindings")

        # Validate step identity

        if (
            not isinstance(step_id, str)
            or not re.fullmatch(
                r"[a-z][a-z0-9_]{0,39}",
                step_id
            )
        ):
            return reject("Invalid step identifier.")

        if step_id in previous_steps:
            return reject(
                "Duplicate workflow step.",
                step_id
            )

        # Validate allowlisted action

        if (
            not isinstance(action, str)
            or action not in SUPPORTED_ACTIONS
        ):
            return reject(
                "Unsupported workflow action.",
                step_id
            )

        if not isinstance(parameters, dict):
            return reject(
                "Invalid step parameters.",
                step_id
            )

        if not isinstance(depends_on, list):
            return reject(
                "Invalid step dependencies.",
                step_id
            )

        if not isinstance(bindings, dict):
            return reject(
                "Invalid parameter bindings.",
                step_id
            )

        # 4. Validate dependency order

        if any(
            not isinstance(dependency, str)
            for dependency in depends_on
        ):
            return reject(
                "Invalid dependency identifier.",
                step_id
            )

        if len(depends_on) != len(set(depends_on)):
            return reject(
                "Duplicate step dependencies.",
                step_id
            )

        for dependency in depends_on:

            if dependency not in previous_steps:
                return reject(
                    "Dependency must reference an earlier step.",
                    step_id
                )

        # 5. Validate dynamic parameter bindings

        validation_parameters = dict(parameters)
        validated_bindings = {}

        for target_field, binding in bindings.items():

            if target_field in parameters:
                return reject(
                    "Parameter cannot be both static and dynamic.",
                    step_id
                )

            if not isinstance(binding, dict):
                return reject(
                    "Invalid binding structure.",
                    step_id
                )

            if set(binding) != {
                "source_step",
                "result_field",
            }:
                return reject(
                    "Unexpected binding fields.",
                    step_id
                )

            source_step = binding["source_step"]
            result_field = binding["result_field"]

            if (
                not isinstance(source_step, str)
                or source_step not in previous_steps
                or source_step not in depends_on
            ):
                return reject(
                    "Invalid binding source dependency.",
                    step_id
                )

            source_action = previous_steps[source_step]["action"]

            # Only explicitly supported dynamic binding:
            #
            # INVESTIGATE_TRANSACTION.investigation_id
            # -> UPDATE_INVESTIGATION_STATUS.investigation_id

            allowed_binding = (
                action == "UPDATE_INVESTIGATION_STATUS"
                and target_field == "investigation_id"
                and source_action == "INVESTIGATE_TRANSACTION"
                and result_field == "investigation_id"
            )

            if not allowed_binding:
                return reject(
                    "Unsupported dynamic parameter binding.",
                    step_id
                )

            # Placeholder used ONLY for pre-execution
            # parameter and permission validation.
            # Never passed to an execution handler.

            validation_parameters[target_field] = 1

            validated_bindings[target_field] = {
                "source_step": source_step,
                "result_field": result_field,
            }

        # 6. Reuse existing action and role validator

        intent = {
            "status": "ready",
            "action": action,
            "parameters": validation_parameters,
        }

        validation = validate_action(
            intent,
            current_user
        )

        if not validation["valid"]:
            return reject(
                validation["message"],
                step_id
            )

        # 7. Remove temporary binding placeholders

        clean_parameters = {
            key: value
            for key, value in validation["parameters"].items()
            if key not in validated_bindings
        }

        # Derive approval requirements from the action,
        # never trust a supplied confirmation flag.

        requires_confirmation = action in WRITE_ACTIONS

        validated_step = {
            "step_id": step_id,
            "action": action,
            "parameters": clean_parameters,
            "depends_on": list(depends_on),
            "bindings": validated_bindings,
            "requires_confirmation": requires_confirmation,
        }

        validated_steps.append(validated_step)
        previous_steps[step_id] = validated_step

    # 8. Build the validated workflow

    requires_confirmation = any(
        step["requires_confirmation"]
        for step in validated_steps
    )

    validated_plan = {
        "status": "ready",
        "kind": "workflow_plan",
        "objective": objective,
        "steps": validated_steps,
        "step_count": len(validated_steps),
        "requires_confirmation": requires_confirmation,
    }

    return {
        "valid": True,
        "plan": validated_plan,
        "requires_confirmation": requires_confirmation,
        "message": "Workflow successfully validated.",
    }

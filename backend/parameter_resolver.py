
from backend.action_validator import (
    validate_action,
    is_positive_integer,
)


def reject(message):
    return {
        "valid": False,
        "message": message,
    }


def resolve_step_parameters(
    step: dict,
    completed_steps: dict,
    current_user: dict,
) -> dict:

    # 1. Validate basic structure

    if not isinstance(step, dict):
        return reject("Invalid workflow step.")

    if not isinstance(completed_steps, dict):
        return reject("Invalid execution context.")

    action = step.get("action")
    parameters = step.get("parameters")
    dependencies = step.get("depends_on")
    bindings = step.get("bindings")

    if not isinstance(parameters, dict):
        return reject("Invalid step parameters.")

    if not isinstance(dependencies, list):
        return reject("Invalid step dependencies.")

    if not isinstance(bindings, dict):
        return reject("Invalid parameter bindings.")

    resolved_parameters = dict(parameters)

    # 2. Ensure all dependencies completed successfully

    for dependency in dependencies:

        if not isinstance(dependency, str):
            return reject("Invalid dependency identifier.")

        previous = completed_steps.get(dependency)

        if not isinstance(previous, dict):
            return reject(
                f"Required step '{dependency}' "
                "has not completed."
            )

        if (
            previous.get("status") != "success"
            or previous.get("executed") is not True
        ):
            return reject(
                f"Required step '{dependency}' "
                "did not execute successfully."
            )

        if previous.get("action") in {
            "INVESTIGATE_TRANSACTION",
            "UPDATE_INVESTIGATION_STATUS",
        }:
            if previous.get("verified") is not True:
                return reject(
                    f"Required step '{dependency}' "
                    "has not been verified."
                )

    # 3. Resolve allowlisted dynamic parameters

    for target_field, binding in bindings.items():

        if target_field in resolved_parameters:
            return reject(
                "Static and dynamic parameter conflict."
            )

        if not isinstance(binding, dict):
            return reject("Invalid binding.")

        source_step = binding.get("source_step")
        result_field = binding.get("result_field")

        if (
            not isinstance(source_step, str)
            or source_step not in dependencies
        ):
            return reject("Invalid binding dependency.")

        source = completed_steps.get(source_step)

        if not isinstance(source, dict):
            return reject("Binding source is unavailable.")

        # Only explicitly supported runtime binding

        allowed_binding = (
            action == "UPDATE_INVESTIGATION_STATUS"
            and target_field == "investigation_id"
            and source.get("action") == "INVESTIGATE_TRANSACTION"
            and result_field == "investigation_id"
        )

        if not allowed_binding:
            return reject("Unsupported runtime binding.")

        # The source write must have verified success

        if (
            source.get("status") != "success"
            or source.get("executed") is not True
            or source.get("verified") is not True
        ):
            return reject(
                "Binding source has not been verified."
            )

        result = source.get("result")

        if not isinstance(result, dict):
            return reject("Binding result is unavailable.")

        value = result.get(result_field)

        if not is_positive_integer(value):
            return reject(
                "Invalid investigation ID returned "
                "by the previous step."
            )

        resolved_parameters[target_field] = value

    # 4. Reconstruct executable intent

    intent = {
        "status": "ready",
        "action": action,
        "parameters": resolved_parameters,
    }

    # 5. Revalidate actual runtime parameters and permissions

    validation = validate_action(
        intent,
        current_user
    )

    if not validation["valid"]:
        return reject(validation["message"])

    # 6. Return validated executable intent

    return {
        "valid": True,
        "intent": {
            "status": "ready",
            "action": validation["action"],
            "parameters": validation["parameters"],
            "requires_confirmation":
                validation["requires_confirmation"],
        },
        "message": "Runtime parameters successfully resolved.",
    }

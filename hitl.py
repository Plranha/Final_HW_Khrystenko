from langgraph.types import interrupt
from pydantic import ValidationError

from tools_legacy import BookHotelInput
from guardrails import safe_data


def approve_booking(call, executor, agent_name, rate_check):
    # Аргументи в checkpoint; до рішення оператора MCP-дія не виконується.
    try:
        params = executor.validate(agent_name, call["name"], call["args"])
    except (ValueError, PermissionError, ValidationError) as exc:
        return {"status": "error", "executed": False, "name": call["name"],
                "agent_name": agent_name, "args": safe_data(call["args"]), "error": safe_data(str(exc))}
    decision = interrupt({"message": "Підтвердіть демонстраційне бронювання",
                          "tool": call["name"], "args": safe_data(params),
                          "agent_name": agent_name, "options": ["approve", "reject", "edit"]})
    action = decision.get("action") if isinstance(decision, dict) else None
    if action == "reject" or action not in {"approve", "edit"}:
        return {"status": "rejected", "executed": False, "name": call["name"],
                "agent_name": agent_name, "args": safe_data(params),
                "decision": "reject", "data": "Бронювання не виконано."}
    if action == "edit":
        try:
            changes = decision.get("args")
            if not isinstance(changes, dict) or not changes:
                raise ValueError("Потрібні змінені параметри")
            params = BookHotelInput.model_validate({**params, **changes}).model_dump()
        except (ValueError, ValidationError) as exc:
            return {"status": "error", "executed": False, "name": call["name"],
                    "agent_name": agent_name, "args": safe_data(params), "error": safe_data(str(exc))}
    allowed, reason = rate_check()
    if not allowed:
        return {"status": "blocked", "executed": False, "name": call["name"],
                "agent_name": agent_name, "args": safe_data(params), "error": reason}
    result = executor.execute(agent_name, call["name"], params, approved=True)
    return {**result, "decision": action}

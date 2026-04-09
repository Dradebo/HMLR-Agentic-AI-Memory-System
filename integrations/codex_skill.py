"""
Sample Codex CLI skill that injects HMLR context before each request and
reports the assistant response back to HMLR afterward.

This is a template – adjust the hook signatures to match the Codex CLI API.
"""

from typing import Dict, Any
try:
    from integrations.hmlr_socket_client import HMLRSocketClient
except ImportError:
    # Allow running when files are copied outside the repo
    from hmlr_socket_client import HMLRSocketClient


client = HMLRSocketClient()
_last_turn_id: Dict[str, str] = {}


def hook_before(request: Dict[str, Any]) -> Dict[str, Any]:
    """
    request: {
        "session_id": "...",
        "prompt": "user text",
        ...
    }
    """
    session_id = request.get("session_id", "default")
    user_text = request.get("prompt", "")

    context = client.hydrate(user_text)
    _last_turn_id[session_id] = context["turn_id"]

    prompt_prefix = context["prompt"]
    request["prompt"] = f"{prompt_prefix}\n\n=== USER MESSAGE ===\n{user_text}"
    request.setdefault("metadata", {})["hmlr_block_id"] = context["block_id"]
    return request


def hook_after(response: Dict[str, Any]) -> Dict[str, Any]:
    """
    response: {
        "session_id": "...",
        "output": "assistant text",
        ...
    }
    """
    session_id = response.get("session_id", "default")
    turn_id = _last_turn_id.get(session_id)
    if not turn_id:
        return response

    assistant_text = response.get("output", "")
    client.complete(turn_id, assistant_text)
    _last_turn_id.pop(session_id, None)
    return response

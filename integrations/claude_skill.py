"""
Sample Claude Code CLI skill for using HMLR socket context.
Structure mirrors the Codex example but uses Claude's hook naming.
"""

from typing import Dict, Any
try:
    from integrations.hmlr_socket_client import HMLRSocketClient
except ImportError:
    from hmlr_socket_client import HMLRSocketClient


client = HMLRSocketClient()
_pending_turns: Dict[str, str] = {}


def before_request(event: Dict[str, Any]) -> Dict[str, Any]:
    session_id = event.get("conversation_id", "default")
    user_text = event.get("prompt", "")

    context = client.hydrate(user_text)
    _pending_turns[session_id] = context["turn_id"]

    prompt_prefix = context["prompt"]
    event["prompt"] = f"{prompt_prefix}\n\n=== USER MESSAGE ===\n{user_text}"
    event.setdefault("metadata", {})["hmlr_block_id"] = context["block_id"]
    return event


def after_response(event: Dict[str, Any]) -> Dict[str, Any]:
    session_id = event.get("conversation_id", "default")
    turn_id = _pending_turns.get(session_id)
    if not turn_id:
        return event

    assistant_text = event.get("completion", "")
    client.complete(turn_id, assistant_text)
    _pending_turns.pop(session_id, None)
    return event

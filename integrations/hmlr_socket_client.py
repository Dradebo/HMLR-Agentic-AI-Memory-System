import json
import os
import socket
from typing import Optional, Dict, Any


class HMLRSocketClient:
    """Simple synchronous client for communicating with the HMLR socket server."""

    def __init__(self, socket_path: Optional[str] = None, token: Optional[str] = None):
        self.socket_path = socket_path or os.getenv("HMLR_SOCKET", "/tmp/hmlr.sock")
        self.token = token or os.getenv("HMLR_SECRET")

    def _send(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        payload = dict(payload)
        if self.token:
            payload["token"] = self.token

        if not os.path.exists(self.socket_path):
            raise RuntimeError(f"HMLR socket not found at {self.socket_path}")

        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.connect(self.socket_path)
            client.sendall((json.dumps(payload) + "\n").encode())
            buffer = b""
            while not buffer.endswith(b"\n"):
                chunk = client.recv(4096)
                if not chunk:
                    break
                buffer += chunk
        if not buffer:
            raise RuntimeError("No response from HMLR socket")
        response = json.loads(buffer.decode().strip())
        if response.get("status") != "ok":
            message = response.get("message", "unknown_error")
            raise RuntimeError(f"HMLR socket error: {message}")
        return response.get("data", {})

    def hydrate(self, user_message: str) -> Dict[str, Any]:
        return self._send({"cmd": "hydrate", "user_message": user_message})

    def complete(self, turn_id: str, response_text: str, metadata: Optional[dict] = None) -> Dict[str, Any]:
        payload = {"cmd": "complete", "turn_id": turn_id, "response_text": response_text}
        if metadata:
            payload["metadata"] = metadata
        return self._send(payload)

    def process(self, user_message: str) -> Dict[str, Any]:
        return self._send({"cmd": "process", "user_message": user_message})

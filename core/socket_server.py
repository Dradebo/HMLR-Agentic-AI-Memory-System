import asyncio
import json
import os
from typing import Optional, Dict, Any


class HMLRSocketServer:
    """
    Lightweight Unix-socket server that exposes ConversationEngine context
    preparation and completion APIs for external clients (Codex CLI, Claude CLI, etc.).
    Messages are JSON objects delimited by newlines.
    """

    def __init__(self, engine, socket_path: str = "/tmp/hmlr.sock", auth_token: Optional[str] = None):
        self.engine = engine
        self.socket_path = socket_path
        self.auth_token = auth_token
        self.server = None

    async def start(self):
        """Start the asyncio socket server."""
        if os.path.exists(self.socket_path):
            os.remove(self.socket_path)
        self.server = await asyncio.start_unix_server(self._handle_client, path=self.socket_path)
        print(f"🔌 HMLR socket server listening on {self.socket_path}")

    async def stop(self):
        """Stop the server and clean up the socket."""
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        if os.path.exists(self.socket_path):
            os.remove(self.socket_path)
        print("🛑 HMLR socket server stopped")

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        peer = writer.get_extra_info("peername")
        try:
            while True:
                raw = await reader.readline()
                if not raw:
                    break
                try:
                    payload = json.loads(raw.decode().strip())
                except json.JSONDecodeError:
                    await self._send(writer, {"status": "error", "message": "invalid_json"})
                    continue

                if self.auth_token and payload.get("token") != self.auth_token:
                    await self._send(writer, {"status": "error", "message": "unauthorized"})
                    continue

                response = await self._dispatch(payload)
                await self._send(writer, response)

        except Exception as exc:
            await self._send(writer, {"status": "error", "message": str(exc)})
        finally:
            writer.close()
            await writer.wait_closed()
            print(f"🔌 Client {peer} disconnected")

    async def _dispatch(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        cmd = payload.get("cmd")
        if cmd == "ping":
            return {"status": "ok"}
        if cmd == "hydrate":
            user_message = payload.get("user_message", "")
            if not user_message:
                return {"status": "error", "message": "user_message_required"}
            context = await self.engine.prepare_context_for_external_llm(user_message)
            return {"status": "ok", "data": context}
        if cmd == "complete":
            turn_id = payload.get("turn_id")
            response_text = payload.get("response_text")
            metadata_json = payload.get("metadata")
            if not turn_id or response_text is None:
                return {"status": "error", "message": "turn_id_and_response_required"}
            result = await self.engine.complete_external_turn(turn_id, response_text, metadata_json)
            return {"status": "ok", "data": {"response_text": result.response_text}}
        if cmd == "process":
            user_message = payload.get("user_message", "")
            if not user_message:
                return {"status": "error", "message": "user_message_required"}
            result = await self.engine.process_user_message(user_message)
            return {
                "status": "ok",
                "data": {
                    "response_text": result.response_text,
                    "status": result.status.value if hasattr(result.status, "value") else str(result.status)
                }
            }
        return {"status": "error", "message": f"unknown_cmd:{cmd}"}

    async def _send(self, writer: asyncio.StreamWriter, payload: Dict[str, Any]):
        writer.write((json.dumps(payload) + "\n").encode())
        await writer.drain()

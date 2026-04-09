#!/usr/bin/env python3
"""
Quick sanity check for the HMLR socket server.
Pings the socket, hydrates a sample query, and completes the turn with a dummy response.
"""

import argparse
import json
import os
import socket

DEFAULT_SOCKET = os.getenv("HMLR_SOCKET", "/tmp/hmlr.sock")
DEFAULT_SECRET = os.getenv("HMLR_SECRET")


def send(sock_path, payload):
    if not os.path.exists(sock_path):
        raise RuntimeError(f"Socket path {sock_path} does not exist. Is the server running?")

    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.connect(sock_path)
        client.sendall((json.dumps(payload) + "\n").encode())
        buffer = b""
        while not buffer.endswith(b"\n"):
            chunk = client.recv(4096)
            if not chunk:
                break
            buffer += chunk
    if not buffer:
        raise RuntimeError("No response from socket server")
    return json.loads(buffer.decode().strip())


def main():
    parser = argparse.ArgumentParser(description="Sanity check HMLR socket mode")
    parser.add_argument("--socket", default=DEFAULT_SOCKET, help="Socket path")
    parser.add_argument("--secret", default=DEFAULT_SECRET, help="Shared secret token")
    parser.add_argument("--message", default="hello from sanity check", help="User message to hydrate")
    args = parser.parse_args()

    token = args.secret
    def with_token(cmd):
        if token:
            cmd["token"] = token
        return cmd

    print(f"🔍 Pinging {args.socket} ...")
    resp = send(args.socket, with_token({"cmd": "ping"}))
    print(f"Ping response: {resp}")

    print("💧 Hydrating sample message...")
    resp = send(args.socket, with_token({"cmd": "hydrate", "user_message": args.message}))
    if resp.get("status") != "ok":
        raise RuntimeError(f"Hydrate failed: {resp}")
    data = resp["data"]
    turn_id = data["turn_id"]
    print(f"Received turn_id={turn_id}, block_id={data['block_id']}")

    print("🧪 Completing turn with dummy response...")
    resp = send(args.socket, with_token({"cmd": "complete", "turn_id": turn_id, "response_text": "[HMLR sanity check response]"}))
    print(f"Complete response: {resp}")
    print("✅ Socket sanity check finished successfully.")


if __name__ == "__main__":
    main()

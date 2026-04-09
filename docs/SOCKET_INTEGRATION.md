# HMLR Socket + CLI Skill Integration

HMLR can run as a local memory service that other CLIs (Codex, Claude Code, etc.) call before and after interacting with their LLM providers. This avoids huge prompts while preserving Bridge Blocks, facts, and user profiles.

## 1. Start HMLR Socket Server

```bash
python main.py --socket /tmp/hmlr.sock --socket-auth SUPER_SECRET
```

Options:
- `--socket PATH` – Path to the Unix socket (default `/tmp/hmlr.sock`).
- `--socket-auth TOKEN` – Optional shared secret required by clients.
- `--socket-only` – Run headless (no interactive CLI).

## 2. Configure `.env`

Use `python tools/hmlr_gui.py` or edit `.env` manually:

```
OPENAI_API_KEY=sk-or-...
OPENAI_BASE_URL=https://openrouter.ai/api/v1
HMLR_MODEL_NAME=meta-llama/llama-3.3-70b-instruct:free
HMLR_SOCKET=/tmp/hmlr.sock
HMLR_SECRET=SUPER_SECRET
```

## 3. Codex CLI Skill

1. Copy `integrations/codex_skill.py` and `integrations/hmlr_socket_client.py` into the Codex CLI skills folder (e.g., `~/.codex/skills/hmlr/`).
2. Register the skill in the CLI config:

```yaml
- name: hmlr-memory
  entry: ~/.codex/skills/hmlr/codex_skill.py
  hooks:
    before_request: hook_before
    after_response: hook_after
  env:
    HMLR_SOCKET: /tmp/hmlr.sock
    HMLR_SECRET: SUPER_SECRET
```

On every request the skill:
1. Calls `hydrate` with the user's prompt to receive a curated Bridge Block context + `turn_id`.
2. Prepends that context to the prompt before calling Anthropic/OpenAI.
3. After the model replies, calls `complete` with `turn_id` and the assistant text so HMLR can append the turn and update metadata.

## 4. Claude Code CLI Skill

1. Copy `integrations/claude_skill.py` into Claude's skills folder.
2. Register it with Claude's plugin manifest, pointing to `before_request` and `after_response`.
3. Set `HMLR_SOCKET`/`HMLR_SECRET` in Claude's environment or manifest.

## 5. Socket Protocol

- `cmd: "hydrate", "user_message": "..."` → returns `{turn_id, block_id, prompt, ...}`.
- `cmd: "complete", "turn_id": "...", "response_text": "..."}` → finalizes the turn and saves the response.
- `cmd: "process", "user_message": "..."}` → optional full pipeline (HMLR handles generation).
- `cmd: "ping"` → health check.

All payloads are JSON, newline-delimited.

## 6. Troubleshooting

- **Permission denied**: ensure the socket path is writable for the CLI user.
- **Unauthorized**: set `HMLR_SECRET` in both `.env` and the CLI skill.
- **No such file**: socket server not running – start `python main.py --socket ...`.
- **Context not updating**: confirm `complete` is being called after each response (check server logs).

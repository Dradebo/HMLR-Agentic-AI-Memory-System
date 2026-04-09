import os
import subprocess
import sys
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / ".env"

FIELDS = [
    ("OpenAI/OpenRouter API Key", "OPENAI_API_KEY"),
    ("Base URL", "OPENAI_BASE_URL"),
    ("Default Model", "HMLR_MODEL_NAME"),
    ("Governor Model", "HMLR_GOVERNOR_MODEL"),
    ("Scribe Model", "HMLR_SCRIBE_MODEL"),
    ("Fact Scrubber Model", "HMLR_FACT_SCRUBBER_MODEL"),
    ("Metadata Model", "HMLR_METADATA_MODEL"),
    ("Gardener Model", "HMLR_GARDENER_MODEL"),
    ("Socket Path", "HMLR_SOCKET"),
    ("Socket Secret", "HMLR_SECRET"),
]


def load_env():
    data = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            if not line.strip() or line.strip().startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            data[key.strip()] = value.strip()
    return data


def save_env(entries):
    current = load_env()
    for key, var in entries.items():
        value = var.get().strip()
        if value:
            current[key] = value

    # Preserve existing non-managed lines
        else:
            current.pop(key, None)

    lines = []
    for key, value in current.items():
        lines.append(f"{key}={value}")
    ENV_PATH.write_text("\n".join(lines) + "\n")


def start_socket(entries):
    socket_path = entries["HMLR_SOCKET"].get().strip()
    secret = entries["HMLR_SECRET"].get().strip()
    if not socket_path:
        messagebox.showerror("Missing socket path", "Set a socket path before starting the service.")
        return
    cmd = [sys.executable, str(ROOT / "main.py"), "--socket", socket_path]
    if secret:
        cmd += ["--socket-auth", secret]
    subprocess.Popen(cmd)
    messagebox.showinfo("Socket Service", "Started HMLR socket server (check terminal for logs).")


def main():
    env_values = load_env()
    window = tk.Tk()
    window.title("HMLR Configuration")
    entries = {}

    for idx, (label, key) in enumerate(FIELDS):
        tk.Label(window, text=label).grid(row=idx, column=0, sticky="w", padx=6, pady=3)
        var = tk.StringVar(value=env_values.get(key, ""))
        tk.Entry(window, textvariable=var, width=60).grid(row=idx, column=1, padx=6, pady=3)
        entries[key] = var

    tk.Button(window, text="Save .env", command=lambda: (save_env(entries), messagebox.showinfo("Saved", "Configuration saved."))).grid(
        row=len(FIELDS), column=0, pady=10, padx=6, sticky="ew"
    )
    tk.Button(window, text="Start Socket Service", command=lambda: start_socket(entries)).grid(
        row=len(FIELDS), column=1, pady=10, padx=6, sticky="ew"
    )

    window.mainloop()


if __name__ == "__main__":
    main()

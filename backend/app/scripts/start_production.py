"""Production startup entrypoint for Docker/Render deployments.

Runs database migrations and idempotent seeding without a shell, then replaces
the current process with Uvicorn bound to 0.0.0.0:$PORT (default 8000).
"""

from __future__ import annotations

import os
import subprocess
import sys


def _resolve_port() -> str:
    raw = os.environ.get("PORT", "8000").strip() or "8000"
    try:
        port_num = int(raw)
    except ValueError as exc:
        raise SystemExit(f"Invalid PORT value: {raw!r}") from exc
    if not (1 <= port_num <= 65535):
        raise SystemExit(f"PORT must be between 1 and 65535, got {port_num}")
    return str(port_num)


def _run_step(label: str, args: list[str]) -> None:
    print(f"[startup] Running {label}...", flush=True)
    try:
        subprocess.run(args, check=True)
    except subprocess.CalledProcessError as exc:
        print(
            f"[startup] ERROR: {label} failed with exit code {exc.returncode}; aborting startup.",
            file=sys.stderr,
            flush=True,
        )
        raise SystemExit(exc.returncode or 1) from exc
    print(f"[startup] {label} completed.", flush=True)


def main() -> None:
    _run_step("alembic upgrade head", [sys.executable, "-m", "alembic", "upgrade", "head"])
    _run_step("seed_on_boot", [sys.executable, "-m", "app.scripts.seed_on_boot"])

    port = _resolve_port()
    uvicorn_argv = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "0.0.0.0",
        "--port",
        port,
    ]
    print(f"[startup] Execing Uvicorn on 0.0.0.0:{port}", flush=True)
    sys.stdout.flush()
    sys.stderr.flush()
    os.execv(sys.executable, uvicorn_argv)


if __name__ == "__main__":
    main()

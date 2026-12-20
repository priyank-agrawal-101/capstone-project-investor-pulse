"""Start the local app; credentials are generated into the ignored .env file."""
import argparse
import os
from pathlib import Path
import secrets
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def environment():
    path = ROOT / ".env"
    if not path.exists():
        values = {
            "INVESTORPULSE_PROXY_TOKEN": secrets.token_urlsafe(32),
            "INVESTORPULSE_SESSION_SECRET": secrets.token_urlsafe(32),
            "INVESTORPULSE_REVIEWER_USERNAME": "reviewer",
            "INVESTORPULSE_REVIEWER_PASSWORD": secrets.token_urlsafe(18),
            "INVESTORPULSE_BACKEND_URL": "http://127.0.0.1:8020",
        }
        path.write_text("\n".join(f"{key}={value}" for key, value in values.items()) + "\n")
        path.chmod(0o600)
    env = os.environ.copy()
    for line in path.read_text().splitlines():
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            key, value = key.strip().removeprefix("export "), value.strip()
            if len(value)>=2 and value[0]==value[-1] and value[0] in {"'", '\"'}:
                value=value[1:-1]
            env.setdefault(key, value)
    return env


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--backend-only", action="store_true")
    modes.add_argument("--frontend-only", action="store_true")
    args = parser.parse_args()
    env = environment()
    python = ROOT / "backend/.venv/bin/python"
    if not python.exists():
        sys.exit("Create backend/.venv and install backend/requirements.txt first.")
    commands = [] if args.frontend_only else [
        ([str(python), "-m", "uvicorn", "investorpulse.main:app", "--app-dir", "src",
          "--host", "127.0.0.1", "--port", "8020", "--no-access-log"], ROOT / "backend")
    ]
    if not args.backend_only:
        commands.append((["npm", "run", "dev", "--", "--port", "3000"], ROOT / "frontend"))
    children = [subprocess.Popen(command, cwd=cwd, env=env) for command, cwd in commands]
    print("Local app: http://localhost:3000; reviewer credentials are in the ignored .env file.", flush=True)
    try:
        for child in children:
            child.wait()
    except KeyboardInterrupt:
        pass
    finally:
        for child in children:
            child.terminate()
        for child in children:
            child.wait()

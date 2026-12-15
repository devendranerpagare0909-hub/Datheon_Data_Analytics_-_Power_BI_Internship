"""Convenience launcher. Install requirements and run `npm ci` in frontend first."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="Run the SalesVision workspace")
    parser.add_argument(
        "--production",
        action="store_true",
        help="Build frontend, then serve everything on port 8000",
    )
    args = parser.parse_args()
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise SystemExit("Node.js/npm is required. Install Node 20.19+ or 22.12+.")
    if not (ROOT / "frontend/node_modules").exists():
        print("Installing frontend dependencies…", flush=True)
        subprocess.run([npm, "ci"], cwd=ROOT / "frontend", check=True)
    if args.production:
        subprocess.run([npm, "run", "build"], cwd=ROOT / "frontend", check=True)
    commands = [
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
        ]
    ]
    if not args.production:
        commands[0].append("--reload")
        commands.append([npm, "run", "dev", "--", "--host", "0.0.0.0"])
    children = []
    try:
        for i, command in enumerate(commands):
            children.append(
                subprocess.Popen(command, cwd=ROOT if i == 0 else ROOT / "frontend")
            )
        print(
            "\nSalesVision: http://localhost:"
            + ("8000" if args.production else "5173")
            + "\nAPI documentation: http://localhost:8000/docs\nPress Ctrl+C to stop.\n",
            flush=True,
        )
        while all(child.poll() is None for child in children):
            time.sleep(0.5)
        if any(child.poll() not in [None, 0] for child in children):
            raise SystemExit("A service exited with an error; see its log above.")
    except KeyboardInterrupt:
        pass
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    main()

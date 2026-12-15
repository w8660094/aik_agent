"""Local bootstrap and offline acceptance for aik_agent. No automatic installation."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CORE = ROOT / "core"


def git(folder: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True,
                            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_NO_LAZY_FETCH": "1"})
    if result.returncode:
        raise RuntimeError("Local Git check failed. Verify the checkout and submodule.")
    return result.stdout.strip()


def check_pin(root: Path) -> dict:
    import yaml

    lock = yaml.safe_load((root / "core.lock.yaml").read_text(encoding="utf-8"))
    if lock.get("profile") != "synthetic-only":
        raise ValueError("Only the synthetic-only profile is supported")
    core = root / "core"
    if not (core / ".git").exists() or Path(git(core, "rev-parse", "--show-toplevel")).resolve() != core.resolve():
        raise ValueError("Missing core checkout. Clone with --recurse-submodules.")
    gitlink = git(root, "ls-files", "--stage", "--", "core").split()
    if (gitlink[:2] != ["160000", lock["core_sha"]] or
            git(core, "rev-parse", "HEAD") != lock["core_sha"]):
        raise ValueError("Core checkout, gitlink and lock must agree")
    if git(core, "status", "--porcelain", "--untracked-files=all", "--", "src"):
        raise ValueError("Core source has local changes")
    for name, field in (("requirements.lock", "dependency_lock_sha256"),
                        ("contracts/v1/test_downstream_contract_v1.py", "contract_sha256")):
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != lock[field]:
            raise ValueError(f"Changed pinned file: {name}")
    return lock


def block_network(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto", "socket.sendmsg"}:
        raise RuntimeError("Network access disabled for offline checks")


def activate():
    sys.addaudithook(block_network)
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    os.environ.pop("PYTEST_ADDOPTS", None)
    os.environ.pop("PYTEST_PLUGINS", None)
    os.environ["TEXT_JUDGE_MODEL"] = "fixture-judge"
    sys.dont_write_bytecode = True
    lock = check_pin(ROOT)
    for entry in (ROOT / "requirements.lock").read_text(encoding="utf-8").splitlines():
        name, version = entry.split("==")
        if importlib.metadata.version(name) != version:
            raise ValueError(f"Version mismatch for {name}. Check requirements.lock.")
    sys.path[:0] = [str(CORE / "src"), str(ROOT)]
    module = importlib.import_module("public_agent")
    if Path(module.__file__).resolve() != CORE / "src/public_agent/__init__.py":
        raise ValueError("Unexpected core import path")
    return lock


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "test", "demo"])
    args = parser.parse_args()
    lock = activate()
    print(f"aik_agent | {lock['profile']} | core {lock['core_sha']}")
    if args.action == "test":
        import pytest
        return pytest.main(["-q", "-p", "no:cacheprovider", str(ROOT / "contracts/v1"), str(ROOT / "tests")])
    if args.action == "demo":
        from app.demo import run_demo
        report = asyncio.run(run_demo(ROOT / "var" / lock["core_sha"][:12]))
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, ImportError, importlib.metadata.PackageNotFoundError) as exc:
        sys.exit(f"Check failed: {exc}")

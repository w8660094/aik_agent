"""Local bootstrap and offline acceptance for aik_agent. No automatic installation."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib
import importlib.metadata
import json
import os
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CORE = ROOT / "core"


def git(folder: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True,
                            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_NO_LAZY_FETCH": "1",
                                 "GIT_NO_REPLACE_OBJECTS": "1"})
    if result.returncode:
        raise RuntimeError("Local Git check failed. Verify the checkout and submodule.")
    return result.stdout.strip()


def require_ancestor(core: Path, ancestor: str, commit: str) -> None:
    for sha in (ancestor, commit):
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise ValueError("Expected a full lowercase Git commit SHA")
    if ancestor != commit:
        try:
            git(core, "merge-base", "--is-ancestor", ancestor, commit)
        except RuntimeError as exc:
            raise ValueError("Required commit is not an ancestor. Check history and local patches.") from exc


def check_pin(root: Path) -> dict:
    import yaml

    lock = yaml.safe_load((root / "core.lock.yaml").read_text(encoding="utf-8"))
    if lock.get("profile") != "synthetic-only":
        raise ValueError("Only the synthetic-only profile is supported")
    core = root / "core"
    if not (core / ".git").exists() or Path(git(core, "rev-parse", "--show-toplevel")).resolve() != core.resolve():
        raise ValueError("Missing core checkout. Clone with --recurse-submodules.")
    require_ancestor(core, lock.get("upstream_sha"), lock.get("core_sha"))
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


def core_test_guard():
    """Only the core suite starts HTTP fixtures bound to a fresh loopback port."""
    from weakref import WeakSet

    listeners = WeakSet()

    def guard(event, args):
        if event == "socket.bind":
            sock, address = args
            if address != ("127.0.0.1", 0):
                raise RuntimeError("Only ephemeral loopback fixtures are allowed")
            listeners.add(sock)
        elif event in ("socket.connect", "socket.getaddrinfo"):
            address = args[1] if event == "socket.connect" else args[:2]
            for listener in list(listeners):
                if listener.fileno() != -1 and address == listener.getsockname():
                    return
        block_network(event, args)

    return guard


def activate(*, core_tests=False):
    sys.addaudithook(core_test_guard() if core_tests else block_network)
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    os.environ.pop("PYTEST_ADDOPTS", None)
    os.environ.pop("PYTEST_PLUGINS", None)
    if core_tests:
        # Keep the fixture's loopback requests off environment / system proxies.
        os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1"
    else:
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
    api = importlib.import_module("public_agent.extensions").EXTENSION_API_VERSION
    if type(api) is not int or type(lock.get("extension_api")) is not int or lock["extension_api"] != api or api != 1:
        raise ValueError("Incompatible core extension API")
    return lock


class ContractResults:
    """An otherwise green suite must not hide a skipped or uncollected v1 case."""

    def __init__(self):
        self.passed = set()

    def pytest_runtest_logreport(self, report):
        if report.when == "call" and report.passed:
            filename, _, name = report.nodeid.partition("::")
            if Path(filename).name == "test_downstream_contract_v1.py":
                self.passed.add(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "test", "test-core", "demo"])
    args = parser.parse_args()
    lock = activate(core_tests=args.action == "test-core")
    print(f"aik_agent | {lock['profile']} | core {lock['core_sha']}")
    print(f"upstream {lock['upstream_sha']} | extension API {lock['extension_api']}")
    if args.action in ("test", "test-core"):
        import pytest
        if args.action == "test-core":
            os.chdir(CORE)
            return pytest.main(["-q", "-p", "no:cacheprovider", "--disable-warnings", "-rs", "tests"])
        results = ContractResults()
        status = pytest.main(["-q", "-p", "no:cacheprovider", str(ROOT / "contracts/v1"),
                              str(ROOT / "tests")], plugins=[results])
        if not status and len(results.passed) != 4:
            raise ValueError("The four frozen v1 cases must all pass")
        return status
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

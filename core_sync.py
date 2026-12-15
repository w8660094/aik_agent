"""Compare the committed application against the pinned and proposed cores locally."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import NamedTuple


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from run import ROOT, git, require_ancestor


def ensure_clean(folder: Path, *, application=False):
    for marker in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply"):
        if (folder / git(folder, "rev-parse", "--git-path", marker)).exists():
            raise ValueError("Finish or abort the Git operation before verification")
    # Only an unstaged change of the gitlink is expected in the superproject.
    flags = ["--ignore-submodules=all"] if application else []
    if (git(folder, "status", "--porcelain", "--untracked-files=all", *flags)
            or git(folder, "diff", "--cached", "--name-only", "--ignore-submodules=none")):
        raise ValueError("Commit pending edits and clear the index before verification")


class Upgrade(NamedTuple):
    app_sha: str
    baseline: str
    candidate: str
    old_lock: str
    new_lock: str


def plan(root: Path, upstream: str | None) -> Upgrade:
    import yaml

    core = root / "core"
    for folder in (root, core):
        if not (folder / ".git").exists() or Path(git(folder, "rev-parse", "--show-toplevel")).resolve() != folder:
            raise ValueError("Expected separate application and core checkouts")
        ensure_clean(folder, application=folder == root)
    source = (root / "core.lock.yaml").read_text(encoding="utf-8")
    lock = yaml.safe_load(source)
    old, previous = lock["core_sha"], lock["upstream_sha"]
    if git(root, "rev-parse", "HEAD:core") != old:
        raise ValueError("Committed lock and gitlink disagree")
    current = git(core, "rev-parse", "HEAD")
    target = previous if upstream is None else upstream
    require_ancestor(core, previous, old)
    require_ancestor(core, old, current)
    require_ancestor(core, previous, target)
    require_ancestor(core, target, current)

    # Only consult the locally imported ref. Never contact the upstream.
    main = git(core, "for-each-ref", "--format=%(objectname)", "refs/remotes/upstream/main")
    if target != previous and not main:
        raise ValueError("Import the approved mirror main into upstream/main first")
    if main:
        require_ancestor(core, target, main)
        if git(core, "merge-base", current, main) != target:
            raise ValueError("The declared upstream does not match the integrated main history")
    updated = source
    for name, value in (("core_sha", current), ("upstream_sha", target)):
        updated, count = re.subn(rf"^{name}:.*$", f"{name}: {value}", updated, flags=re.MULTILINE)
        if count != 1:
            raise ValueError(f"Expected exactly one {name} entry")
    if yaml.safe_load(updated) != {**lock, "core_sha": current, "upstream_sha": target}:
        raise ValueError("Unexpected change to the lock")
    return Upgrade(git(root, "rev-parse", "HEAD"), old, current, source, updated)


def snapshot(source: Path, dest: Path, sha: str):
    # Local clones keep commit ancestry. No origin, linked worktree or shared writes.
    git(source, "-c", "protocol.allow=never", "-c", "protocol.file.allow=always",
        "clone", "-q", "--no-checkout", "--no-hardlinks", "--no-recurse-submodules",
        "--", str(source), str(dest))
    git(dest, "switch", "--detach", sha)
    git(dest, "remote", "remove", "origin")


def verify(root: Path, dest: Path, app_sha: str, core_sha: str, lock: str):
    snapshot(root, dest, app_sha)
    snapshot(root / "core", dest / "core", core_sha)
    (dest / "core.lock.yaml").write_text(lock, encoding="utf-8")
    git(dest, "add", "--", "core", "core.lock.yaml")
    home = dest.parent / (dest.name + "-home")
    home.mkdir()
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR", "LANG", "LC_ALL") if k in os.environ}
    env.update(HOME=str(home), TMPDIR=str(home), TMP=str(home), TEMP=str(home),
               GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
    for action in ("check", "test", "demo", "test-core"):
        print(f"[{dest.name}] {core_sha[:12]} {action}", flush=True)
        subprocess.run([sys.executable, "-I", "-B", "run.py", action],
                       cwd=dest, env=env, check=True)
    report, = (dest / "var" / core_sha[:12]).glob("demo-*/report.json")
    return json.loads(report.read_text(encoding="utf-8"))


def compare(root: Path, upstream: str | None, *, stage: bool):
    original = plan(root, upstream)
    with tempfile.TemporaryDirectory(prefix="core-verify-") as tmp:
        base = verify(root, Path(tmp) / "baseline", original.app_sha, original.baseline, original.old_lock)
        candidate = verify(root, Path(tmp) / "candidate", original.app_sha, original.candidate, original.new_lock)
        if base != candidate:
            raise ValueError("Synthetic acceptance or cost changed. Review before upgrading.")
    if plan(root, upstream) != original:
        raise ValueError("Checkout changed during verification. Run again.")
    if stage and original.old_lock != original.new_lock:
        lock = root / "core.lock.yaml"
        lock.write_text(original.new_lock, encoding="utf-8")
        try:
            git(root, "add", "--", "core", "core.lock.yaml")
        except RuntimeError:
            lock.write_text(original.old_lock, encoding="utf-8")
            raise
        print("Verified and staged core and core.lock.yaml. Review before committing.")
    else:
        print("Verified. No files staged.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", help="Approved upstream main SHA, defaults to the locked upstream")
    parser.add_argument("--stage", action="store_true", help="Stage both pins only after both suites pass")
    args = parser.parse_args()
    os.environ["GIT_ALLOW_PROTOCOL"] = "file"
    compare(ROOT, args.upstream, stage=args.stage)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Core verification stopped: {exc}")

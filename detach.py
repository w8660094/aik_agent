"""Remove GitHub remotes from a fresh, dedicated template clone. Does not contact GitHub."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def git(path, *args):
    result = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError("Git check failed. Use a clean recursive clone.")
    return result.stdout.strip()


def approved(url, repo):
    return url.removesuffix(".git") in {
        f"https://github.com/w8660094/{repo}", f"git@github.com:w8660094/{repo}",
        f"ssh://git@github.com/w8660094/{repo}",
    }


def detach(root):
    targets = [(root, "aik_agent"), (root / "core", "public_agent")]
    # Preflight both checkouts before changing either. Never edit arbitrary remotes.
    origins = []
    for path, repo in targets:
        if not (path / ".git").exists() or Path(git(path, "rev-parse", "--show-toplevel")).resolve() != path:
            raise RuntimeError("Missing template or core checkout")
        remotes = git(path, "remote")
        if not remotes:
            continue
        if remotes != "origin" or not approved(git(path, "config", "--get-all", "remote.origin.url"), repo):
            raise RuntimeError("Unexpected remote. Keep it unchanged and inspect locally.")
        keys = git(path, "config", "--local", "--name-only", "--list").splitlines()
        if git(path, "status", "--porcelain") or "remote.origin.pushurl" in keys:
            raise RuntimeError("Remote or working tree changed. Expected a fresh clone.")
        if path == root and git(path, "rev-parse", "HEAD") != git(path, "rev-parse", "origin/main"):
            raise RuntimeError("Expected the initial main checkout")
        origins.append(path)
    for path in reversed(origins):
        git(path, "remote", "remove", "origin")
    for path, _ in targets:
        git(path, "config", "--local", "push.default", "nothing")
        if git(path, "remote"):
            raise RuntimeError("Remote still present")
    keys = git(root, "config", "--local", "--name-only", "--list").splitlines()
    if "submodule.core.url" in keys:
        git(root, "config", "--local", "--unset-all", "submodule.core.url")
    print("Template and core have no remotes. Default push disabled.")


if __name__ == "__main__":
    try:
        detach(ROOT)
    except (OSError, RuntimeError) as exc:
        sys.exit(str(exc))

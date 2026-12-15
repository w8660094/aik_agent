import subprocess

import pytest
import yaml

import core_sync as sync
from run import core_test_guard, git


def commit(folder, name):
    git(folder, "add", "--all")
    git(folder, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
        "-c", "commit.gpgSign=false", "commit", "-qm", name)
    return git(folder, "rev-parse", "HEAD")


@pytest.fixture
def fork(tmp_path):
    root = tmp_path.resolve()
    core = root / "core"
    core.mkdir()
    for folder in (root, core):
        git(folder, "init", "-q", "-b", "main")
    (core / "shared").write_text("base")
    upstream = commit(core, "base")
    git(core, "update-ref", "refs/remotes/upstream/main", upstream)
    (core / "local").write_text("local")
    custom = commit(core, "local change")
    (root / ".gitmodules").write_text('[submodule "core"]\n path = core\n url = ../public_agent.git\n')
    (root / "core.lock.yaml").write_text(
        f"upstream_sha: {upstream}\ncore_sha: {custom}\nextension_api: 1\n"
    )
    commit(root, "pin custom core")
    return root, core, upstream, custom


def test_stage_only_after_isolated_verification(fork, monkeypatch):
    root, core, upstream, custom = fork
    (core / "local").write_text("v2")
    candidate = commit(core, "second local change")
    actions = []

    def verify(app, dest, version, sha, lock):
        sync.snapshot(app, dest, version)
        sync.snapshot(app / "core", dest / "core", sha)
        assert git(dest, "remote") == git(dest / "core", "remote") == ""
        assert git(dest / "core", "rev-parse", "HEAD") == yaml.safe_load(lock)["core_sha"]
        actions.append((dest.name, sha))
        return {"cost_usd": 0}

    monkeypatch.setattr(sync, "verify", verify)
    sync.compare(root, None, stage=False)
    assert actions == [("baseline", custom), ("candidate", candidate)]
    assert git(root, "rev-parse", ":core") == custom
    sync.compare(root, None, stage=True)
    assert git(root, "rev-parse", ":core") == candidate
    assert git(root, "diff", "--cached", "--name-only").splitlines() == ["core", "core.lock.yaml"]
    assert yaml.safe_load((root / "core.lock.yaml").read_text()) == {
        "upstream_sha": upstream, "core_sha": candidate, "extension_api": 1,
    }


def test_merge_must_retain_both_histories_and_declare_actual_upstream(fork):
    root, core, upstream, custom = fork
    git(core, "switch", "-c", "imported", upstream)
    (core / "shared").write_text("next")
    new = commit(core, "upstream update")
    git(core, "update-ref", "refs/remotes/upstream/main", new)
    with pytest.raises(ValueError, match="ancestor"):
        sync.plan(root, new)  # Cannot replace the custom commit with a clean upstream.
    git(core, "switch", "main")
    with pytest.raises(ValueError, match="ancestor"):
        sync.plan(root, new)  # Upstream is present but not yet merged.
    git(core, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
        "-c", "commit.gpgSign=false", "merge", "--no-edit", new)
    with pytest.raises(ValueError, match="declared upstream"):
        sync.plan(root, None)
    upgrade = sync.plan(root, new)
    assert upgrade.baseline == custom
    assert yaml.safe_load(upgrade.new_lock)["upstream_sha"] == new
    assert upgrade.candidate == git(core, "rev-parse", "HEAD")
    with pytest.raises(ValueError, match="ancestor"):
        sync.plan(root, custom)


@pytest.mark.parametrize("failure", ["cost", "test", "concurrent"])
def test_failed_verification_keeps_original_lock_and_index(fork, monkeypatch, failure):
    root, core, _, custom = fork
    (core / "local").write_text("changed")
    commit(core, "new")
    original = (root / "core.lock.yaml").read_bytes()

    def verify(app, dest, *args):
        if dest.name == "candidate":
            if failure == "test":
                raise subprocess.CalledProcessError(1, "test")
            if failure == "concurrent":
                (core / "more").write_text("new edit")
            if failure == "cost":
                return {"cost_usd": 1}
        return {"cost_usd": 0}

    monkeypatch.setattr(sync, "verify", verify)
    with pytest.raises((ValueError, subprocess.CalledProcessError)):
        sync.compare(root, None, stage=True)
    assert (root / "core.lock.yaml").read_bytes() == original
    assert git(root, "rev-parse", ":core") == custom


def test_unresolved_merge_and_dirty_working_tree_stop_sync(fork):
    root, core, upstream, _ = fork
    (core / "dirty").write_text("work")
    with pytest.raises(ValueError, match="pending edits"):
        sync.plan(root, None)
    (core / "dirty").unlink()
    (core / ".git/MERGE_HEAD").write_text(upstream + "\n")
    with pytest.raises(ValueError, match="Git operation"):
        sync.plan(root, None)


def test_core_test_guard_rejects_unrelated_services():
    guard = core_test_guard()
    for address in (("127.0.0.1", 8080), ("192.0.2.1", 443)):
        with pytest.raises(RuntimeError):
            guard("socket.connect", (None, address))
    with pytest.raises(RuntimeError):
        guard("socket.bind", (None, ("0.0.0.0", 0)))

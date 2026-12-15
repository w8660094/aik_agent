import asyncio
import json
from pathlib import Path
import shutil
import socket
from unittest.mock import patch

import pytest

from adapters.catalog import load_samples
from adapters.offline import OfflineClient
from app.demo import run_demo
from detach import approved
from run import check_pin

ROOT = Path(__file__).resolve().parents[1]


def test_isolated_demo_twice(tmp_path):
    a = asyncio.run(run_demo(tmp_path))
    b = asyncio.run(run_demo(tmp_path))
    assert a["run"] != b["run"]
    for result in (a, b):
        assert (result["passed"], result["review"], result["failed"]) == (1, 1, 0)
        assert result["mock_calls"] == 3 and result["cost_usd"] == 0
        assert (tmp_path / result["run"] / "outputs/batch_manifest.json").is_file()


@pytest.mark.parametrize("field,bad", [("sku_id", ""), ("sku_id", "../outside"),
                                       ("sku_id", "SAMPLE-BOWL"), ("category", "unknown")])
def test_invalid_catalog_rejected(tmp_path, field, bad):
    rows = json.loads((ROOT / "benchmarks/demo.json").read_bytes())
    rows[0][field] = bad
    sample = tmp_path / "test.json"
    sample.write_text(json.dumps(rows), encoding="utf-8")
    with pytest.raises(ValueError):
        load_samples(sample, ROOT / "skills")


def test_missing_rule_and_duplicate_skill_rejected(tmp_path):
    target = tmp_path / "skills"
    shutil.copytree(ROOT / "skills", target)
    path = target / "demo/SKILL.md"
    path.write_text(path.read_text(encoding="utf-8").replace("DEMO_ONLY", "OTHER"), encoding="utf-8")
    with pytest.raises(ValueError, match="required sample rule"):
        load_samples(ROOT / "benchmarks/demo.json", target)
    shutil.copytree(target / "demo", target / "duplicate")
    with pytest.raises(ValueError, match="Duplicate"):
        load_samples(ROOT / "benchmarks/demo.json", target)


def test_offline_model_has_no_fallback():
    with pytest.raises(ValueError, match="Unsupported model"):
        asyncio.run(OfflineClient([]).chat_json(model="unknown"))


def test_python_network_guard():
    # A local-only endpoint avoids contacting a service even if the guard is missing.
    with pytest.raises(RuntimeError, match="Network access disabled"):
        socket.getaddrinfo("localhost", 0)


def test_core_lock_disagreement_stops_bootstrap():
    from run import git

    def wrong_checkout(path, *args):
        if args == ("rev-parse", "HEAD"):
            return "0" * 40
        return git(path, *args)

    with patch("run.git", wrong_checkout), pytest.raises(ValueError, match="must agree"):
        check_pin(ROOT)


def test_only_known_template_remotes_can_be_detached():
    assert approved("https://github.com/w8660094/aik_agent.git", "aik_agent")
    assert approved("git@github.com:w8660094/public_agent.git", "public_agent")
    assert not approved("https://github.com/w8660094/unrelated.git", "aik_agent")
    assert not approved("https://example.org/w8660094/aik_agent.git", "aik_agent")


def test_application_uses_only_the_pinned_public_package():
    import sys

    import public_agent
    from adapters.catalog import BatchSKUItem
    from public_agent.batch_runner import BatchSKUItem as CoreItem

    assert Path(public_agent.__file__).resolve() == ROOT / "core/src/public_agent/__init__.py"
    assert BatchSKUItem is CoreItem
    assert not any(name.split(".")[0] == "aigc_agent" for name in sys.modules)


def test_application_plugin_blocks_unfilled_title_before_model_judging():
    from judges.title_plugin import title_plugin
    from public_agent.judge.text_judge import TextAutoJudgeEngine

    client = OfflineClient([])
    judge = TextAutoJudgeEngine(client=client, llm_model="fixture-judge")
    title_plugin.text_judge(judge)
    result = asyncio.run(judge.evaluate_text(
        task_type="title", generated_output="{{name}} 상품", source_facts={"title": "상품"},
    ))
    assert result.short_circuited_by == "demo_unfilled_title"
    assert not result.passed and not client.calls

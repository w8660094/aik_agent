"""Load the frozen v1 imports from the current core only during collection."""
import sys
from importlib import import_module
from pathlib import Path

import pytest


V1 = Path(__file__).parent / "v1" / "test_downstream_contract_v1.py"


@pytest.hookimpl(wrapper=True)
def pytest_make_collect_report(collector):
    if not isinstance(collector, pytest.Module) or collector.path != V1:
        return (yield)

    # Reuse the same classes as the application; never load core sources twice.
    with pytest.MonkeyPatch.context() as patch:
        for suffix in ("", ".batch_runner", ".kb", ".memory.store", ".orchestrator",
                       ".planner", ".schemas", ".sop.skill_engine"):
            patch.setitem(sys.modules, "aigc_agent" + suffix, import_module("public_agent" + suffix))
        return (yield)

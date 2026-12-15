import json
import tempfile
from pathlib import Path

from public_agent.batch_runner import AsyncBatchRunner
from public_agent.memory.store import LongTermMemoryStore
from public_agent.orchestrator import DAGReActOrchestrator

from adapters.catalog import build_item, load_samples
from adapters.offline import OfflineClient
from judges.acceptance import verify_demo
from judges.title_plugin import title_plugin
from workflows.titles import title_plan

ROOT = Path(__file__).resolve().parents[1]


async def run_demo(runs: Path) -> dict:
    samples, skills = load_samples(ROOT / "benchmarks/demo.json", ROOT / "skills")
    runs.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="demo-", dir=runs))
    items = [build_item(s, work / "catalog") for s in samples]
    client = OfflineClient(samples)
    engine = DAGReActOrchestrator(
        plugins=[title_plugin], client=client, skill_registry=skills, memory_store=LongTermMemoryStore(work / "memory.db"),
        llm_model="fixture-judge", text_model="fixture-judge", use_openai_tool_calling=False,
    )
    output = work / "outputs"
    runner = AsyncBatchRunner(orchestrator=engine, output_root=output, max_concurrency=1)
    summary = await runner.run_batch(items, user_prompt="Create a factual title.",
                                     plan_builder=title_plan, enable_progressive_routing=False)
    verify_demo(samples, summary, output)
    if client.calls.count("fixture-judge") != summary["passed"]:
        raise ValueError("A blocked title reached the mock model judge")
    report = {
        "mode": "synthetic-only", "passed": summary["passed"], "review": summary["dlq_needs_review"],
        "failed": summary["failed"], "cost_usd": summary["total_cost_usd"], "mock_calls": len(client.calls),
    }
    (work / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return {**report, "run": work.name}

"""Validate the batch and its current deliverables independently of mock rubric scores."""
import json


def verify_demo(samples, summary, output):
    expected = {s.sku_id: s.expected for s in samples}
    records = summary["records"]
    if (len(records) != len(samples) or {r["sku_id"]: r["status"] for r in records} != expected
            or summary["total_cost_usd"] != 0):
        raise ValueError("Unexpected batch status or cost")
    for row in samples:
        folder = output / row.sku_id
        result = json.loads((folder / "orchestrator_result.json").read_bytes())
        accepted = row.expected == "passed"
        needs_review = not accepted
        verdict = result["task_verdicts"]["title"][-1]
        if (result["status"] != "completed" or result["blocked_tasks"]
                or result["needs_human_review"] is not needs_review or verdict["passed"] is not accepted):
            raise ValueError("Unexpected delivery state")
        if json.loads((folder / "text_title.json").read_bytes())["content"] != row.mock_title:
            raise ValueError("Artifact mismatch")
        if not accepted and not any(i["code"] == "SOP_BANNED_TERM" for i in verdict["issues"]):
            raise ValueError("Expected the demo SOP to block this title")

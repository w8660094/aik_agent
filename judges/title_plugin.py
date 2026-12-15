"""A local v1 extension that rejects unfilled template markers before model review."""
from public_agent.extensions import AgentPlugin
from public_agent.judge.operators import JudgeOperatorOutput
from public_agent.schemas import CriticIssue


def reject_placeholder(context):
    unresolved = "{{" in context.flattened_text()
    return JudgeOperatorOutput(
        operator_id="demo_unfilled_title", role="hard_veto", cost_tier="L0_deterministic",
        passed=not unresolved, veto_triggered=unresolved, short_circuit_triggered=unresolved,
        fail_score_cap=0.0 if unresolved else None,
        issues=[CriticIssue(code="UNFILLED_TITLE", field="title", message="Unfilled title template")]
        if unresolved else [],
    )


def register(judge):
    judge.register_hard_veto("demo_unfilled_title", reject_placeholder, applies_to_task_types=["title"])


title_plugin = AgentPlugin(name="demo.titles", api_version=1, text_judge=register)

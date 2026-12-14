from public_agent.planner import ExecutionPlan, PlanTask


def title_plan(item):
    return ExecutionPlan(plan_summary="Generate a synthetic listing title", tasks=[
        PlanTask(task_id="title", title="Title", tool_name="generate_text_artifact",
                 goal="Use verified facts only",
                 params={"task_type": "title", "model": "fixture-" + item.sku_id}),
    ])

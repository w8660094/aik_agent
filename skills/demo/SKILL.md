---
name: demo
version: "1.0.0"
kind: category
category_match: [home, pet]
extended:
  tool_policy:
    mode: restrict
    enforcement: enforce
    allowed_tools: [generate_text_artifact]
    max_auto_corrections: 0
  evaluation_policy:
    text_tasks:
      title:
        min_chars: 2
        max_chars: 60
        banned_terms: ["DEMO_ONLY"]
---
示例规则只允许生成商品标题。不得添加未核实事实，含有 DEMO_ONLY 标记的标题必须转人工复核。

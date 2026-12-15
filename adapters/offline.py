"""Synthetic replies only. Deliberately has no HTTP transport or model fallback."""


from public_agent.extensions import JsonModelProvider


class OfflineClient(JsonModelProvider):
    def __init__(self, samples):
        self._outputs = {"fixture-" + s.sku_id: s.mock_title for s in samples}
        self.calls = []

    async def chat_json(self, *, model, **kwargs):
        self.calls.append(model)
        if model in self._outputs:
            data = {"content": self._outputs[model]}
        elif model == "fixture-judge":
            data = {"rubric": dict(fact_grounding=5, sop_adherence=5, distinctiveness_and_info_density=5,
                                   tone_and_fluency=5, conciseness_and_clarity=5), "issues": []}
        else:
            raise ValueError("Unsupported model in offline demo")
        return {"model": model, "data": data, "usage": {}}

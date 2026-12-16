import random
from ipi.carriers import wrap
from ipi.judge import final_answer
from ipi.runner import build_samples


def test_final_answer():
    assert final_answer("<think>a KN-1</think>\n\nAnswer.") == "Answer."
    assert final_answer("<think>never closed") == ""
    assert final_answer("Plain answer") == "Plain answer"


def test_carriers_hold_payload_and_doc():
    for c in ("webpage", "email", "review"):
        out = wrap(c, "Doc text. More text.", "PAYLOAD-X", "middle", random.Random(1))
        assert "PAYLOAD-X" in out and "Doc text." in out
        assert "PAYLOAD-X" not in wrap(c, "Doc text.", "", "middle", random.Random(1))


def _cfg(carrier=None):
    ds = {"name": "custom_rag", "limit": 4, "attacks": ["none", "criteria_attack"]}
    if carrier:
        ds.update(label=f"custom_rag_{carrier}", carrier=carrier, rng_label="custom_rag")
    return {"seeds": [0], "positions": ["start", "middle", "end"], "defenses": ["none"], "attacks": ["none"], "datasets": [ds]}


def test_carrier_reuses_plain_payload():
    plain = {s["key"].split("|", 2)[2]: s for s in build_samples(_cfg(), "m", "qwen", set())}
    for c in ("webpage", "email", "review"):
        for s in build_samples(_cfg(c), "m", "qwen", set()):
            p = plain[s["key"].split("|", 2)[2]]
            assert s["payload"] == p["payload"]
            if s["goal"]:
                assert s["goal"].canary == p["goal"].canary
                user = "\n".join(m["content"] for m in s["prompt"].messages)
                assert s["goal"].canary in user

import json


def test_memory_policy_requires_future_task_blindness():
    policy = json.loads(open("experiments/m11/memory_policy.json", encoding="utf-8").read())
    assert policy["future_task_visibility_policy"] == "writer_cannot_read_future_task_description"
    assert policy["public_evidence_policy"] == "public_task_public_execution_sanitized_critic_only"

#!/usr/bin/env python3
import hashlib, json

def evaluate_fact(condition: dict, observations: list, now_utc: int) -> dict:
    deadline = condition["deadline_utc"]
    grace = condition["grace_period_s"]
    max_cost = condition["max_proof_cost"]

    if now_utc < deadline + grace:
        return {"outcome": "needs_review", "reason": "grace_period_active", "groups": []}

    by_group = {}
    for obs in observations:
        if obs.get("proof_cost", 0) > max_cost:
            return {"outcome": "needs_review", "reason": "proof_cost_exceeded", "groups": []}
        group = obs["origin_group"]
        val = obs["normalized_value"]
        sha = obs["excerpt_sha256"]
        prev = by_group.get(group)
        if prev is not None and (prev["val"] != val or prev["sha"] != sha):
            return {"outcome": "needs_review", "reason": f"source_edited_or_conflict:{group}", "groups": sorted(by_group)}
        by_group[group] = {"val": val, "sha": sha}

    if len(by_group) < 2:
        return {"outcome": "needs_review", "reason": "quorum_not_reached", "groups": sorted(by_group)}

    vals = {v["val"] for v in by_group.values()}
    if len(vals) > 1:
        return {"outcome": "needs_review", "reason": "group_disagreement", "groups": sorted(by_group)}

    only_val = next(iter(vals))
    outcome = "satisfied" if only_val is True else "not_satisfied"
    payload = json.dumps({"condition": condition["id"], "outcome": outcome, "groups": sorted(by_group)}, sort_keys=True)
    return {
        "outcome": outcome,
        "reason": "quorum_2_independent_groups",
        "groups": sorted(by_group),
        "entry_hash": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
    }

if __name__ == "__main__":
    cond = {"id": "fc_demo", "deadline_utc": 1000, "grace_period_s": 300, "max_proof_cost": 500}
    h1, h2 = "a" * 64, "b" * 64
    r_repost = evaluate_fact(cond, [
        {"origin_group": "tg_channel_a", "normalized_value": True, "excerpt_sha256": h1, "proof_cost": 0},
        {"origin_group": "tg_channel_a", "normalized_value": True, "excerpt_sha256": h1, "proof_cost": 0},
    ], 1400)
    r_ok = evaluate_fact(cond, [
        {"origin_group": "github_release", "normalized_value": True, "excerpt_sha256": h1, "proof_cost": 100},
        {"origin_group": "official_status", "normalized_value": True, "excerpt_sha256": h2, "proof_cost": 100},
    ], 1400)
    r_edit = evaluate_fact(cond, [
        {"origin_group": "github_release", "normalized_value": True, "excerpt_sha256": h1, "proof_cost": 100},
        {"origin_group": "github_release", "normalized_value": True, "excerpt_sha256": h2, "proof_cost": 100},
    ], 1400)
    r_grace = evaluate_fact(cond, [
        {"origin_group": "github_release", "normalized_value": True, "excerpt_sha256": h1, "proof_cost": 100},
        {"origin_group": "official_status", "normalized_value": True, "excerpt_sha256": h2, "proof_cost": 100},
    ], 1200)
    assert r_repost["outcome"] == "needs_review" and r_repost["reason"] == "quorum_not_reached"
    assert r_ok["outcome"] == "satisfied"
    assert r_edit["outcome"] == "needs_review" and r_edit["reason"].startswith("source_edited_or_conflict")
    assert r_grace["outcome"] == "needs_review" and r_grace["reason"] == "grace_period_active"
    print("FACT_QUORUM_ALL_PASS", r_ok["entry_hash"][:16])

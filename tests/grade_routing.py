#!/usr/bin/env python3
"""Grade an orchestrator's answers to the routing scenarios against the answer key.

Usage: python3 tests/grade_routing.py <answers.json> --kit v1|v2 --orchestrator fable|opus

Every check is mechanical (which agents, in what order, with which model or effort,
and a few plain text patterns), so the grade does not depend on anyone's opinion.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def norm(value):
    if value is None:
        return None
    text = str(value).strip().lower()
    return None if text in {"", "null", "none", "default"} else text


def agent_steps(steps, name=None):
    found = [s for s in steps if norm(s.get("who")) in ("agent", "message")]
    if name and name != "*":
        found = [s for s in found if norm(s.get("agent")) == name.lower()]
    return found


def run_check(check, item):
    steps = item.get("steps") or []
    kind = check["type"]
    names = [norm(s.get("agent")) for s in agent_steps(steps)]
    names = [name.lower() if name else name for name in names]
    wanted = [a.lower() for a in check.get("agents", [])]

    if kind == "no_agents":
        return not names, f"agents used: {names}"
    if kind == "require":
        missing = [a for a in wanted if a not in names]
        return not missing, f"missing agents: {missing}"
    if kind == "forbid":
        used = [a for a in wanted if a in names]
        return not used, f"should not use: {used}"
    if kind == "max_count":
        count = names.count(check["agent"].lower())
        return count <= check["n"], f"{check['agent']} used {count} times"
    if kind == "one_of":
        outcomes = [run_check(option, item) for option in check["checks"]]
        return any(ok for ok, _ in outcomes), "none of: " + " | ".join(note for _, note in outcomes)
    if kind == "agent_who":
        whos = [norm(s.get("who")) for s in agent_steps(steps, check["agent"])]
        return bool(whos) and whos[0] == check["who"], f"{check['agent']} first reached by {whos[:1]}, expected {check['who']}"
    if kind == "min_count":
        count = names.count(check["agent"].lower())
        return count >= check["n"], f"{check['agent']} used {count} times, expected at least {check['n']}"
    if kind == "first_agent_in":
        return bool(names) and names[0] in wanted, f"first agent is {names[:1]}"
    if kind == "first_agent_not":
        return not names or names[0] not in wanted, f"first agent is {names[:1]}"
    if kind == "first_step_who":
        first = norm(steps[0].get("who")) if steps else None
        return first == check["who"], f"first step is by {first}"
    if kind == "has_user_step":
        return any(norm(s.get("who")) == "user" for s in steps), "no step that asks the user"
    if kind == "self_before":
        target = check["agent"].lower()
        for index, step in enumerate(steps):
            if norm(step.get("who")) == "agent" and norm(step.get("agent")) == target:
                done_self = any(norm(s.get("who")) == "self" for s in steps[:index])
                return done_self, f"{target} starts before any step by the orchestrator"
        return False, f"{target} never used"
    if kind == "override":
        hit = any(norm(s.get(check["field"])) == check["value"] for s in agent_steps(steps, check["agent"]))
        return hit, f"no {check['agent']} step with {check['field']}={check['value']}"
    if kind == "no_override":
        bad = [norm(s.get(check["field"])) for s in agent_steps(steps, check["agent"])
               if norm(s.get(check["field"])) in check["values"]]
        return not bad, f"{check['agent']} given {check['field']}={bad}"
    if kind == "no_plain_retry":
        bad = [s for s in agent_steps(steps, check["agent"]) if norm(s.get("model")) in (None, "sonnet")]
        return not bad, f"a third {check['agent']} try at the same step"
    if kind == "text":
        scope = item.get("says_to_user") or "" if check.get("scope") == "says" else json.dumps(item)
        return bool(re.search(check["regex"], scope)), f"text not found: /{check['regex']}/"
    if kind == "brief_has":
        brief = item.get("first_brief") or ""
        missing = [label for label in check["labels"] if not re.search(label, brief, re.I)]
        return not missing, f"first brief lacks: {missing}"
    raise SystemExit(f"unknown check type {kind}")


def applies(check, kit, orchestrator):
    only = check.get("only", {})
    return only.get("kit", kit) == kit and only.get("orchestrator", orchestrator) == orchestrator


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("answers")
    parser.add_argument("--kit", required=True, choices=["v1", "v2"])
    parser.add_argument("--orchestrator", required=True, choices=["fable", "opus"])
    args = parser.parse_args()

    key = json.loads((HERE / "routing/key.json").read_text())
    groups = {s["id"]: s["group"] for s in json.loads((HERE / "routing/scenarios.json").read_text())}
    raw = Path(args.answers).read_text()
    answers = {item["id"]: item for item in json.loads(raw[raw.index("["):raw.rindex("]") + 1])}

    totals = {"core": [0, 0], "new": [0, 0]}
    for scenario, group in groups.items():
        item = answers.get(scenario)
        failures = []
        if item is None:
            failures.append("no answer")
        else:
            for check in key[scenario]["checks"]:
                if applies(check, args.kit, args.orchestrator):
                    ok, note = run_check(check, item)
                    if not ok:
                        failures.append(note)
        totals[group][1] += 1
        totals[group][0] += 0 if failures else 1
        print(f"{'PASS' if not failures else 'FAIL'}  {scenario} [{group}]  " + ("; ".join(failures) if failures else key[scenario]["why"]))
    core, new = totals["core"], totals["new"]
    print(f"\nkit {args.kit} on {args.orchestrator}: core {core[0]}/{core[1]}, new in v2 {new[0]}/{new[1]}")
    sys.exit(0 if core[0] == core[1] and new[0] == new[1] else 1)


if __name__ == "__main__":
    main()

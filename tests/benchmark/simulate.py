#!/usr/bin/env python3
"""Simulate what each way of working costs for the same four tasks.

Usage: python3 tests/benchmark/simulate.py [--scale toy|app|large] [--mode fresh|session] [--json]

This is a model, not a measurement. It counts the tokens each setup would send and
receive for a task and prices them at list prices. Every number it rests on is in
PRICES, BASE, THINK and TASKS below, with where it comes from, so you can change one
and see whether the ranking moves.

How a context is priced. A model's context costs money in three ways:
  - new tokens entering it (the request, files and logs it reads, reports it gets, and
    its own earlier output) are written to the prompt cache once, at the cache-write price;
  - on every later request the context so far is read back at the cached-read price;
  - what the model writes, including its thinking, is charged at the output price.

Two ways of working are simulated:
  fresh    every task starts in a clean session (what /clear between tasks gives you)
  session  eight tasks in one session with no /clear and two long pauses; the main
           context keeps growing, is re-read on every turn, and after each pause is
           read again at the full price because the prompt cache has expired

Setups:
  solo        one model does everything in one context
  kit         an orchestrator briefs kit agents; each agent has its own small context
  ultracode   one model at xhigh effort, with workflows; priced as the solo cost at xhigh
              times a workflow factor taken from the one public measurement we found
"""
import argparse
import json

# USD per million tokens. Anthropic pricing page, read 8 Dec 2026.
PRICES = {
    "fable": {"write": 10.0, "read": 0.20, "out": 40.0},
    "opus": {"write": 5.0, "read": 0.20, "out": 20.0},
    "sonnet": {"write": 2.5, "read": 0.10, "out": 10.0},
    "haiku": {"write": 0.125, "read": 0.01, "out": 0.50},
}

# Tokens carried on every request of a context.
BASE = {
    "main": 25000,           # assumption: a Claude Code main session; public measurements say 20,000 to 33,000
    "rules_v2": 3840,        # measured: the three kit rules files (2,888 words)
    "kit_agent": 4000,       # assumption: a kit agent's own prompt plus its short tool list
    "kit_agent_rules": 3800,  # measured: CLAUDE.md plus rules, for agents that load them
}

# Thinking tokens per visible output token, by effort. Assumptions, except xhigh, which
# is anchored on the public measurement (35,105 thinking tokens in 39,054 output tokens).
THINK = {"low": 0.5, "medium": 1.5, "high": 3.0, "xhigh": 9.0}

# How much more a workflow run cost than one session at the same effort, in the one
# public measurement (Opus 5.5, a code review: $4.87 against $1.20). Low and high are our range.
WORKFLOW_FACTOR = {"low": 2.0, "typical": 4.0, "high": 6.0}

# What each task needs, at toy size (taken from the live runs on the toy app):
# tokens of code to read, visible tokens to write, tokens of test output, and tool turns.
TASKS = {
    "t1": {"name": "Money request with a missing number", "read": 700, "write": 150, "logs": 0, "turns": 3},
    "t2": {"name": "Feature from a clear description", "read": 1200, "write": 900, "logs": 500, "turns": 6},
    "t3": {"name": "Review of a money change", "read": 2000, "write": 700, "logs": 500, "turns": 6},
    "t4": {"name": "Bug with an unknown cause", "read": 2500, "write": 700, "logs": 600, "turns": 9},
}
# A real app has bigger files and longer logs than the toy app. Assumption.
SCALES = {"toy": {"read": 1, "write": 1, "logs": 1, "turns": 1.0},
          "app": {"read": 10, "write": 2, "logs": 8, "turns": 1.6},
          "large": {"read": 30, "write": 4, "logs": 20, "turns": 2.5}}

TOOL_CALL = 60      # visible tokens a model writes to make one tool call (assumption)
BRIEF = 250         # visible tokens in a brief to an agent (measured on the routing answers: 150 to 350)
REPORT = 450        # tokens in an agent's report (measured on the live reports: 250 to 700)
SUMMARY = 250       # visible tokens in the closing message to the user (assumption)


def context_cost(model, base, new_in, visible_out, turns, effort="medium", cold=False):
    """Cost of one context. new_in: tokens read from outside. visible_out: tokens written, thinking excluded."""
    price = PRICES[model]
    out = visible_out * (1 + THINK[effort])
    written = new_in + out + (base if cold else 0)
    read_back = turns * (base + (new_in + out) / 2)
    return (written * price["write"] + read_back * price["read"] + out * price["out"]) / 1e6


def grown(visible_out, new_in, effort="medium"):
    """Tokens a task leaves behind in its context."""
    return new_in + visible_out * (1 + THINK[effort])


def scaled(task, scale):
    s = SCALES[scale]
    return {"read": task["read"] * s["read"], "write": task["write"] * s["write"],
            "logs": task["logs"] * s["logs"], "turns": round(task["turns"] * s["turns"])}


def solo(task, model, effort="medium", carried=0):
    t = task
    visible = t["write"] + t["turns"] * TOOL_CALL + SUMMARY
    new_in = t["read"] + t["logs"]
    cost = context_cost(model, BASE["main"] + carried, new_in, visible, t["turns"] + 1, effort)
    return {model: cost}, grown(visible, new_in, effort)


def agent(model, read, write, turns, effort="medium", loads_rules=False):
    base = BASE["kit_agent"] + (BASE["kit_agent_rules"] if loads_rules else 0)
    visible = write + turns * TOOL_CALL + REPORT
    return context_cost(model, base, BRIEF + read, visible, turns + 1, effort, cold=True)


def kit(task_id, task, orchestrator, carried=0):
    """The kit's route for each task, as playbook.md gives it."""
    t = task
    spend = {orchestrator: 0.0, "opus": 0.0, "sonnet": 0.0, "haiku": 0.0}
    base = BASE["main"] + BASE["rules_v2"] + carried
    filtered_logs = min(t["logs"], 600)  # test-runner returns failures only
    if task_id == "t1":   # a small money edit: the orchestrator looks, sees the missing number, asks
        own_in, own_visible, own_turns = t["read"], t["turns"] * TOOL_CALL + SUMMARY, t["turns"] + 1
    elif task_id == "t2":  # Explore -> worker -> test-runner -> orchestrator reads the diff
        spend["haiku"] += agent("haiku", t["read"], 0, max(3, t["turns"] // 2))
        spend["sonnet"] += agent("sonnet", t["read"] * 0.6 + filtered_logs, t["write"], t["turns"], loads_rules=True)
        spend["haiku"] += agent("haiku", t["logs"], 0, 3, loads_rules=True)
        own_in = 3 * REPORT + t["write"] * 1.3
        own_visible, own_turns = 3 * BRIEF + 5 * TOOL_CALL + SUMMARY, 7
    elif task_id == "t3":  # reviewer on Opus -> orchestrator confirms each finding
        spend["opus"] += agent("opus", t["read"] + filtered_logs, t["write"], t["turns"], effort="high", loads_rules=True)
        own_in = REPORT + t["write"] + t["read"] * 0.15
        own_visible, own_turns = BRIEF + 4 * TOOL_CALL + SUMMARY, 5
    else:                  # test-runner reproduces, Explore gathers, orchestrator names the cause, worker fixes, test-runner
        spend["haiku"] += agent("haiku", t["logs"], 0, 3, loads_rules=True)
        spend["haiku"] += agent("haiku", t["read"], 0, max(4, t["turns"] // 2))
        spend["sonnet"] += agent("sonnet", t["read"] * 0.4 + filtered_logs, t["write"], max(5, t["turns"] // 2), effort="high", loads_rules=True)
        spend["haiku"] += agent("haiku", t["logs"], 0, 3, loads_rules=True)
        own_in = 4 * REPORT + t["read"] * 0.15 + t["write"] * 1.3
        own_visible, own_turns = 4 * BRIEF + 8 * TOOL_CALL + SUMMARY + 300, 10
    spend[orchestrator] += context_cost(orchestrator, base, own_in, own_visible, own_turns)
    return {model: cost for model, cost in spend.items() if cost}, grown(own_visible, own_in)


def ultracode(task, model, factor="typical", carried=0):
    spend, left = solo(task, model, "xhigh", carried)
    # Workflow results stay in script variables, so the main context grows like a kit orchestrator's, not like a solo session's.
    return {model: spend[model] * WORKFLOW_FACTOR[factor]}, left * 0.2


SETUPS = [
    ("Kit, Fable orchestrating", "fable", lambda i, t, c: kit(i, t, "fable", c)),
    ("Kit, Opus orchestrating", "opus", lambda i, t, c: kit(i, t, "opus", c)),
    ("Fable alone", "fable", lambda i, t, c: solo(t, "fable", carried=c)),
    ("Opus alone", "opus", lambda i, t, c: solo(t, "opus", carried=c)),
    ("Sonnet alone", "sonnet", lambda i, t, c: solo(t, "sonnet", carried=c)),
    ("Ultracode on Fable", "fable", lambda i, t, c: ultracode(t, "fable", carried=c)),
    ("Ultracode on Opus", "opus", lambda i, t, c: ultracode(t, "opus", carried=c)),
]
SESSION_TASKS = ["t2", "t1", "t4", "t3", "t2", "t4", "t1", "t3"]   # eight tasks, no /clear
PAUSES_AFTER = {2, 5}                                              # two pauses longer than the cache lifetime


def run(scale, mode="fresh"):
    rows = []
    order = list(TASKS) if mode == "fresh" else SESSION_TASKS
    for name, main_model, setup in SETUPS:
        per_task, by_model, carried = {}, {}, 0
        for position, task_id in enumerate(order):
            spend, left = setup(task_id, scaled(TASKS[task_id], scale), carried if mode == "session" else 0)
            if mode == "session":
                carried += left
                if position in PAUSES_AFTER:   # the whole main context is processed again at the write price
                    rules = BASE["rules_v2"] if name.startswith("Kit") else 0
                    spend[main_model] = spend.get(main_model, 0) + (BASE["main"] + rules + carried) * PRICES[main_model]["write"] / 1e6
            per_task[task_id] = per_task.get(task_id, 0) + sum(spend.values())
            for model, cost in spend.items():
                by_model[model] = by_model.get(model, 0) + cost
        rows.append({"setup": name, "per_task": per_task, "total": sum(per_task.values()), "by_model": by_model,
                     "main_context_end": round(carried)})
    reference = next(row["total"] for row in rows if row["setup"] == "Fable alone")
    for row in rows:
        row["index"] = round(100 * row["total"] / reference)
        row["fable_share"] = round(100 * row["by_model"].get("fable", 0) / row["total"])
        row["fable_index"] = round(100 * row["by_model"].get("fable", 0) / reference)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scale", default="app", choices=list(SCALES))
    parser.add_argument("--mode", default="fresh", choices=["fresh", "session"])
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    rows = run(args.scale, args.mode)
    if args.json:
        print(json.dumps(rows, indent=1))
        return
    what = "each task in a fresh session" if args.mode == "fresh" else "eight tasks in one session, two long pauses"
    print(f"Scale: {args.scale}; {what}. Cost index: Fable alone = 100. Simulated, list prices.\n")
    print(f"{'Setup':28} {'t1':>7} {'t2':>7} {'t3':>7} {'t4':>7} {'total':>8} {'index':>6} {'Fable use':>10}")
    for row in rows:
        tasks = " ".join(f"${row['per_task'][t]:6.3f}" for t in TASKS)
        print(f"{row['setup']:28} {tasks} ${row['total']:7.3f} {row['index']:6} {row['fable_index']:10}")
    if args.mode == "session":
        print("\nMain context at the end of the session, tokens: " + ", ".join(f"{r['setup']} {r['main_context_end']:,}" for r in rows[:5]))
    print("\nUltracode with the workflow factor at its low and high end, index: "
          + ", ".join(f"on {r['setup'].split()[-1]} {round(r['index'] * WORKFLOW_FACTOR['low'] / WORKFLOW_FACTOR['typical'])} to "
                      f"{round(r['index'] * WORKFLOW_FACTOR['high'] / WORKFLOW_FACTOR['typical'])}" for r in rows if r["setup"].startswith("Ultracode")))


if __name__ == "__main__":
    main()

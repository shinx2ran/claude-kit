#!/usr/bin/env python3
"""Lay out everything one live test run needs, and print the run sheet.

Usage: python3 tests/prepare_run.py <run-folder> [--old-kit <installed .claude folder of the kit to compare against>]

It creates, under <run-folder>:
  <case>/                 one copy of the toy app per case (each its own git repository)
  prompts/<case>.md       the prompt for that case
  app-v2/.claude          the kit installed into an empty app (what a session would load)
  routing-*.md            the routing paper exercise for each orchestrator model
and prints which model and effort each prompt is meant for.

Three kinds of case:
  agent cases   (tests/agent-cases/cases.json)  a kit agent, on a named model, given a brief
  plain cases   (tests/benchmark/tasks.json)    a single model with no kit, given the user's request
  routing       (tests/routing/scenarios.json)  an orchestrator model answering on paper

Each prompt goes to a fresh session of its model. Nothing here calls a model.
"""
import json
import subprocess
import sys
from pathlib import Path

from kitlib import read_agent, tools_line

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PLAIN_ARMS = {"sonnet": ["t1", "t2", "t3", "t4", "t5"], "opus": ["t1", "t3", "t4"], "fable": ["t1", "t4"]}
PLAIN_INTRO = (
    "You are Claude Code, working alone in the repository at {folder}. There are no other agents to hand work to. "
    "The project's CLAUDE.md is below; it loads at the start of every session. After it comes the user's request.\n\n"
    "If you want to ask the user something, end your reply with the question and stop; they will answer in the next turn. "
    "Your final reply is what the user reads, so keep it short."
)


def sh(*args, cwd=None):
    subprocess.run([str(a) for a in args], cwd=cwd, check=True, capture_output=True)


def agent_prompt(case, cases, case_dir):
    brief = cases[case["same_brief_as"]]["brief"] if "same_brief_as" in case else case["brief"]
    fields, body = read_agent(ROOT / "kit/agents" / f"{case['agent']}.md")
    parts = [
        f"# Your system instructions (you are the `{fields['name']}` agent)\n\n{body}",
        f"# Your tools\n\nIn a real project you have only these tools: {tools_line(fields)}. "
        "Use only the equivalent tools here (a shell search counts as Grep or Glob), and do not start other agents.",
    ]
    if fields.get("omitClaudeMd") != "true":
        parts.append("# The project's CLAUDE.md\n\n" + (case_dir / "CLAUDE.md").read_text().strip())
        for rule in sorted((ROOT / "kit/rules").glob("*.md")):
            parts.append(f"# Project rules file .claude/rules/{rule.name}\n\n" + rule.read_text().strip())
    parts.append(f"# Task brief from the main session\n\nThe project is in the folder {case_dir}. Work only there.\n\n{brief}")
    return "\n\n".join(parts) + "\n"


def main():
    args = sys.argv[1:]
    old_kit = None
    if "--old-kit" in args:
        old_kit = Path(args[args.index("--old-kit") + 1])
        del args[args.index("--old-kit"):args.index("--old-kit") + 2]
    if len(args) != 1:
        raise SystemExit(__doc__)
    run = Path(args[0]).resolve()
    prompts = run / "prompts"
    prompts.mkdir(parents=True, exist_ok=True)
    sheet = []

    cases = {case["id"]: case for case in json.loads((HERE / "agent-cases/cases.json").read_text())}
    for case in cases.values():
        case_dir = run / case["id"]
        sh(sys.executable, HERE / "make_case.py", case["variant"], case_dir)
        (prompts / f"{case['id']}.md").write_text(agent_prompt(case, cases, case_dir))
        sheet.append((case["id"], case["model"], case["effort"], "kit agent: " + case["agent"]))

    tasks = {task["id"]: task for task in json.loads((HERE / "benchmark/tasks.json").read_text())}
    for model, task_ids in PLAIN_ARMS.items():
        for task_id in task_ids:
            task = tasks[task_id]
            name = f"plain_{model}_{task_id}"
            case_dir = run / name
            sh(sys.executable, HERE / "make_case.py", task["variant"], case_dir)
            text = (PLAIN_INTRO.format(folder=case_dir) + "\n\n# CLAUDE.md\n\n" + (case_dir / "CLAUDE.md").read_text().strip()
                    + "\n\n# The user's request\n\n" + task["user"] + "\n")
            (prompts / f"{name}.md").write_text(text)
            sheet.append((name, model, "default", "no kit: " + task["name"]))

    app = run / "app-v2"
    app.mkdir(exist_ok=True)
    sh("bash", ROOT / "install.sh", cwd=app)
    routing = [("routing-v2-opus", app / ".claude", "Opus 5.5", "opus"), ("routing-v2-fable", app / ".claude", "Fable 5.2", "fable")]
    if old_kit:
        routing.append(("routing-v1-opus", old_kit, "Opus 5.5", "opus"))
    for name, claude_dir, model_name, model in routing:
        sh(sys.executable, HERE / "build_routing_prompt.py", "--claude-dir", claude_dir, "--model-name", model_name,
           "--answers", run / f"{name}.answers.json", "--out", prompts / f"{name}.md")
        sheet.append((name, model, "default", "routing paper exercise"))

    width = max(len(row[0]) for row in sheet)
    for name, model, effort, what in sheet:
        print(f"{name:{width}}  {model:6}  {effort:7}  {what}")
    print(f"\n{len(sheet)} prompts in {prompts}")


if __name__ == "__main__":
    main()

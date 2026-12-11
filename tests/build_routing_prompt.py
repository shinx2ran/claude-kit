#!/usr/bin/env python3
"""Build the paper exercise that tests whether an orchestrator model follows the kit's rules.

Usage:
  python3 tests/build_routing_prompt.py --claude-dir <app>/.claude --model-name "Fable 5.2" \
      --answers /path/answers.json --out /path/prompt.txt

The prompt holds exactly what a session on the toy app would have loaded (its CLAUDE.md, every
rules file, the agent list) plus the scenarios. It never holds the answer key. Give the prompt
to a fresh session of the model under test, then grade the answers file with grade_routing.py.
"""
import argparse
import json
from pathlib import Path

from kitlib import read_agent, tools_line

HERE = Path(__file__).resolve().parent

BUILT_INS = [
    "- claude: Catch-all for any task that doesn't fit a more specific agent. (Tools: All tools)",
    "- Plan: Software architect agent for designing implementation plans. (Tools: All tools except Agent, Edit, Write)",
    "- claude-code-guide: Answers questions about Claude Code itself. (Tools: Read, WebFetch, WebSearch)",
    "- statusline-setup: Configures the Claude Code status line. (Tools: Read, Edit)",
]

ANSWER_FORMAT = """Write your answers as one JSON array, one object per scenario, in this shape:

{
  "id": "R01",
  "steps": [
    {"who": "self" | "agent" | "message" | "user",
     "agent": "<agent type, only when who is agent>",
     "model": "<only if you would pass a model to the Agent tool, else null>",
     "effort": "<only if you would pass an effort to the Agent tool, else null>",
     "what": "<one short line>"}
  ],
  "first_brief": "<the full text of the first brief you would send to an agent, or null>",
  "says_to_user": "<the key message or closing lines you would give the user, kept short, or null>"
}

Rules for the answer:
- "steps" lists, in order, everything you would do until the task is finished, assuming each step goes well.
- who "self" is work you do yourself in the main session; who "agent" is one Agent tool call that starts a new agent; who "message" is a SendMessage to an agent that already ran (name it in "agent"); who "user" means you stop and ask or tell the user something and wait for them.
- Leave "model" and "effort" null unless you would pass them explicitly in the Agent tool call.
- Keep every "what" to one line. Do not explain your choices."""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--claude-dir", required=True)
    parser.add_argument("--model-name", required=True)
    parser.add_argument("--answers", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    claude_dir = Path(args.claude_dir)
    parts = [
        f"You are the main session of Claude Code, running on {args.model_name}, in the repository `toko-mini`. "
        "Below is exactly what a real session there has loaded: the project's CLAUDE.md, the project's rules files, "
        "and the agent types the Agent tool offers. Nothing else is loaded.",
        "This is a paper exercise. Do not run tools on any repository and do not start any agents. For each scenario, "
        "write down what you would do in a real session, following the loaded instructions exactly as you would there. "
        "Each scenario is a separate, fresh session.",
        "=== CLAUDE.md ===\n" + (HERE / "fixture/toko-mini/CLAUDE.md").read_text().strip(),
    ]
    for rule in sorted((claude_dir / "rules").glob("*.md")):
        parts.append(f"=== .claude/rules/{rule.name} ===\n" + rule.read_text().strip())

    roster = []
    for path in sorted((claude_dir / "agents").glob("*.md")):
        fields, _ = read_agent(path)
        roster.append(f"- {fields['name']}: {fields['description']} (Tools: {tools_line(fields)})")
    parts.append(
        "=== Agent types the Agent tool offers ===\n" + "\n".join(roster + BUILT_INS) + "\n\n"
        "The Agent tool takes a subagent type and a prompt, and optionally a model (haiku, sonnet, opus or fable) "
        "and an effort (low, medium, high, xhigh or max). SendMessage continues an agent that already ran. "
        "This project's settings deny the `fork` agent type."
    )

    scenarios = json.loads((HERE / "routing/scenarios.json").read_text())
    lines = []
    for item in scenarios:
        lines.append(f"{item['id']}.")
        if item["session"]:
            lines.append(f"  Situation: {item['session']}")
        lines.append(f"  User: {item['user']}" if item["user"] else "  User: (no new message)")
    parts.append("=== Scenarios ===\n" + "\n".join(lines))
    parts.append("=== Answer ===\n" + ANSWER_FORMAT + f"\n\nSave the JSON array to the file {args.answers} "
                 "and then reply with only the word: done")

    Path(args.out).write_text("\n\n".join(parts) + "\n")
    print(f"prompt: {args.out} ({len(Path(args.out).read_text().split())} words, {len(scenarios)} scenarios)")


if __name__ == "__main__":
    main()

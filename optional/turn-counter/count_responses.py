#!/usr/bin/env python3
"""Tell a subagent how many responses it has used, near the end of its run.

Not tested in a live session. Written from the Claude Code hooks documentation as it
read on 12 December 2026. See docs/REFERENCE.md, "Not tested yet", before you rely on it.

How it is meant to work: a PostToolBatch hook runs once after the tool calls of one model
response have finished, before the next request to the model. This script counts those
runs per subagent and, in the last few, returns a line of context that the model reads.

Use, in an agent file's frontmatter (the number is that agent's maxTurns):

    hooks:
      PostToolBatch:
        - hooks:
            - type: command
              command: 'python3 "${CLAUDE_PROJECT_DIR}"/.claude/hooks/count_responses.py 30'

If the hook input carries no agent_id, the script does nothing, so it can never warn the
wrong agent. Any error also ends quietly: a broken counter must not break a review.
"""
import json
import os
import re
import sys
import tempfile

WARN_LAST = 5  # warn during the last five responses


def main():
    limit = int(sys.argv[1])
    data = json.load(sys.stdin)
    agent_id = data.get("agent_id")
    if not agent_id:
        return
    folder = os.path.join(tempfile.gettempdir(), "claude-kit-responses")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, re.sub(r"[^A-Za-z0-9_-]", "_", str(agent_id)))
    try:
        with open(path) as handle:
            used = int(handle.read().strip() or 0)
    except (OSError, ValueError):
        used = 0
    used += 1
    with open(path, "w") as handle:
        handle.write(str(used))
    if used >= limit - WARN_LAST:
        left = max(limit - used, 0)
        message = (f"Response {used} of {limit}. You have about {left} left. Stop reading and write your report "
                   "now, in the format your instructions give. List what you did not reach.")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolBatch", "additionalContext": message}}))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 - see the docstring: fail quietly
        pass

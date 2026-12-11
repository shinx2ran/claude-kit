#!/usr/bin/env python3
"""Static check of claude-kit. No model is run; this costs nothing.

Usage: python3 tests/check_kit.py [--root <kit repository>]

It checks the things that must stay true for the kit to do its job:
every agent sits on the model its seat calls for, no agent can run on the
orchestrator's model or start other agents, the rules and the agent files agree,
the scenario guide and the branch guide are there, and the installer works.
Exit code 0 means every check passed.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kitlib import read_agent, split_list  # noqa: E402

# The seat each agent holds. Change a seat here and in the agent file together, on purpose.
SEATS = {
    "Explore": ("haiku", "medium"),
    "test-runner": ("haiku", "medium"),
    "repeater": ("haiku", "low"),
    "docs-researcher": ("sonnet", "medium"),
    "worker": ("sonnet", "medium"),
    "reviewer": ("sonnet", "high"),
    "breaker": ("opus", "high"),
    "general-purpose": ("sonnet", "medium"),
}
OPTIONAL_SEATS = {"db-agent": ("opus", "high")}
READ_ONLY = {"Explore", "test-runner", "reviewer", "docs-researcher"}
EDIT_TOOLS = {"Edit", "Write", "NotebookEdit"}
KNOWN_FIELDS = {
    "name", "description", "tools", "disallowedTools", "model", "permissionMode", "maxTurns",
    "autoCompactWindow", "skills", "mcpServers", "hooks", "memory", "background", "omitClaudeMd",
    "effort", "isolation", "color", "initialPrompt", "experimental",
}
EFFORTS = {"low", "medium", "high", "xhigh", "max"}
RULE_FILES = ["model-routing.md", "playbook.md", "branch-work.md"]
REQUIRED = [
    "README.md", "install.sh", "docs/REFERENCE.md", "kit/VERSION", "kit/settings.json",
    "kit/templates/project-CLAUDE.md", "optional/db-agent.md",
    *[f"kit/rules/{name}" for name in RULE_FILES],
]
PLAYBOOK_JOBS = [
    "question about the code", "small edit", "new feature", "bug, cause unknown", "bug, cause known",
    "same change in many places", "refactor", "money or stock logic", "database change",
    "library or framework", "failing build", "review of existing code", "large job", "login, permissions", "no tests",
    "branches, commits",
]
BRANCH_RULES = {
    "work on a task branch, not the default branch": r"never directly on the default branch",
    "commit and push often, unfinished work included": r"(?i)commit and push often[^\n]*WIP",
    "look for work left behind before starting": r"(?i)look for work that was left behind",
    "an empty default branch gets a first commit": r"(?i)default branch is empty",
    "undo a merge that broke the live app": r"(?i)revert pull request",
    "open a pull request": r"(?i)open a pull request",
    "merge only when the user says so": r"(?i)merge only when the user says so",
    "always say where the work is": r"Where: branch",
    "no force-push": r"(?i)never force-push",
    "subagents never touch git": r"(?i)if you are a subagent:\*\* never commit",
    "the project's own git rules win": r"(?i)those win",
}
WRONG_ORCHESTRATOR = [
    r"(?i)sonnet runs the session", r"(?i)mode b\b", r"(?i)/model sonnet", r"(?i)/model haiku",
    r"(?i)main session runs on sonnet",
]
SHOUTING = re.compile(r"\b(IMPORTANT|CRITICAL|MUST|NEVER|ALWAYS|DO NOT|WARNING)\b")

results = []


def check(name, problems):
    problems = [p for p in problems if p]
    results.append((name, problems))


def agent_files(root):
    return sorted((root / "kit/agents").glob("*.md"))


def load_agents(root):
    agents, problems = {}, []
    for path in agent_files(root) + [root / "optional/db-agent.md"]:
        if not path.exists():
            continue
        try:
            fields, body = read_agent(path)
        except ValueError as error:
            problems.append(str(error))
            continue
        agents[fields.get("name", path.stem)] = (fields, body, path)
    return agents, problems


def table_rows(text):
    """Cells of every markdown table row, as lists of stripped strings."""
    rows = []
    for line in text.splitlines():
        if line.startswith("|") and not re.match(r"^\|[\s:|-]+\|$", line):
            rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return rows


def seat_in_table(rows, agent):
    """(model, effort) that a table gives for an agent, or None."""
    for cells in rows:
        if len(cells) >= 2 and re.sub(r"[`*]", "", cells[0]).split(" ")[0] == agent:
            match = re.match(r"(\w+)\s*·\s*(\w+)", cells[1])
            if match:
                return match.group(1).lower(), match.group(2).lower()
    return None


def check_files(root):
    check("C01 required files are present", [f"missing {p}" for p in REQUIRED if not (root / p).exists()]
          + [f"missing kit/agents file for {name}" for name in SEATS
             if not any(read_agent(p)[0].get("name") == name for p in agent_files(root))])


def check_agents(root, agents, load_problems):
    check("C02 agent files have valid frontmatter and only known fields", load_problems + [
        f"{path.name}: unknown field '{key}'" for fields, _, path in agents.values() for key in fields
        if key not in KNOWN_FIELDS
    ] + [f"{path.name}: needs name and description" for fields, _, path in agents.values()
         if not fields.get("name") or not fields.get("description")])

    seat_problems, model_problems = [], []
    for name, (model, effort) in {**SEATS, **OPTIONAL_SEATS}.items():
        if name not in agents:
            continue
        fields = agents[name][0]
        if (fields.get("model"), fields.get("effort")) != (model, effort):
            seat_problems.append(f"{name}: is {fields.get('model')} · {fields.get('effort')}, seat says {model} · {effort}")
    for name, (fields, _, _) in agents.items():
        if fields.get("model") not in {"haiku", "sonnet", "opus"}:
            model_problems.append(f"{name}: model is '{fields.get('model')}', so it would run on or default to the orchestrator's model")
        if fields.get("effort") not in EFFORTS:
            model_problems.append(f"{name}: effort is '{fields.get('effort')}'")
    check("C03 every agent sits on the model and effort of its seat", seat_problems)
    check("C04 no agent runs on the orchestrator's model", model_problems)

    spawn, edits, report = [], [], []
    for name, (fields, body, _) in agents.items():
        tools, blocked = split_list(fields.get("tools")), split_list(fields.get("disallowedTools"))
        if ("Agent" in tools) or (not tools and "Agent" not in blocked):
            spawn.append(f"{name} could start other agents")
        if name in READ_ONLY and (not tools or EDIT_TOOLS & set(tools)):
            edits.append(f"{name} must be read-only but can edit files")
        if name == "breaker" and (not tools or {"Edit", "NotebookEdit"} & set(tools)):
            edits.append("breaker may create throwaway files but must not have an edit tool")
        if "Report" not in body:
            report.append(f"{name}: no report format")
        elif not re.search(r"(?i)under \d+ lines|at most \d+|up to \d+|one per line|one line", body):
            report.append(f"{name}: report has no length limit")
    check("C05 no agent can start other agents", spawn)
    check("C06 read-only agents cannot edit files", edits)
    check("C07 agents with every tool cannot use connectors (so they cannot reach a live database that way)",
          [f"{name} does not block mcp__*" for name in ("worker", "general-purpose")
           if "mcp__*" not in split_list(agents.get(name, ({}, "", None))[0].get("disallowedTools"))])
    check("C08 every agent has a bounded report format", report)
    limits = []
    for name, (fields, body, _) in agents.items():
        stated = re.search(r"Your run ends after (\d+) responses", body)
        if fields.get("maxTurns") and (not stated or stated.group(1) != fields["maxTurns"]):
            limits.append(f"{name}: maxTurns is {fields['maxTurns']} but its text says {stated.group(1) if stated else 'nothing'}")
        if not fields.get("maxTurns") and stated:
            limits.append(f"{name}: text states a limit but the file sets no maxTurns")
    for name in ("worker", "general-purpose"):
        if name in agents and agents[name][0].get("maxTurns"):
            limits.append(f"{name} must have no turn limit (most real worker runs need more than 30 responses)")
    check("C21 each agent is told its own response limit, and it matches maxTurns", limits)


def check_rules(root, agents):
    rules_dir = root / "kit/rules"
    size, notes = [], []
    words = 0
    for name in RULE_FILES:
        path = rules_dir / name
        if not path.exists():
            continue
        text = path.read_text()
        words += len(text.split())
        if len(text.splitlines()) > 200:
            size.append(f"{name}: {len(text.splitlines())} lines (limit 200)")
        if "If you are a subagent" not in "\n".join(text.splitlines()[:6]):
            notes.append(f"{name}: no note for subagents in the first lines")
    if words > 3200:
        size.append(f"rules total {words} words (budget 3200)")
    extra = [p.name for p in rules_dir.glob("*.md") if p.name not in RULE_FILES]
    check("C09 rules files are short enough to be followed, and tell subagents what applies to them",
          size + notes + [f"unexpected rules file {name}" for name in extra])

    routing = (rules_dir / "model-routing.md").read_text() if (rules_dir / "model-routing.md").exists() else ""
    rows = table_rows(routing)
    agree = []
    for name, (fields, _, _) in agents.items():
        seat = seat_in_table(rows, name)
        if seat is None:
            agree.append(f"model-routing.md has no table row for {name}")
        elif seat != (fields.get("model"), fields.get("effort")):
            agree.append(f"model-routing.md says {name} is {seat[0]} · {seat[1]}, its file says {fields.get('model')} · {fields.get('effort')}")
    for cells in rows:
        if len(cells) >= 2 and re.match(r"\w+\s*·\s*\w+", cells[1]) and not cells[1].lower().startswith("model"):
            listed = re.sub(r"[`*]", "", cells[0]).split(" ")[0]
            if listed not in agents:
                agree.append(f"model-routing.md lists an agent that has no file: {listed}")
    check("C10 rules and agent files agree on who exists and which model each uses", agree)

    readme = (root / "README.md").read_text() if (root / "README.md").exists() else ""
    readme_rows = table_rows(readme)
    readme_problems = []
    for name, (fields, _, _) in agents.items():
        seat = seat_in_table(readme_rows, name)
        if seat is None:
            readme_problems.append(f"README has no row for {name}")
        elif seat != (fields.get("model"), fields.get("effort")):
            readme_problems.append(f"README says {name} is {seat[0]} · {seat[1]}, its file says {fields.get('model')} · {fields.get('effort')}")
    check("C11 README agent table matches the agent files", readme_problems)

    seat_problems = []
    if "Only Fable or Opus may be the orchestrator" not in routing:
        seat_problems.append("model-routing.md does not state that only Fable or Opus may orchestrate")
    for path in [root / "README.md", root / "docs/REFERENCE.md", *rules_dir.glob("*.md")]:
        if path.exists():
            for pattern in WRONG_ORCHESTRATOR:
                if re.search(pattern, path.read_text()):
                    seat_problems.append(f"{path.relative_to(root)} still describes a Sonnet or Haiku orchestrator: /{pattern}/")
    check("C12 the orchestrator seat is Fable or Opus only, everywhere", seat_problems)

    shouting = []
    for path in [*rules_dir.glob("*.md"), *agent_files(root)]:
        found = sorted(set(SHOUTING.findall(path.read_text())))
        if found:
            shouting.append(f"{path.name}: {found}")
    check("C13 no shouting (all-caps emphasis makes current models over-apply a rule)", shouting)

    turn_rules = {
        "a stop at the limit is not a failure": r"stops at its response limit has not failed",
        "no budgets in briefs": r"(?i)don't put a turn or tool-call budget in a brief",
        "reviews get a commit range": r"(?i)give the commit range, never \"the working tree\"",
        "a fresh agent after about 3 follow-ups": r"(?i)after about 3 follow-ups, start a fresh agent",
        "about 4 questions per Explore brief": r"(?i)about 4 questions at most per brief",
    }
    check("C22 the turn-limit rules are in model-routing.md",
          [f"missing: {rule}" for rule, pattern in turn_rules.items() if not re.search(pattern, routing)])

    playbook = (rules_dir / "playbook.md").read_text().lower() if (rules_dir / "playbook.md").exists() else ""
    branch = (rules_dir / "branch-work.md").read_text() if (rules_dir / "branch-work.md").exists() else ""
    check("C18 the scenario guide covers every kind of job", [f"playbook has no route for: {job}" for job in PLAYBOOK_JOBS if job not in playbook])
    check("C19 the branch guide holds its key rules", [f"branch-work.md lacks: {rule}" for rule, pattern in BRANCH_RULES.items() if not re.search(pattern, branch)])


def check_settings(root):
    problems = []
    try:
        settings = json.loads((root / "kit/settings.json").read_text())
        if "Agent(fork)" not in settings.get("permissions", {}).get("deny", []):
            problems.append("settings.json does not deny Agent(fork)")
    except (OSError, json.JSONDecodeError) as error:
        problems.append(f"settings.json: {error}")
    check("C14 settings are valid and block forks (a fork runs on the orchestrator's model)", problems)


def check_install(root):
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp) / "app"
        (app / ".claude/agents").mkdir(parents=True)
        (app / ".claude/agents/own-agent.md").write_text("---\nname: own-agent\ndescription: the app's own\n---\nhello\n")
        (app / ".claude/settings.json").write_text(json.dumps(
            {"permissions": {"allow": ["Bash(npm test)"], "deny": ["Read(./.env)"]}, "cleanupPeriodDays": 20}))
        for attempt in (1, 2):
            done = subprocess.run(["bash", str(root / "install.sh")], cwd=app, capture_output=True, text=True)
            if done.returncode != 0:
                problems.append(f"install run {attempt} failed: {done.stderr.strip()[-200:]}")
        for source in (root / "kit").rglob("*"):
            if source.is_file() and source.name not in {"settings.json", "VERSION"}:
                target = app / ".claude" / source.relative_to(root / "kit")
                if not target.exists() or target.read_bytes() != source.read_bytes():
                    problems.append(f"not installed correctly: {source.relative_to(root / 'kit')}")
        if not (app / ".claude/agents/own-agent.md").exists():
            problems.append("the app's own agent file was removed")
        version = (root / "kit/VERSION").read_text() if (root / "kit/VERSION").exists() else None
        installed = app / ".claude/kit-version"
        if version is None or not installed.exists() or installed.read_text() != version:
            problems.append("no .claude/kit-version stamp, so an app cannot tell which kit it has")
        try:
            merged = json.loads((app / ".claude/settings.json").read_text())
            deny = merged.get("permissions", {}).get("deny", [])
            if sorted(deny) != ["Agent(fork)", "Read(./.env)"]:
                problems.append(f"settings merge gave deny={deny}")
            if merged.get("permissions", {}).get("allow") != ["Bash(npm test)"] or merged.get("cleanupPeriodDays") != 20:
                problems.append("settings merge lost the app's own settings")
        except json.JSONDecodeError as error:
            problems.append(f"merged settings are not valid JSON: {error}")
    check("C15 the installer works, keeps the app's own files and settings, and is safe to run twice", problems)


def check_template(root):
    path = root / "kit/templates/project-CLAUDE.md"
    text = path.read_text() if path.exists() else ""
    wanted = ["## Stack", "## Commands", "## Throwaway tests for reviewers", "## Where things are", "## Sensitive areas", "## Project rules",
              "## Branches and deploys", "## Done means"]
    check("C16 the project CLAUDE.md template has every section the rules rely on",
          [f"template lacks {section}" for section in wanted if section not in text])


def check_validator(root):
    if not shutil.which("claude"):
        results.append(("C17 Claude Code's own validator accepts the agent files", ["SKIP: claude command not found"]))
        return
    done = subprocess.run(["claude", "plugin", "validate", "--strict", str(root / "kit/agents")],
                          capture_output=True, text=True, timeout=120)
    check("C17 Claude Code's own validator accepts the agent files (strict mode)",
          [] if done.returncode == 0 else [(done.stdout + done.stderr).strip()[-400:]])


def check_tests(root):
    problems = []
    tests = root / "tests"
    try:
        scenarios = json.loads((tests / "routing/scenarios.json").read_text())
        key = json.loads((tests / "routing/key.json").read_text())
        for item in scenarios:
            if item["id"] not in key:
                problems.append(f"scenario {item['id']} has no answer key")
    except (OSError, json.JSONDecodeError) as error:
        problems.append(f"routing scenarios: {error}")
    fixture = tests / "fixture/toko-mini"
    if shutil.which("node") and fixture.exists():
        done = subprocess.run(["node", "--test"], cwd=fixture, capture_output=True, text=True, timeout=120)
        if done.returncode != 0:
            problems.append("the toy app's own tests fail")
    elif not fixture.exists():
        problems.append("toy app missing")
    check("C20 the test material is complete (scenarios have keys, the toy app's tests pass)", problems)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    root = Path(parser.parse_args().root).resolve()

    check_files(root)
    agents, load_problems = load_agents(root)
    check_agents(root, agents, load_problems)
    check_rules(root, agents)
    check_settings(root)
    check_install(root)
    check_template(root)
    check_validator(root)
    check_tests(root)

    failed = 0
    for name, problems in sorted(results):
        skipped = problems and problems[0].startswith("SKIP")
        status = "SKIP" if skipped else ("FAIL" if problems else "PASS")
        failed += status == "FAIL"
        print(f"{status}  {name}")
        for problem in problems:
            print(f"        {problem}")
    print(f"\n{len(results) - failed} of {len(results)} checks passed" + (f", {failed} failed" if failed else ""))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

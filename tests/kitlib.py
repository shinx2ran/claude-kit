"""Small helpers shared by the kit's checks. Standard library only."""
from pathlib import Path


def read_agent(path):
    """Return (frontmatter dict, body text) for one agent file.

    Reads the simple YAML that agent files use: `key: value` lines, with an indented
    block (such as mcpServers) kept as raw text under its key.
    """
    text = Path(path).read_text()
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: no frontmatter")
    head, _, body = text[4:].partition("\n---\n")
    fields, current = {}, None
    for line in head.splitlines():
        if not line.strip():
            continue
        if line[0] in " \t-" and current:
            fields[current] = (fields[current] + "\n" + line).strip()
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"{path}: cannot read frontmatter line {line!r}")
        current = key.strip()
        fields[current] = value.strip().strip('"')
    return fields, body.strip()


def split_list(value):
    return [item.strip() for item in (value or "").split(",") if item.strip()]


def tools_line(fields):
    """How Claude Code describes an agent's tools in the Agent tool's list."""
    if fields.get("tools"):
        return fields["tools"]
    blocked = fields.get("disallowedTools")
    return f"All tools except {blocked}" if blocked else "All tools"

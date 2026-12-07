#!/bin/bash
# Installs or updates claude-kit in the repository you run it from.
# Usage, from the root of an app repository:
#   git clone --depth 1 https://github.com/shinx2ran/claude-kit /tmp/claude-kit && bash /tmp/claude-kit/install.sh
# Then commit the .claude folder on a branch and merge it. The kit is active from the next session.
set -e
KIT="$(cd "$(dirname "$0")" && pwd)/kit"
mkdir -p .claude

# Kit files that an older version installed and this version no longer has.
# Listed here so an update removes them instead of leaving two sets of rules.
RETIRED=""
for old in $RETIRED; do rm -f ".claude/$old"; done

cp -r "$KIT/agents" "$KIT/rules" "$KIT/templates" .claude/
cp "$KIT/VERSION" .claude/kit-version

if [ -f .claude/settings.json ]; then
  # Keep the app's own settings; add the kit's deny rules without duplicates.
  if command -v jq >/dev/null 2>&1; then
    jq -s '.[0] as $a | .[1] as $b | ($a * $b)
           | .permissions.deny = ((($a.permissions.deny // []) + ($b.permissions.deny // [])) | unique)' \
       .claude/settings.json "$KIT/settings.json" > .claude/settings.json.tmp
  else
    python3 - "$KIT/settings.json" > .claude/settings.json.tmp <<'EOF'
import json, sys
app = json.load(open(".claude/settings.json"))
kit = json.load(open(sys.argv[1]))
deny = sorted(set(app.get("permissions", {}).get("deny", []) + kit.get("permissions", {}).get("deny", [])))
for key, value in kit.items():
    if key != "permissions":
        app[key] = value
app.setdefault("permissions", {})["deny"] = deny
json.dump(app, sys.stdout, indent=2)
print()
EOF
  fi
  mv .claude/settings.json.tmp .claude/settings.json
else
  cp "$KIT/settings.json" .claude/settings.json
fi

echo "claude-kit $(cat "$KIT/VERSION") installed into $(pwd)/.claude"
echo "Next: commit the .claude folder on a branch and merge it. The kit is active from the next session."

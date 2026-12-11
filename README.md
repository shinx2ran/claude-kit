# claude-kit

One way of working for every app: a strong model runs the session and decides, and cheaper models do the reading, running and typing. The kit lives **inside each app's repository** (in its `.claude` folder), so it works in cloud sessions from an iPad with nothing to set up in the browser.

## The team

| Seat | Model | Price next to Fable | Job |
|---|---|---|---|
| Orchestrator (the session you talk to) | Fable, or Opus | 1, or ½ | Understands the request, decides, briefs the agents, checks their work |
| Specialist | Opus | ½ | Hard but clearly specified work, money and stock reviews, database |
| Builder | Sonnet | ¼ | Everyday coding, docs lookups, reviews |
| Runner | Haiku | about 1/80 | Finding code, running tests, repeating a pattern |

Sonnet and Haiku never run the session itself. If a session starts on one of them, it says so and asks you to switch.

| Agent | Model · effort | Job |
|---|---|---|
| Explore | Haiku · medium | Finds code |
| test-runner | Haiku · medium | Runs tests and builds, reports only failures |
| repeater | Haiku · low | Repeats one defined change across many files |
| docs-researcher | Sonnet · medium | Looks up library and API docs |
| worker | Sonnet · medium | Makes the changes (Opus when a job fails twice) |
| reviewer | Sonnet · high | Fresh-eyes check (Opus for money and stock logic) |
| breaker | Opus · high | Tries to break a money, stock or security change and proves each problem with a test |
| general-purpose | Sonnet · medium | Fallback when none of the above fits |
| db-agent *(optional)* | Opus · high | All Supabase work, through its own connection |

## What every session follows

Three short rules files load when a session starts:

| File | What it holds |
|---|---|
| `model-routing.md` | Who does what: the seats, the agents, when to delegate, how to write a brief, how to check an agent's work, what to do when an agent fails |
| `playbook.md` | The route for each kind of job: a question, a small edit, a feature, a bug, a rename, a refactor, money or stock logic, a database change, an upgrade, a failing build, a review, a large job |
| `branch-work.md` | Git: one task on one branch, every commit pushed, a pull request, a merge only on your word, and a `Where:` line that always says where the work is |

## Install into an app, or update it

Open a Claude Code session on the app's repository and send this one message:

> Install my routing kit: run `git clone --depth 1 https://github.com/shinx2ran/claude-kit /tmp/claude-kit && bash /tmp/claude-kit/install.sh`, then commit the `.claude` folder on a branch, open a pull request and tell me when it is ready to merge.

The kit is active from the next session **after that pull request is merged**: a new session starts from the default branch, and agents and rules are read when a session starts. The file `.claude/kit-version` shows which version an app has.

## What's in this repository

| Path | What it is |
|---|---|
| `kit/agents/` | The 8 agent files |
| `kit/rules/` | The 3 rules files the session follows |
| `kit/settings.json` | One permission rule: no forks (a fork runs on the session's model) |
| `kit/templates/project-CLAUDE.md` | Template the session uses to write an app's `CLAUDE.md` |
| `kit/VERSION` | The kit's version, copied into each app as `.claude/kit-version` |
| `install.sh` | Copies `kit/` into the current repository's `.claude/`, keeping the app's own settings and agents |
| `optional/db-agent.md` | Supabase agent. Not installed by default; see `docs/REFERENCE.md` |
| `optional/turn-counter/` | A hook that tells an agent when its run is nearly over. Not tested, not installed; see `docs/REFERENCE.md` |
| `docs/REFERENCE.md` | Daily use, prices, Fable or Opus, tuning, workflows, Supabase |
| `tests/` | The kit's own checks: a static check, routing scenarios with an answer key, and agent test cases on a toy app. See `tests/README.md` |

## What is enforced, and how

| Limit | Enforced by |
|---|---|
| Each agent's model and effort | The `model:` and `effort:` lines in its file |
| `general-purpose` runs on Sonnet, not the session's model | A file named `general-purpose` that replaces the built-in one |
| The built-in Explore (Opus on a subscription) is replaced by Haiku | A file named `Explore` |
| No forks | `Agent(fork)` in `permissions.deny` |
| Agents can't start agents | No `Agent` tool in any agent's tool list |
| `worker` and `general-purpose` can't use connectors (such as a Supabase connection) | `disallowedTools: mcp__*` |
| Read-only agents can't edit, and Haiku agents can't wander off to other tools | A short `tools:` list in each of their files |

Everything else in the rules files is an instruction, not a lock: the session reads it and follows it, as the tests below show, but nothing forces it. That includes the orchestrator seat. Nothing in a repository can stop you from picking Sonnet in the app; the session can only tell you.

## How it was checked

See `tests/README.md` for the method, the results and the limits of each check.

## Where it does not apply

- A cloud thread inside a claude.ai **project** loads less of a repository's `.claude` folder and can skip its agents and settings. Start sessions on the repository itself.
- A session with several repositories attached reads no single repository's settings, so the no-fork rule does not apply there.

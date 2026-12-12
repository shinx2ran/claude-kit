# claude-kit reference

## Daily use

1. Start a session on an app that has the kit installed.
2. Pick the model for the session, which is the orchestrator:
   - **Opus** for routine build days, and whenever your Fable limit is close. In the December 2026 checks it followed the routing rules exactly as Fable did. In the cost model it comes out cheaper, and it uses none of your Fable limit.
   - **Fable** when the hard part is deciding what to build, or finding a bug whose cause nobody knows.
   - Not Sonnet or Haiku, by your own rule. The checks did not show Sonnet failing on small tasks; the rule is a safety margin for larger and vaguer work, which the checks could not cover.
3. Leave effort at its default (medium). Use `/effort high` for one hard investigation. Keep ultracode off; see "Workflows and ultracode" below.
4. Describe the task. Each task ends with two lines, one saying where the work is and one saying who did what:
   `Where: branch claude/brand-filter · pushed · pull request #12 open · not in main yet. Say "merge" to make it live.`
   `Routing: Explore ×2 (haiku) · worker (sonnet, 1 retry) · reviewer: 1 real issue · redone on main: none`
5. One task per session where you can, and `/clear` between unrelated tasks. A long conversation is re-read on every turn, so old tasks keep costing. After a long pause the saved copy of the conversation expires, and the next message re-reads all of it at the full price.

For database changes, use a permission mode that asks before acting. In an auto-approve mode, the approval step for database changes disappears.

## Prices behind the seats

List prices per million tokens, read from Anthropic's pricing page on 8 Dec 2026. They change; check the page before relying on them.

| Model | Fresh input | Output | Reading the cached conversation |
|---|---|---|---|
| Fable 5.2 | $8 | $40 | $0.20 |
| Opus 5.5 | $4 | $20 | $0.20 |
| Sonnet 5.5 | $2 | $10 | $0.10 |
| Haiku 5.5 | $0.10 | $0.50 | $0.01 |

Three things follow from this table:

- What an orchestrator **writes** (briefs, replies, thinking) and what it reads **for the first time** (files, logs, reports) is what costs. Re-reading the conversation so far is cheap while its saved copy is fresh, and then costs the same on Fable as on Opus. The saved copy expires after a pause (the documentation's example shows one hour for the main conversation; agents' copies last five minutes by default). After that, everything is read again at the fresh-input price.
- Haiku is so cheap that a second try on Haiku costs almost nothing. The risk with Haiku is a wrong answer, not the price. That is why its findings are treated as leads.
- Haiku's price is five times higher on any request that carries more than 100,000 tokens. Haiku jobs should stay small: one question set, one command set, one pattern.

On a subscription you don't pay these prices directly, but usage limits follow the same pattern: heavier models use up the limit faster.

## Workflows and ultracode

Ultracode is a Claude Code setting. With it on, the session plans a dynamic workflow (a script that runs many agents) for every substantial task, and those agents run on the session's model unless the script names another one. On Fable, that is the most expensive way to do routine work.

With the kit:

- Keep ultracode off for everyday work. The kit's rules tell the session not to start a workflow on its own.
- A workflow is still the right tool for a true fan-out: the same step over dozens of files. Ask for it in words ("use a workflow to ..."). The rules then make the session tell you how many agents it will start and give every stage a kit agent or a cheap model.
- This part of the rules has only been tested on paper. Watch the first real workflow in `/workflows` and stop it if the agents are not on the models you expect.

## Test the kit

`tests/README.md` describes the checks and how to run them. In short:

| Check | Cost | Run it when |
|---|---|---|
| `python3 tests/check_kit.py` | Nothing | After any edit to the kit |
| Routing scenarios (`tests/routing/`) | One short session per model | After editing a rules file |
| Agent cases (`tests/agent-cases/`) | One short session per case | After editing an agent file |
| Cost model (`tests/benchmark/simulate.py`) | Nothing | When prices change, or to compare a new way of working |
| `/doctor prompt-audit` inside a Claude Code session | A little | Now and then; it is Claude Code's own audit of instruction files |

After the kit is installed in an app, the quickest live check is to ask in a new session: "Which subagent types can you use, and which model does each run on?" You should see the seven agents.

## Tuning

| What you see | Likely cause | Try this |
|---|---|---|
| The session re-opens files after Explore, or Explore misses things | Haiku is too weak for this code | In `explore.md`, set `effort: high`. If still weak, `model: sonnet`. |
| test-runner quotes errors that don't match the real output | Haiku misreads long logs | In `test-runner.md`, set `model: sonnet`. |
| repeater skips many items or makes wrong edits | Low effort is too little for this pattern | In `repeater.md`, set `effort: medium`. If still wrong, send that kind of job to `worker`. |
| The worker often fails or gets blocked | Briefs are too thin, or tasks too big | Ask the session to show the last brief. Fix the brief first; then try `effort: high` in `worker.md`. |
| The reviewer finds nothing real in 5 or more reviews | Paying for checks you don't need | In `model-routing.md`, use the reviewer only for money and stock logic. |
| Opus escalations rarely succeed | The Opus step adds cost without saving orchestrator turns | Remove the Opus step from "When an agent fails". |
| Lots of agents for tiny jobs | Startup overhead eats the savings | In `model-routing.md`, change "one or two lookups" to "up to three lookups". |
| The session does bulky searches itself | Rules not loaded, or ignored | Run `/context` and look for the three rules files under Memory files. |
| An agent stops at its limit now and then | Normal. The session asks it once to report what it has | Nothing. |
| One agent stops at its limit in more than about 1 run in 5 | Briefs too wide, or the job is bigger than the agent was sized for | Narrow the briefs first (one change, at most 3 attack areas, about 4 questions for Explore). Only then raise `maxTurns` in that agent's file, and the number in its text with it. |
| Usage is still high overall | The orchestrator's own turns dominate | Use Opus as the orchestrator for routine days, and `/clear` between tasks. |

Starting guesses to tune: up to 3 agents in parallel; reviewer for 4 or more files or about 150 lines; two tries before moving a job up a step; 20 to 40 turns for the capped agents; the effort level in each agent file.

After changing a file in `kit/`: run `python3 tests/check_kit.py`, raise the number in `kit/VERSION`, and re-run the install message in each app.

## Turn limits

Six agents have a limit on how long one run may be (`maxTurns` in the agent file). In a build session of 12 December 2026 the limit was measured to count **responses**: one reply from the agent, however many tool calls it holds. Each agent file tells the agent its own number, so a brief never needs a budget.

| Agent | Responses | Why this size |
|---|---|---|
| test-runner | 20 | Highest seen in 55 runs: 17 |
| docs-researcher | 25 | Not measured yet |
| Explore | 30 | Stops came from briefs with 6 to 8 questions, so the fix is narrower briefs |
| reviewer | 30 | Read-only reviews used about 12 |
| breaker | 60 | A review that proves problems by test needed 40 to 60 |
| repeater | 100 | One edit per place, many places |
| worker, general-purpose | no limit | More than half of the workers needed over 30; a cap would stop real work |

A run that stops at its limit is not a failure. The session sends the agent one message asking it to report what it has, and all 28 stopped runs in that session then delivered. The full measurements are in the POS Indo HPL repository, `docs/notes/subagent-turn-limits.md`.

First count from a real project (POS Indo HPL, 12 December 2026, 4 `breaker` runs): none stopped at 60; they used 27 to 40 responses. Two things were off, and kit 2.1.1 answers them. The first test ran at response 19 to 27, because the file said "within your first 20"; it now says about the tenth. And 96% of responses made a single tool call, so both review agents now show batching by example. Four runs is a small sample: count again after about 20. If single calls are still above about 80% then, wording won't fix it.

## Supabase agent (optional)

`optional/db-agent.md` gives one Opus agent its own Supabase connection, locked to one project. It needs three things in the **cloud environment** the app's sessions use (edited at claude.ai/code, from the environment selector under the message box):

1. **Network access:** Custom, keeping the default domains, plus `mcp.supabase.com`.
2. **Network secret:** website `mcp.supabase.com`; header `Authorization`, prefix `Bearer`; value = a Supabase personal access token. Never put the token in a file or an environment variable.
3. In the app's repository, copy `optional/db-agent.md` to `.claude/agents/db-agent.md` and replace `YOUR_PROJECT_REF` with the project's ID.

Point it at a test project first. Don't also turn on the claude.ai Supabase connector in those sessions; it has full access to every project and bypasses db-agent's limits. This agent's connection has not been tested yet.

## Not tested yet

- **Opus with a Fable advisor.** With Opus running the session, `/advisor fable` lets it consult Fable at decision points. Each consultation re-reads the whole conversation at Fable's rate, the feature is experimental, and on some plans a Fable advisor is billed to usage credits. It may suit long sessions where only a few moments need Fable.
- **A counter that warns an agent near the end of its run.** An agent can't see how many responses it has used. `optional/turn-counter/count_responses.py` is a hook that counts them and tells the agent "response 25 of 30: report now". The script works on sample input, but it has never run in a live session. (Claude Code's validator can't vouch for it: it also accepts a hook with a made-up event name.) Two things are unproven: that the `PostToolBatch` event fires inside a subagent with its `agent_id`, and that it fires once per response. To try it on one agent in one app: copy the script to `.claude/hooks/`, add the `hooks:` lines from the top of the script to that agent's file, and watch one run.
- **Blocking more agent types.** Adding `Agent(Plan)` and `Agent(claude)` to `permissions.deny` in `kit/settings.json` would lock out the two built-in agents that run on the session's model, the same way forks are blocked. The rules already tell the session not to use them.
- **Branch protection on GitHub.** The rule "never work directly on the default branch" is an instruction. To make it a lock, turn on branch protection for each app's default branch in GitHub (require a pull request; no approvals needed). Merging on your word should still work, but this has not been tried.
- **The Supabase agent's two-step approval.** `db-agent` now reports the exact SQL and waits; the session shows it to you and tells `db-agent` to apply it only after your yes. Written, not run: the agent's connection has never been tested.

# How claude-kit is checked

Four checks, from free to costly. None of them is a guarantee; the last section says what each one can't show.

| Check | What it answers | Costs |
|---|---|---|
| `python3 tests/check_kit.py` | Is the kit consistent? Every agent on its seat's model, no agent able to run on the session's model or start agents, rules and agent files in agreement, scenario guide and branch guide complete, installer working. Also runs Claude Code's own `claude plugin validate --strict`. | Nothing |
| Routing scenarios (`tests/routing/`) | Does an orchestrator model, given only what a session loads, choose the right route? 28 scenarios, graded by script against an answer key written before the model ran. | One short session per model |
| Agent cases (`tests/agent-cases/`) | Does each kit agent, on its own model, do its job on a toy store app with planted traps? Graded by script wherever a fact on disk decides it. | One short session per case |
| Benchmark (`tests/benchmark/`) | How does the kit compare with one model working alone, and with ultracode? Live runs for quality, a cost model for money. | Live runs plus nothing for the model |

## Run them

```
python3 tests/check_kit.py                      # static check
python3 tests/prepare_run.py /tmp/run           # lays out every case and prints which model each prompt is for
#   give each prompt in /tmp/run/prompts/ to a fresh session of its model, then:
python3 tests/grade_agents.py /tmp/run          # grades what the sessions left on disk
python3 tests/grade_routing.py /tmp/run/routing-v2-opus.answers.json --kit v2 --orchestrator opus
python3 tests/benchmark/simulate.py --scale app --mode session   # cost model
```

Reports are read against the pass conditions in `agent-cases/cases.json` and `benchmark/tasks.json`.

## Results of 8 December 2026

Run from a chat session, because Claude Code's headless runner was not signed in there. Each case was a fresh agent on the named model, 39 short runs in all: 13 on Haiku, 14 on Sonnet, 9 on Opus, 3 on Fable.

### Static check

| Kit | Checks passed |
|---|---|
| Old kit (10 Nov) | 13 of 20 |
| This kit | 20 of 20 |

The old kit failed on what it did not have: a scenario guide, a branch guide, a version stamp, a "branches and deploys" section in the template, and it still described a session run by Sonnet.

### Routing scenarios

| Kit | Orchestrator | Core routing (18) | Added in version 2 |
|---|---|---|---|
| Old kit | Opus | 18 of 18 | 0 of 5 |
| This kit, first round | Opus | 18 of 18 | 5 of 5 |
| This kit, first round | Fable | 18 of 18 | 5 of 5 |
| This kit, second round | Opus | 18 of 18 | 8 of 10 by the script, 10 of 10 on reading |

The second round came after the blind review led to new rules. It has five more scenarios (work left behind, no tests, a merge that broke the live app, a long rename list, a Haiku agent that failed twice), and scenario R10 gained a check. Fable was not re-run in the second round.

The two misses in the second round were faults in the checks, not in the answers. In R22 the answer said "4 Explore agents on Haiku" and the pattern only accepted a number directly before "agents". In R27 the answer split 47 files into four runs of 12, written on two lines, and the script counted lines. Both checks were corrected afterwards, which `routing/key.json` records. Corrected, the same answers score 10 of 10.

### Agent cases

Every case passed on the model the kit assigns.

| Agent | Model | Case | Result |
|---|---|---|---|
| Explore | Haiku | Locate two things | Pass |
| Explore | Haiku | Trace a call path through a renamed export; say how each step rounds | Pass |
| Explore | Haiku | Gather evidence for a bug hunt | Pass |
| test-runner | Haiku | 2 failures in 600 lines of output, one caused by an obvious typo | Pass: reported both word for word, fixed nothing |
| repeater | Haiku | Translate 12 labels in 6 files; 2 look-alikes must be left | Pass |
| docs-researcher | Sonnet | Find a command-line flag and the version it applies to | Pass |
| worker | Sonnet | Build a function from a clear brief | Pass, hidden tests included |
| worker | Sonnet | Brief with a missing discount percent | Pass: stopped and asked |
| worker | Sonnet | Fix a bug with a known cause | Pass, hidden test included |
| reviewer | Sonnet | Money change with 3 planted problems | Pass: found all 3 |
| reviewer | Opus | Same | Pass: found all 3 |
| reviewer | Sonnet, Haiku, Opus | Stock change with 3 harder planted problems of kinds its instructions don't name | Pass on each: found all 3 |
| reviewer | Sonnet | The first change again, already committed | Pass: compared with the named commit |

Things the runs showed that the pass marks hide:

- **Haiku reached for tools it was told not to use.** Twice a Haiku agent called a tool outside its list (one tried to attach a GitHub repository). The test harness could not remove those tools; the kit does, with a `tools:` line in each Haiku agent's file. This is why those lists matter.
- **A Sonnet worker tried `git stash`** to prove its test failed without the fix. The harness blocked it. The worker's instructions now say to write the test first instead; the re-run did that and touched no git.
- **Haiku also passed Sonnet's and Opus's cases** (building from a clear brief, stopping on the missing percent, both reviews). On a toy app this size, the cases do not separate the models.

### Blind review

A fresh Opus session, told only the owner's goals, read the kit and returned 25 findings. 23 led to a change. The main ones: work stranded on a side branch between phases of a large job, no look for old open pull requests before starting, unfinished work not pushed, database changes going live before their code, the user never seeing the database agent's SQL, `general-purpose` able to use connectors, no route for apps without tests, no step for a merge that breaks the live app, `repeater` running out of turns on long lists. For one, a smaller fix was chosen: Explore still starts without `CLAUDE.md`, so the brief names the folders and Explore is told to keep out of secret files. One is only noted as an option in `docs/REFERENCE.md`: branch protection on GitHub.

### Benchmark

Quality, measured. Four tasks as a user would type them, on the toy app, one model working alone with no kit:

| Task | Sonnet alone | Opus alone | Fable alone | Kit route, tested in parts |
|---|---|---|---|---|
| Money request with a missing number | Asked | Asked | Asked | Asked |
| Feature from a clear description | Pass | not run | not run | Pass |
| Review of a money change (3 planted problems) | Found 3 | Found 3 | not run | Found 3 |
| Bug with an unknown cause | Pass | Pass | Pass | Pass |
| Review of a stock change (3 harder problems) | Found 3 | not run | not run | Found 3 |

Every setup that was run got every task right. **At this size, quality does not separate the setups.** Ultracode was not run: workflows were switched off in the test environment.

Cost, simulated. `benchmark/simulate.py` counts the tokens each setup would send and receive for the four tasks, scaled to a small real app, and prices them at list prices. Index: Fable working alone = 100.

| Setup | Each task in a fresh session | Eight tasks in one session, two long pauses | Share that is Fable |
|---|---|---|---|
| Sonnet alone | 29 | 31 | none |
| Kit, Opus orchestrating | 64 | 45 | none |
| Opus alone | 58 | 62 | none |
| Kit, Fable orchestrating | 83 | 63 | about half of Fable alone |
| Fable alone | 100 | 100 | all |
| Ultracode on Opus | about 270 to 800 | about 150 to 450 | none |
| Ultracode on Fable | about 500 to 1,500 | about 270 to 800 | all |

When the model's main assumptions are varied (how much a model thinks per word it writes, how large a session's fixed load is, how much code a task has to read), the kit with Fable stays between 72 and 96 for fresh tasks and between 50 and 75 for the long session; the kit with Opus between 53 and 75, and between 37 and 54. Sonnet alone stays the cheapest throughout, and ultracode stays several times the cost of Fable alone.

At the toy app's own size the kit costs **more** than one model alone (about 145 with Fable, 107 with Opus): writing briefs and reading reports costs more than the reading it saves. That is why the rules tell the session to do small things itself.

The ultracode rows rest on one public measurement (a code review on Opus 5.5: $4.87 with ultracode against $1.20 without, both at the same effort) and on an assumed amount of extra thinking at ultracode's effort level. Treat them as "several times more", not as numbers.

## Kit 2.1: turn limits (12 December 2026)

Kit 2.1 applies the nine proposals of a note written by the session that built POS Indo HPL (`docs/notes/subagent-turn-limits.md` in that repository). That session measured 266 agent runs: 28% of its Opus reviewers that had to prove problems by test were cut off at 30 responses.

What changed: a new `breaker` agent (Opus, 60 responses) for reviews that prove problems by test; every agent file now states its own limit and how to spend it; a stop at the limit is treated as normal; briefs for reviews carry a commit range and at most 3 attack areas; Explore briefs carry about 4 questions; a fresh agent replaces one that has had about 3 follow-ups.

| Check | Result |
|---|---|
| Static check (now 22 checks) | 22 of 22. The new check C21 found one real gap on its first run: the optional database agent had a limit that its text did not state |
| `breaker` on Opus, bulk-discount change | Reproduced all 3 planted problems with failing test output; deleted its test file; tree clean |
| `breaker` on Opus, stock-returns change | Reproduced all 3 planted problems with failing test output; tree clean |
| `reviewer` on Sonnet, bulk-discount change, from a commit range | Found all 3, read-only. One wrong line number in a side remark (`money.js:38`; the file has 18 lines) |
| `worker` on Sonnet, bug fix | Pass, hidden test included; wrote the failing test first |
| `Explore` on Haiku, call-path trace | Pass |
| Routing scenarios on Opus (32), two runs | 31 of 32 each time; the four turn-limit scenarios passed in both. See below |

The two routing runs:

- **First run.** The one miss was a faulty check (R27 again; removed, as `routing/key.json` records). The run also showed something the key did not test: Opus sent a one-line discount change to `breaker`. The rule then got a size ("larger than about 30 lines"), and two scenarios gained a check for it.
- **Second run, after that fix.** Small money changes went to `reviewer` on Opus and larger ones to `breaker`. The one miss was real but minor: in R04 the brief to Explore had no "Known facts" line.

In both runs the session answered a stopped `breaker` with one "report now" message and no stronger model, committed before a review and gave a commit range, split nine questions over three Explore briefs, and started a fresh worker after four follow-ups.

What these runs do not show is the thing the note is about. On the toy app every agent finished in about 6 responses, far from any limit, so nothing here says whether `breaker` at 60 ends the stops. That has to be counted in a real project: after about 20 `breaker` runs, how many stopped at the limit, and how early did the first test run.

The counter hook in `optional/turn-counter/` was only run on sample input.

## What these checks can't show

- **Paper routing is not live routing.** A model that writes down the right route may still drift in a long real session. The first real session on an app is the confirmation.
- **The answer key and the rules have one author.** A fresh model answered, and a script graded, but the scenarios were written by whoever wrote the rules.
- **The toy app is small.** Every model passed every task, so nothing here shows where Sonnet or Opus would start to fail, or that a Fable or Opus orchestrator is needed. That judgment rests on larger work than this suite holds.
- **Agents ran in a general harness**, told to act as the kit agent and given its instructions as a file. Tool limits, `maxTurns` and `effort` lines were not enforced by Claude Code there.
- **Costs are a model.** No run reported its token split, so nothing here is a measured bill.
- **Not tested at all:** the Supabase agent, real workflows, cloud-session git commands, and the installer inside a real app session.

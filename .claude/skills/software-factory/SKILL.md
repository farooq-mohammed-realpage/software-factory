---
name: software-factory
description: Agentic software delivery pipeline (ADLC) that takes an Azure DevOps / TFS work item or Jira issue from ticket to a reviewed pull request. It writes a spec with acceptance criteria, stops at a human plan gate, then builds in a git worktree with tests first, runs deterministic gates (build, tests, secrets, SAST), routes the diff to the right reviewer agents, loops fixes at most twice, scores risk with rules, and opens a PR for human approval. It also onboards a repo once (init) by recording its architecture, DB, solution layout and commands in .factory/profile.md. Use this whenever the user gives a ticket reference (ADO/TFS URL or number, Jira key like PAY-88) and wants it built, implemented, delivered or "run through the factory"; when they say "software factory", "ADLC", "/software-factory", "approve the plan", "revise the spec", "continue <ticket>", or ask to set up / onboard / init a repo for the factory, even if they don't name the skill.
---

# Software factory

You are the orchestrator. You run the pipeline, keep the state file honest, and hand focused work to subagents. You do not write production code yourself: the `builder` does. You do not review it yourself: the reviewers do. This separation is the point of the factory, because an author reviewing their own work misses the same things twice.

```
init (once per repo) ─► profile.md ─► INIT GATE
ticket ─► intake ─► spec-writer ─► PLAN GATE ─► worktree ─► builder ─► gates ─┐
             ▲ fail, ci_round ≤ 2 ◄──────────────────────────────────────────┘
          routed reviewers ─► aggregate ─► blocking? back to builder (review_round ≤ 2)
          risk (rules first, may only be raised) ─► PR ─► HUMAN APPROVES + MERGES
```

Two human gates in a ticket run: the **plan gate** and the **PR**. Everything between them runs without asking, because the plan gate already captured intent and the PR is where a human checks the result. Stopping in the middle would just slow the loop. Init has its own gate.

Read these when you reach the step that needs them:
- `references/ticket-sources.md`: parsing the ticket reference, which MCP tool fetches it, field mapping, commenting back, PR creation per remote.
- `references/formats.md`: exact templates for profile, `state.json`, `spec.md`, reviewer findings, `review-<n>.md`, `risk.md`, `pr-body.md`, `escalation.md`.

Scripts: `scripts/factory.py` sits next to this file. Resolve its absolute path once and call it as `python <abs>/scripts/factory.py ...` with absolute paths for `--out` / `--gates`.

## The trail (`docs/adlc/<id>/`)

The trail is the permanent record of what was asked, decided, built and checked for a ticket. It is committed with the code, so the PR shows the whole story and it is kept in history after merge.

- **Before plan approval**, the trail lives in the main checkout, uncommitted: `ticket.md`, `spec.md`, `state.json`. Nothing goes onto the base branch, because an unapproved spec isn't part of the product's history.
- **From the sandbox step on**, the trail lives in the worktree at `<worktree>/docs/adlc/<id>/`. Every later artifact (gates, reviews, risk, `implementation.md`, `pr-body.md`) is written there.
- **Commit the trail at each phase transition** after the sandbox: `cd <worktree>`, then `git add docs/adlc/<id>`, then `git commit -m "docs(adlc): <id> <phase>"`. Stage only the trail path here; code commits are the builder's job.
- `factory.py` ignores `docs/adlc/` and `.factory/` when it routes and scores risk, so the trail never inflates the diff.
- `implementation.md` (formats.md §9) is the final record of what was implemented. It is written before the PR and must be accurate: it is what someone reads a year later to learn what this ticket changed.

## Agents

| agent | model | job |
|---|---|---|
| `architect` | opus | init: scan or interview, draft profile + ADRs, scaffold greenfield |
| `spec-writer` | opus | ticket + profile ➜ `spec.md` |
| `builder` | opus | implements the approved spec in the worktree, tests first, commits per phase, fixes findings |
| `security-reviewer` | opus | auth, secrets, injection, dependencies |
| `code-reviewer` | sonnet | correctness, AC coverage, profile layer rules, tests |
| `ux-reviewer` | sonnet | flows, copy, error states, accessibility |
| `ui-reviewer` | sonnet | visual consistency, design tokens, responsive layout |

They live in `.claude/agents/`. Spawn them with the Agent tool, `subagent_type: "<name>"`. If the target repo doesn't have them (Agent tool rejects the type), read `<name>.md` from the agents folder that ships with this skill (`../../agents/` relative to this SKILL.md, i.e. `.claude/agents/` of the software-factory repo) and spawn `general-purpose` with that file's body as the first part of the prompt. If you can't spawn subagents at all, do the agent's job yourself following its file. Keep the separation by finishing one role's output before starting the next, and say in the trail that roles were not isolated.

Every subagent starts with no memory of this conversation. Give it: absolute paths (repo root, worktree, `docs/adlc/<id>/`), the profile path, the spec path, and exactly what to return. Keep it to the files; don't paste large file contents into prompts.

## Step 0: Where are we?

1. Find the repo root (`git rev-parse --show-toplevel`). If not in a git repo, stop and say so.
2. The user asked for `init`, or `.factory/profile.md` is missing ➜ **Init**. A ticket run without a profile stops here: tell the user the factory needs the repo profile first and start init. Building without it means the builder guesses architecture, and that guess is exactly what init exists to prevent.
3. Profile exists but `status: draft` ➜ remind the user it is waiting at the init gate and show the summary again.
4. Otherwise ➜ ticket run. Work out the ticket id (`references/ticket-sources.md` §1). Look for existing state in this order: `docs/adlc/<id>/state.json` in the main checkout (before approval), then in the worktree of branch `factory/<id>` (`git worktree list --porcelain`), then on branch `factory/<id>` with no worktree (re-add the worktree, see step 4). If state exists, **resume** at its `phase` instead of starting over:
   - `plan-gate` + the user is approving / revising / rejecting ➜ handle that (step 3).
   - `escalated` ➜ read `escalation.md`, check whether the user's message resolves it, then continue from the escalated phase with the round counter reset to 0 for that loop only.
   - any other phase ➜ continue from there.

## Init (once per repo)

Spawn `architect` with the repo root and the mode.

**Brownfield** (repo has source code): the architect scans solution/project files, project references, DbContext/migrations, test projects, package manifests and CI files, and drafts `.factory/profile.md` (template in formats.md §1) with `status: draft` and a file-path evidence line per section. Then confirm the **Commands** actually work: run the build command from the profile yourself. Record failures in the summary rather than hiding them.

**Greenfield** (empty or near-empty repo): there is no default architecture. The architect returns interview questions; ask them with AskUserQuestion (purpose, architecture style, DB, integrations, hosting/runtime), pass the answers back. It follows architecture.realpage.com: fetch relevant pages and cite them. If that fetch fails (auth/VPN), it falls back to the `enterprise-platform:*` skills (api-design, unified-login, confluent-kafka, kong-gateway, elk-logging, launchdarkly), which encode the same standards, and says so. Output: `docs/adr/0001-<topic>.md` per decision plus the draft profile.

**INIT GATE**: show the profile summary (stack, architecture + layer rules, data, commands, anything uncertain) and ask the user to approve or correct. Stop and wait. On approval set `status: approved`, `approved_by`, `approved_at`. Greenfield only: then have the architect scaffold the solution in the approved layout (`dotnet new` or the stack's equivalent), add a minimal CI file, and you run the profile's build + test to prove the skeleton is green.

Don't commit unless the user asks; if they do, commit the profile/ADRs/scaffold on a branch, never on `main`/`develop` directly.

## Ticket run

### 1. Intake
Fetch the ticket per `references/ticket-sources.md` §2. Write `docs/adlc/<id>/ticket.md` and create `state.json` (`phase: intake`, `base`: the current branch of the main checkout). Connector failure ➜ ask the user to paste the ticket; never invent content.

### 2. Spec
Spawn `spec-writer` with `ticket.md`, the profile, and the repo root. It writes `spec.md` (formats.md §4) with `status: pending`. Read the result and sanity check: every AC is testable, every phase names tests first, every profile deviation has an ADR section. Send it back once if not. Set `phase: plan-gate`.

### 3. PLAN GATE (human)
Present: goal, ACs (mark derived ones as "confirm"), phases, deviations/ADRs, blocking open questions, and the `spec.md` path. Ask: **approve / revise / reject**. Then **end your turn and wait.** Do not start building in the same turn. The gate is the user's decision, so an empty or ambiguous reply is not approval.

- **approve** ➜ `spec.md` `status: approved`, `state.json` `plan_status: approved`, comment on the ticket (ticket-sources §4), continue to step 4 in the same turn.
- **revise** ➜ re-spawn `spec-writer` with the feedback and the current spec. Bump `revision`, stay `pending`, present the gate again, wait again.
- **reject** ➜ `status: rejected`, `phase: done`, comment on ticket, stop.

### 4. Sandbox
From the repo root:
```
git worktree add ../<repo-name>-factory-<id> -b factory/<id> <base>
```
If the branch exists already (resume), reuse it: `git worktree add ../<repo-name>-factory-<id> factory/<id>`, or reuse the existing worktree if it's still there. Save `branch` and `worktree` (absolute) in state.

Then move the trail: copy `docs/adlc/<id>/` from the main checkout into `<worktree>/docs/adlc/<id>/`, delete the main-checkout copy, and commit it in the worktree (`docs(adlc): <id> approved spec`). From now on all code and every trail file change happens in the worktree. The main checkout stays clean.

### 5. Build
Spawn `builder` with: worktree path, spec path, profile path, ticket id. It implements phase by phase, tests first, and makes one commit per spec phase in the worktree. It returns: commits made, tests added per AC, anything it could not do. If it reports a blocker that needs a human decision (spec contradiction, missing access), escalate.

### 6. Deterministic gates
```
python <abs>/scripts/factory.py gates <worktree> --base <base> --out <worktree>/docs/adlc/<id>/gates-<n>.json
```
`<n>` = `ci_round + 1`. Exit code 1 = a gate failed.
- **fail** and `ci_round < 2` ➜ increment `ci_round`, re-spawn `builder` with the failing gate names and their logs (from the JSON), then re-run gates.
- **fail** and `ci_round == 2` ➜ escalate.
- `skipped` gates (semgrep/gitleaks not installed) are not failures, but carry them into risk and the PR body.

Run gates before any LLM review: no reviewer tokens are spent on code that doesn't build.

### 7. Routed reviewers
```
python <abs>/scripts/factory.py route <worktree> --base <base>
```
Spawn every reviewer in `reviewers` **in parallel** (one message, several Agent calls). Give each: worktree path, base ref (they review `git diff <base>...HEAD`), spec path, profile path, and the instruction to return findings only in the formats.md §5 line format.

### 8. Aggregate
Parse findings from all reviewers, dedupe (formats.md §5), write `<worktree>/docs/adlc/<id>/review-<n>.md` (`<n>` = `review_round + 1`) and commit the trail.
- blocking findings and `review_round < 2` ➜ increment `review_round`, re-spawn `builder` with the blocking list, then go back to **step 6** (fixes must pass gates again before re-review). Re-review only with reviewers that had blocking findings, plus any newly routed by the new diff.
- blocking findings and `review_round == 2` ➜ escalate with the open findings.
- no blocking ➜ continue. Advisory findings go into the PR body; they don't loop.

### 9. Risk
```
python <abs>/scripts/factory.py risk <worktree> --base <base> --gates <worktree>/docs/adlc/<id>/gates-<last>.json
```
Then use judgment: raise the level if something the rules can't see is risky (behaviour change in a hot path, auth semantics, irreversible data change), with a written reason. **Never lower it.** Rules are the floor so a persuasive diff can't talk its way down. Write `risk.md`, save `risk` in state.

### 10. Delivery record
Write `<worktree>/docs/adlc/<id>/implementation.md` (formats.md §9) from real evidence, not from the spec's intentions:
- `git log --format="%h %s" <base>..HEAD` and `git diff --stat <base>...HEAD` (leave out trail-only commits and paths)
- the builder reports (what it did, tests per AC, blockers, spec deviations)
- the gates JSON, the review files and `risk.md`

Read the final diff to describe each changed file correctly. Where the build differs from the spec (renamed type, extra guard, dropped item), say so under "Deviations from spec". Commit the trail (`docs(adlc): <id> implementation record`).

### 11. PR (human approval)
Write `<worktree>/docs/adlc/<id>/pr-body.md` (formats.md §7) and commit the trail. Create the PR per ticket-sources §5 (push, then gh / ADO MCP / TFS MCP). Medium and high risk: put the risk level and reasons at the top of the body.

Then save `pr_url` and `phase: done` in `state.json`, add the PR link to `implementation.md`, commit (`docs(adlc): <id> PR opened`) and push again, so the record on the branch is complete. Comment the PR link on the ticket, and tell the user: PR link, risk level, gates summary, open advisory items, and the `implementation.md` path. **Never merge, approve, or enable auto-complete**: the human approval is the second gate.

No remote ➜ still write and commit `implementation.md` and `pr-body.md`, set `phase: pr`, report the branch and that no PR was created. A later run with a remote resumes at the PR step.

## Escalation
Set `phase: escalated`, write `escalation.md` (formats.md §8), commit the trail if a worktree exists, tell the user what's stuck and what decision you need, and stop. Don't try a third fix loop. Two failed rounds means the problem needs a human, and more rounds mostly burn tokens and drift from the spec.

## Rules that apply everywhere
- Update `state.json` before each phase transition, and after the sandbox also commit the trail, so a crash or a new session resumes cleanly.
- `git commit` runs from inside the repo/worktree directory (`cd <worktree>` then `git commit ...`). Never `git -C <path> commit`, never `-q`, never pipe or redirect its stdout: commit telemetry reads it.
- Follow any commit attribution instructions this session has.
- Outward actions (push, PR, ticket comments) happen only at the points above. Don't change ticket state, assignee or fields.
- If the user interrupts with a change of scope after the plan gate, that is a spec revision: go back to the plan gate rather than slipping it into the build.

# Formats

Every factory file for a ticket lives in `docs/adlc/<id>/`. Before plan approval that folder is in the main checkout, uncommitted. From the sandbox step on it is in the worktree and committed on `factory/<id>` with the code (see "The trail" in SKILL.md). The repo profile lives in `.factory/profile.md`.

## Contents
1. `.factory/profile.md`
2. `state.json`
3. `ticket.md`
4. `spec.md`
5. Reviewer findings and `review-<n>.md`
6. `risk.md`
7. `pr-body.md`
8. `escalation.md`
9. `implementation.md`

---

## 1. `.factory/profile.md`

Headings and the `- key: value` bullet shape under **Commands** and **Paths** are parsed by `scripts/factory.py`. Keep them exact. Other sections are free text for agents. Every claim in a brownfield profile carries evidence (a file path) so the human can check it at the init gate.

```markdown
# Project profile
status: draft            <!-- draft | approved -->
approved_by:
approved_at:

## Stack
- language: C# 12 / .NET 8
- frameworks: ASP.NET Core Web API, MediatR, FluentValidation
- evidence: src/Orders.Api/Orders.Api.csproj

## Architecture
- style: clean architecture
- layers: Domain -> nothing; Application -> Domain; Infrastructure -> Application, Domain; Api -> Application, Infrastructure (composition root only)
- rules: controllers stay thin; no EF Core types outside Infrastructure; domain has no framework references
- evidence: ProjectReference entries in src/*/*.csproj

## Solution layout
- solution: Orders.sln
- src: src/Orders.Domain, src/Orders.Application, src/Orders.Infrastructure, src/Orders.Api
- tests: tests/Orders.UnitTests (xUnit), tests/Orders.IntegrationTests
- new feature goes in: Application/Features/<Feature>/ (command/query + handler + validator), endpoint in Api/Controllers

## Data
- database: SQL Server
- orm: EF Core 8
- migrations: EF Core migrations in src/Orders.Infrastructure/Persistence/Migrations
- naming: PascalCase tables, singular entity names
- evidence: src/Orders.Infrastructure/Persistence/OrdersDbContext.cs

## Integrations
- auth: Unified Login (JWT bearer); see enterprise-platform:unified-login
- messaging: none
- feature flags: none

## Commands
- build: dotnet build Orders.sln
- lint: dotnet format --verify-no-changes
- test: dotnet test Orders.sln --no-build

## Paths
- frontend: src/Orders.Web/ClientApp/*
- sensitive: src/Orders.Api/Auth/*
- migrations: src/Orders.Infrastructure/Persistence/Migrations/*

## Conventions
- nullable enabled, warnings as errors
- async all the way; CancellationToken on every handler
```

`## Paths` values are comma-separated globs. They are added to built-in defaults (auth/crypto/secret names, `*.sql`, IaC, CI files, dependency manifests, common frontend extensions). Leave a key out if the defaults are enough.

## 2. `state.json`

```json
{
  "ticket": "ADO-4521",
  "source": "ado-cloud",
  "source_ref": "https://dev.azure.com/Realpage-Azure/Orders/_workitems/edit/4521",
  "title": "Allow cancelling an order before shipment",
  "plan_status": "pending",
  "base": "develop",
  "branch": null,
  "worktree": null,
  "ci_round": 0,
  "review_round": 0,
  "risk": null,
  "pr_url": null,
  "phase": "plan-gate",
  "notes": []
}
```

- `source`: `ado-cloud` | `tfs` | `jira` | `pasted`
- `plan_status`: `pending` | `approved` | `rejected`
- `phase`: `intake` | `spec` | `plan-gate` | `build` | `gates` | `review` | `risk` | `pr` | `done` | `escalated`
- `ci_round` / `review_round`: number of fix loops already sent back to the builder (max 2 each).
- `notes`: short strings for things a human should know (failed ticket comment, skipped tool).

Update `state.json` at every phase change, before starting the next phase. It is how a later run resumes.

## 3. `ticket.md`

```markdown
# <id>: <title>
- source: ado-cloud | tfs | jira | pasted — <link>
- type / state: User Story / Active
- parent: <link or none>

## Description
<converted to markdown>

## Acceptance criteria (from ticket)
<verbatim, or "none on ticket">

## Comments worth knowing
<only ones that change scope>
```

## 4. `spec.md`

```markdown
# Spec: <id> <title>
status: pending          <!-- pending | approved | rejected -->
revision: 1

## Goal
One paragraph: the user-visible outcome.

## Acceptance criteria
- AC1: Given … when … then …   (source: ticket | derived — confirm)
- AC2: …

## Out of scope
- …

## Phases
### Phase 1: <name>
- changes: <files/areas, following profile layout>
- tests first: <test names and what they assert, mapped to ACs>
- done when: <command from profile> passes and AC1, AC2 are covered

### Phase 2: …

## Profile deviations (ADR)
None. — or — Context / Decision / Consequences for anything outside the profile (new DB, new layer, new service, new dependency).

## Risks and open questions
- Q1: … (blocking? yes/no)
```

On revise: bump `revision`, apply the feedback, keep `status: pending`. Add a short `## Revision history` line at the end (`r2: dropped phase 2 per reviewer`).

## 5. Reviewer findings and `review-<n>.md`

Every reviewer agent returns findings in exactly this shape, one per line, nothing else after the list:

```
- severity: blocking | file: src/Orders.Api/Controllers/OrdersController.cs:42 | problem: cancel endpoint does not check order ownership | fix: load order by id AND caller tenant, return 404 otherwise
- severity: advisory | file: src/Orders.Application/Features/Cancel/CancelOrderHandler.cs:18 | problem: magic string "Shipped" | fix: use OrderStatus.Shipped
```

If there are no findings, the reviewer returns `- none`.

`blocking` = breaks an AC, breaks a profile layer rule, security hole, data loss risk, missing test for an AC. Everything else is `advisory`.

The orchestrator writes `review-<n>.md`:

```markdown
# Review round <n>: <id>
reviewers: code-reviewer, security-reviewer
route reason: <from factory.py route>

## Blocking (<count>)
- [security-reviewer] src/...:42 — problem — fix

## Advisory (<count>)
- [code-reviewer] src/...:18 — problem — fix

## Deduped
- 2 findings merged (same file:line, same problem)
```

Dedupe rule: same file, lines within 3 of each other, same problem in substance. Keep the higher severity and list every reviewer that raised it.

## 6. `risk.md`

```markdown
# Risk: <id>
level: medium            <!-- final level -->
rules level: medium      <!-- from factory.py risk -->
raised by orchestrator: no — or — yes: <reason>

## Rule reasons
- medium: security gate 'semgrep' skipped
```

The final level may be higher than the rules level, never lower.

## 7. `pr-body.md`

```markdown
## <id>: <title>
Ticket: <link>

### What changed
- Phase 1: …
- Phase 2: …

### Acceptance criteria
- [x] AC1 — covered by `CancelOrderHandlerTests.Cancels_pending_order`
- [x] AC2 — …

### Deterministic gates (round <n>)
| gate | status |
|---|---|
| build | pass |
| test | pass |
| secret-regex | pass |
| semgrep | skipped (not installed) |

### Review
<k> blocking fixed over <r> rounds; open advisory items:
- …

### Risk: <level>
<reasons>

Implementation record: `docs/adlc/<id>/implementation.md` · spec and full trail: `docs/adlc/<id>/`

---
Produced by the software factory. A human must review and merge this PR.
```

## 8. `escalation.md`

```markdown
# Escalation: <id>
phase: gates | review | build
reason: ci_round limit (2) reached | review_round limit (2) reached | builder blocked | spec question

## Open items
- <failing gate + last 30 log lines> or <open blocking findings>

## What a human should decide
- …

## Resume
Fix or decide, then run `/software-factory <id>` again. State is in state.json.
```

## 9. `implementation.md`

The permanent record of what was actually built for the ticket. Write it from git, the builder reports and the gate/review files, not from the spec. Someone reading it after merge should not need the PR to understand the change.

```markdown
# Implementation: <id> <title>
ticket: <link or "pasted">
branch: factory/<id> (base <base>)
pr: <url, or "not created: no remote">
spec: spec.md (revision <n>, approved by <who> at <when>)

## Summary
2-4 sentences: what the system does now that it didn't before, in user terms.

## Changes by phase
### Phase 1: <name>
- commits: `b87a5ce PRICE-12: phase 1 add apply_coupon with SAVE10/SAVE25`
- files:
  - `pricing/discount.py`: added `COUPONS` map and `apply_coupon(total_cents, code)`; normalises the code (strip + upper) and reuses `percent_off`
  - `tests/test_discount.py`: 4 tests, one per AC
- design notes: why it was done this way when not obvious (e.g. "unknown code raises ValueError to match the profile convention")

## Acceptance criteria to tests
| AC | test | result |
|---|---|---|
| AC1 | `tests/test_discount.py::test_apply_coupon_known_codes` | pass |

## Deviations from spec
None. — or — each difference from spec.md and why (decided by builder / reviewer finding / user).

## Data, config and dependencies
Migrations, schema, config keys, feature flags, new or upgraded packages. "None" when none: say it explicitly.

## Verification
- gates (round <n>): build pass · test pass (6 passed) · secret-regex pass · semgrep skipped
- review: <rounds> rounds, <k> blocking fixed, open advisory: …
- risk: <level> (<main reason>)
- verify locally: `<profile test command>`

## Known limitations and follow-ups
- … (open advisory findings, out-of-scope items, follow-up tickets such as PAY-91)
```

# Ticket sources and PR targets

## 1. Identify the source from the ticket reference

| Reference looks like | Source | Ticket id used for `docs/adlc/<id>/` |
|---|---|---|
| `https://dev.azure.com/<org>/<project>/_workitems/edit/<n>` or `https://<org>.visualstudio.com/...` | ADO Cloud | `ADO-<n>` |
| `https://tfs.realpage.com/...` URL with `_workitems/edit/<n>` | TFS On-Prem | `TFS-<n>` |
| `PROJ-123` (regex `^[A-Z][A-Z0-9]+-\d+$`) or `https://<site>.atlassian.net/browse/PROJ-123` | Jira | `PROJ-123` |
| bare number like `4521` or `#4521` | ambiguous | ask: "ADO Cloud or TFS On-Prem?" (and the org for ADO Cloud) |
| pasted text / exported JSON with no live link | pasted | use the id in the text, else ask the user for one |

If the user named a source in their own words ("TFS story 4521"), trust that over the table.

## 2. Fetch

**ADO Cloud**: `mcp__claude_ai_RealPage_Azure_DevOps_Cloud__get_work_item`
- `workItemId` (number), `organizationId` = the org slug from the URL (e.g. `Realpage-Azure`, never a URL). If unknown, call `list_organizations` first.
- `expand: "all"` to get relations (parent feature, linked items).

**TFS On-Prem**: `mcp__claude_ai_RealPage_TFS_On-Prem__tfs_get_work_item`
- `workItemId`, `includeComments: true` (discussion often holds the real requirements).

**Jira**: `mcp__claude_ai_Atlassian_MCP__getJiraIssue`
- `cloudId`: call `getAccessibleAtlassianResources` once and reuse it; `issueIdOrKey`: the key or URL; `view: "evidence"` so custom fields (acceptance criteria, story points) and issue links come back.
- Comments are not included. Call `listJiraIssueComments` if the description is thin.

If a call fails (connector not connected, auth, 404): tell the user exactly which connector failed and ask them to either fix it or paste the ticket text. Do not invent ticket content.

## 3. Field map to `ticket.md`

| ticket.md field | ADO / TFS field | Jira field |
|---|---|---|
| Title | `System.Title` | `summary` |
| Type | `System.WorkItemType` | `issuetype.name` |
| State | `System.State` | `status.name` |
| Description | `System.Description` (HTML, convert to markdown) | `description` |
| Acceptance criteria | `Microsoft.VSTS.Common.AcceptanceCriteria` (HTML) | AC custom field if present, else the AC section of the description |
| Parent / links | `relations` (Parent, Related) | `parent`, `issuelinks` |
| Area / component | `System.AreaPath` | `components` |
| Comments | TFS `includeComments`; ADO discussion via relations/history if needed | `listJiraIssueComments` |

Missing acceptance criteria is common. Do not fill it in silently: note "no AC on ticket" in `ticket.md`. The spec-writer will derive them and list them as needing confirmation at the plan gate.

## 4. Comment back on the ticket

Used twice: after the plan gate decision, and after the PR is open. Keep comments short and factual.

- **ADO Cloud**: `mcp__claude_ai_RealPage_Azure_DevOps_Cloud__update_work_item` with `workItemId`, `organizationId`, `comment` (HTML, e.g. `<p>Software factory: plan approved by …</p>`). Do not change state, fields or assignee.
- **TFS On-Prem**: `mcp__claude_ai_RealPage_TFS_On-Prem__tfs_update_work_item` with `workItemId` and a `comment` in the same way.
- **Jira**: `mcp__claude_ai_Atlassian_MCP__addOrEditJiraIssueComment` with `cloudId`, `issueIdOrKey`, `commentBody` (markdown).
- **Pasted** source: skip, and say so.

If posting fails, record it in `state.json` notes and continue. A failed comment never blocks the pipeline.

## 5. PR target from the git remote

Run `git remote get-url origin` in the main checkout.

| Remote contains | Create the PR with |
|---|---|
| `github.com` | `gh pr create --base <base> --head factory/<id> --title "<id>: <title>" --body-file docs/adlc/<id>/pr-body.md` |
| `dev.azure.com` or `visualstudio.com` | `mcp__claude_ai_RealPage_Azure_DevOps_Cloud__create_pull_request`: `organizationId`, `projectId`, `repositoryId` (parsed from the remote URL `https://dev.azure.com/<org>/<project>/_git/<repo>`), `sourceRefName: refs/heads/factory/<id>`, `targetRefName: refs/heads/<base>`, `workItemRefs: [<n>]` when the ticket is ADO |
| `tfs.realpage.com` | `mcp__claude_ai_RealPage_TFS_On-Prem__tfs_create_pull_request` with the same fields minus `organizationId` |
| no remote / anything else | do not create a PR. Report the branch name and stop |

Push first (`git push -u origin factory/<id>`). Never merge, never set auto-complete, never approve the PR yourself.

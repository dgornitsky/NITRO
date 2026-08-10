# Submit Intake Request — Analysis & Recommendations

Review of `Topics/Submit Requests` (Copilot Studio topic, `nod_NITROIntakeAgent`) against the
behaviour the canvas app already implements in `screens/scrReview.txt`, `screens/scrPMOQueue.txt`,
and `screens/App.OnStart.txt`.

**Summary:** the topic reads as a skeleton. Its own `modelDescription` promises five things —
set status, create the audit record, invoke workflow processing, handle success/failure, and
communicate the outcome — and the current node graph delivers roughly one and a half of them.
Nothing is written to Dataverse, so a "successful" submit through the agent leaves the request
in `Draft` and invisible to the PMO queue. The findings below are ordered by severity.

---

## Blockers

### B1 — Nothing is persisted; the submit is a no-op

`Topics/Submit Requests:15-22` sets `Global.VarRequestStatus` and `Global.varSubmissionTimestamp`.
These are *conversation* variables. They live for the duration of the chat session and are then
discarded. There is no `InvokeConnectorAction`, no `InvokeFlowAction`, no HTTP call — nothing
touches the `Project Intake Requests` table.

The canvas equivalent is `screens/scrReview.txt:454-465`:

```powerfx
_submitted: Patch(
    'Project Intake Requests',
    varProjectRec,
    {
        'Project Intake Status': If(...),
        nod_SubmittedBy: varAppUser.'Email Address (emailaddress)'
    }
)
```

Consequence: the user is told (indirectly) that the request moved to PMO review, the row still
says `Draft`, and `scrPMOQueue.OnVisible` (`screens/scrPMOQueue.txt:11-19`) never picks it up.
Silent data loss from the user's point of view.

**Fix:** call a Power Automate flow (recommended — see [Proposed flow contract](#proposed-flow-contract))
or a Dataverse connector action, and branch on its result.

### B2 — The topic has no record identifier

There is no `Global.VarRequestId` / `Topic.RequestId` anywhere in the file. Even once B1 is fixed,
the topic has no way to say *which* row to update. The app keys off the primary column
`'Project Intake Request'` (`screens/scrIntakeWizard.txt:1668-1672`).

**Fix:** accept the request GUID as a topic input and fall back to a global set by the intake
topic. Guard on blank before doing anything else.

### B3 — Status value is not a member of the choice set

`Topics/Submit Requests:19` writes the string `Under PMO Review`. The Dataverse global choice
`nod_pr_status_choice` contains exactly: `Draft`, `Submitted`, `PMO Review`, `IT Estimate`,
`Approved`, `Rejected` (derived from usage across `screens/`).

`Under PMO Review` matches none of them. A write with that value fails; a comparison against it
silently returns false everywhere downstream — the PMO triage filter
(`screens/scrPMOQueue.txt:14-16`), the My Requests status chips
(`screens/scrMyRequests.txt:53`), and the badge colour switches
(`screens/scrHome.txt:361-362`, `screens/scrMyRequests.txt:523-524`).

It is also the wrong *lifecycle stage*. `PMO Review` is not the post-submit status — it is set
later, when IT returns an estimate (`screens/scrITEstimate.txt:178`) or when PMO actively picks
the item up (`screens/scrPMOQueue.txt:608`). The correct post-submit status is `Submitted` or
`IT Estimate`, per B4.

### B4 — Classification routing is missing; everything is forced to PMO

The app routes on the gate flags (`screens/scrReview.txt:448-452`):

| Classification | Target status | Effect |
|---|---|---|
| Just Do It, **or** neither PMO-triage nor steering trigger | `IT Estimate` | straight to the IT estimate queue |
| PMO triage **or** steering committee trigger | `Submitted` | into the PMO triage queue |

The topic sends 100% of requests to PMO review unconditionally. Every Just-Do-It and standard
project submitted through the agent is misrouted, bypassing the fast path the app was built
around and adding queue load the PMO does not expect.

**Fix:** carry `VarJDI`, `VarRequiresPMOTriage`, `VarHasSteeringTrigger` from the classification
topic and mirror the `scrReview` expression exactly. If the agent cannot classify, it should
route to `Submitted` *and say so*, rather than implying a decision it did not make.

### B5 — Validation runs *after* the state mutation, with no rollback

Order of operations at `Topics/Submit Requests:14-32`:

1. set status to submitted
2. set submission timestamp
3. *then* check whether the required fields are blank
4. if blank → "cannot be submitted yet"

The request is stamped as submitted before anyone checks it is submittable, and nothing undoes
the stamp on the failure branch. Right now the blast radius is limited because the variables are
in-memory only (B1) — the moment B1 is fixed, this becomes a corrupted-record bug.

**Fix:** validate → confirm → mutate → persist → report. Never mutate before the guard.

### B6 — Broken variable binding on the missing-info handoff

`Topics/Submit Requests:28` tests `Global.problemStatementText`.
`Topics/Submit Requests:38-40` binds the `CaptureNeed` output to `Topic.problemStatementText`.

Different scopes, different variables. `CaptureNeed` can return a perfectly good problem
statement and the global the condition reads stays blank. Combined with F1 below, the user can be
asked for the same information indefinitely.

**Fix:** bind to `Global.problemStatementText`, or read `Topic.problemStatementText` in the
condition — one scope, consistently.

---

## Functional gaps

### F1 — The missing-info branch is a dead end

After `CaptureNeed` returns (`Topics/Submit Requests:34-41`) the topic simply ends. It does not
re-validate and it does not resume the submission. The user answered the question and the request
still is not submitted, with no message explaining that.

Worse, `CaptureNeed` is invoked whenever *any* of the three fields is blank — including when the
missing field is the **title** or the **category**. A user missing only a category is asked to
restate their problem, which changes nothing, and the loop cannot converge.

**Fix:** branch per missing field to the topic that collects that field, then loop back to
re-validate (bounded — see F6), then continue the submit.

### F2 — No Dataverse write of `nod_SubmittedBy`

The app stamps the submitter on submit (`screens/scrReview.txt:463`). Every "my requests" view is
filtered on that column — `screens/scrHome.txt:22`, `screens/scrMyRequests.txt:37`. A request
submitted by the agent without it never appears in the requester's own list.

**Fix:** stamp `nod_SubmittedBy` from `System.User.Email` as part of the submit write.

### F3 — No success message; the user is never told the outcome

On the happy path the topic hands off to `GenerateAuditPackage` (`Topics/Submit Requests:43-45`)
and says nothing at all. The app shows "Request submitted successfully!" or "Request submitted and
routed directly to IT Estimate." and navigates to My Requests (`screens/scrReview.txt:471-479`).

The agent should confirm at minimum: that it submitted, the resulting status, which queue it
landed in, and what happens next.

### F4 — No error handling

The `modelDescription` explicitly promises "handle success or failure responses". There is no
failure path anywhere in the file. Every Patch in the app is wrapped
(`screens/scrReview.txt:444, 481`; `screens/scrIntakeWizard.txt:1514, 1565`) and reports
`FirstError.Message`.

**Fix:** branch on the flow's success output; on failure, tell the user plainly, keep the request
in its pre-submit status, and offer the app as a fallback path. Do not report success by default.

### F5 — No double-submit guard

Nothing checks the current status. "Submit it" said twice re-stamps the timestamp and re-triggers
`GenerateAuditPackage`, producing duplicate audit records for one request.

**Fix:** if the status is anything other than `Draft`, respond with the existing status and
submission time instead of resubmitting.

### F6 — No confirmation step before an irreversible action

Submitting moves the request out of the user's control and into a queue. There is no
`Question` node asking the user to confirm. The app makes this an explicit button press with a
label that states the destination — `Submit to PMO ✓` / `Submit to IT ✓`
(`screens/scrReview.txt:483`).

**Fix:** a yes/no confirmation that names the destination queue, plus a turn limit on any
re-collection loop so the user can always back out.

### F7 — Validation set does not match the app's required fields

The topic requires: problem statement, title, category (`Topics/Submit Requests:28`).

The wizard's own gate requires title, sponsor, category, business problem
(`screens/scrIntakeWizard.txt:1579-1586`), and Save Draft additionally requires a benefit amount
(`screens/scrIntakeWizard.txt:1503`). Not checked by the topic: **Sponsor Name**, **Benefit
Amount**, **IT Systems Impacted**, and the **dynamic category answers**
(`colDynamicAnswers`, persisted as JSON at `screens/scrIntakeWizard.txt:1624-1635`) — which are
mandatory for categories that define them.

A request submitted through the agent can therefore be less complete than one submitted through
the app, and lands in the PMO queue missing fields the PMO expects.

Also, `IsBlank()` does not catch whitespace-only input. Use `IsBlank(Trim(...))`.

### F8 — `GenerateAuditPackage` is called with no inputs and no outputs

`Topics/Submit Requests:43-45` has neither an `input:` binding nor an `output:` binding. The audit
topic receives no request ID, no status, no timestamp, no submitter, and returns no confirmation
that the package was created. If it reads globals, that coupling is invisible and fragile; if it
does not, it cannot possibly produce a correct package.

The app's audit entries carry structured context — `EventType`, actor, timestamp, notes
(`screens/scrITEstimate.txt:215-220`, `screens/scrPMOQueue.txt:469-472`). Match that shape.

### F9 — `Untitled_uOl` is an unnamed placeholder topic

`Topics/Submit Requests:52-54` calls `nod_NITROIntakeAgent.topic.Untitled_uOl`. An auto-generated
name in a committed artifact is unshippable — nobody can tell what it does, and it strongly
suggests an unfinished branch. Presumably this should be the review/approve-summary topic.

### F10 — No authorization check

Nothing verifies the caller owns the request. The app scopes every list by
`nod_SubmittedBy = varAppUser.'Email Address (emailaddress)'`, but the agent has no such guard —
given a request ID, it would submit someone else's request.

**Fix:** verify `System.User.Email` matches the record's `nod_SubmittedBy` (or that the user is
PMO/Admin, per the role flags in `screens/App.OnStart.txt:207-211`) before submitting.

---

## Correctness details

### C1 — `Now()` should be `UTCNow()`

`Topics/Submit Requests:22`. Dataverse datetime columns are stored in UTC; `Now()` returns local
time in the agent's locale. Submissions land with a skewed timestamp, which matters because the
queues sort on time (`screens/scrPMOQueue.txt:20-21`).

Separately: check whether a submission-timestamp column even exists. The app surfaces
"Date Submitted" from `createdon` (`screens/App.OnStart.txt:347`), which is the *creation* date,
not the submission date — so either the write needs a real target column, or `varSubmissionTimestamp`
is meaningless.

### C2 — `varSubmissionTimestamp` is a dead assignment

It is written at `Topics/Submit Requests:21-22` and never read, never persisted, never shown.
Either wire it into the Dataverse write and the confirmation message, or delete it.

### C3 — Blank-safe the approval check

`Topics/Submit Requests:13` — `=Global.VarSummaryApproved = true`. If the variable was never set,
the comparison is blank-vs-true and falls to the else branch, which is the safe direction, but the
intent is clearer and the behaviour guaranteed with `=Coalesce(Global.VarSummaryApproved, false)`.

### C4 — Variable naming is inconsistent

Four conventions in one 57-line file: `Global.VarSummaryApproved`, `Global.VarRequestStatus`
(PascalCase `Var`), `Global.varSubmissionTimestamp` (camelCase `var`), and
`Global.problemStatementText` (no prefix at all). Pick one — the app uses `var` + PascalCase
(`varProjectRec`, `varIsSaving`) — and apply it everywhere.

### C5 — `intent: {}` — the topic cannot be triggered by classic orchestration

`Topics/Submit Requests:7` is an empty intent with no trigger phrases. With generative
orchestration enabled, `modelDescription` carries the routing; with it disabled, this topic is
unreachable. Add trigger phrases regardless — they cost nothing and make the topic robust to an
orchestration-mode change.

### C6 — `inputType: {}` / `outputType: {}` are empty

`Topics/Submit Requests:56-57`. The topic is entirely global-variable-driven, which makes it
non-composable (no caller can pass it a request) and untestable in isolation (no result to
assert on). Declare `RequestId` in, and `SubmissionSucceeded` / `ResultingStatus` out.

### C7 — The topic contradicts its own description

`modelDescription` ends with "Do not collect or modify intake information." The topic then calls
`CaptureNeed`, which exists to collect intake information. Contradictory instructions in a
description degrade generative-orchestration routing quality. Restate as: *if information is
missing, hand off to the topic that collects it, then return.*

---

## Proposed flow contract

Recommendation: put the write behind a single Power Automate flow rather than a raw Dataverse
connector action. It keeps routing, audit, and notification atomic and testable in one place, it
matches "invoke workflow processing" in the description, and it gives the topic one success flag
to branch on.

**`Submit Intake Request` — inputs**

| Name | Type | Notes |
|---|---|---|
| `RequestId` | string (GUID) | primary key of `Project Intake Requests` |
| `SubmittedBy` | string | `System.User.Email` — flow re-validates ownership server-side |
| `TargetStatus` | string | `Submitted` or `IT Estimate`, per B4 |
| `SubmissionTimestampUtc` | string (ISO 8601) | from `UTCNow()` |

**Outputs**

| Name | Type | Notes |
|---|---|---|
| `Succeeded` | boolean | single branch point for the topic |
| `ResultingStatus` | string | echo of the persisted status — display this, never the requested one |
| `RequestTitle` | string | for the confirmation message |
| `ErrorMessage` | string | shown verbatim on failure, as the app does with `FirstError.Message` |

**Flow responsibilities**

1. Re-read the row and re-check ownership and current status server-side (do not trust the
   client) — reject if it is not `Draft`.
2. Patch `'Project Intake Status'` and `nod_SubmittedBy`.
3. Write the audit record with the same `EventType` shape the app uses.
4. Notify the destination queue owner.
5. Return `Succeeded` plus the persisted status.

Server-side re-validation covers F5 and F10 even if a future caller forgets the client-side guard.

---

## What a corrected flow looks like

1. Resolve `RequestId` (input → global → **stop and ask** if blank) — B2
2. Load the record; verify ownership — F10
3. Guard: already submitted? → report existing status, stop — F5
4. Guard: summary approved? → if not, hand to the review topic — existing behaviour, keep
5. Validate the full required-field set on the *record*, not on chat variables — F7
6. Missing → name the specific fields, hand to the right collector, re-validate, bounded — F1, B6
7. Compute target status from the classification flags — B4
8. Confirm with the user, naming the destination queue — F6
9. Call the flow — B1
10. Branch on `Succeeded`:
    - success → set globals from the *returned* status, run `GenerateAuditPackage` **with inputs**,
      confirm to the user with title, status, and next step — F3, F8
    - failure → keep the prior status, surface `ErrorMessage`, offer the app as fallback — F4
11. Return `SubmissionSucceeded` / `ResultingStatus` to the caller — C6

A revised topic implementing all of the above is in `Topics/Submit Requests.proposed.yaml`.

---

## Verification note

`Topics/Submit Requests` is the only agent topic committed to this repository. `CaptureNeed`,
`GenerateAuditPackage`, and `Untitled_uOl` are referenced but not present, so the analysis of the
handoffs (F1, F8, F9) is based on the call sites and on how the canvas app performs the equivalent
work — not on those topics' actual contracts. Global variable names used in the proposal
(`VarRequestId`, `VarJDI`, `VarRequiresPMOTriage`, `VarHasSteeringTrigger`) must be reconciled
against whatever the classification topic actually sets.

Exporting the remaining topics into `Topics/` would make the whole agent reviewable the way the
screens already are, and would let this kind of cross-topic binding error (B6) be caught by
reading the repo.

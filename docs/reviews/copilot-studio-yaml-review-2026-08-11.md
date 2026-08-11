# Copilot Studio YAML Review — NITRO Intake Agent

**Date:** 2026-08-11
**Branch reviewed:** `Topics` (at `4b9403e`)
**Reviewer:** Automated code review
**Files in scope:** 9 topic definitions under `Topics/`

> **Other formats.** This Markdown is the source of truth. A filterable HTML page, a 32-page
> PDF, structured JSON, and Claude Design cards are generated from it — see
> [`README.md`](README.md) in this directory. Edit here and rebuild; don't edit an output.

---

## How to read this document

Each file gets a section containing a findings table ordered **High → Medium → Low**. Findings are numbered (e.g. `V-H1`) so they can be referenced in tickets. Where a fix is more than a one-liner, a copy-pasteable YAML block follows the table under **Key fixes**.

Categories are **BP** (Best Practice / schema correctness) and **NITRO** (alignment with the NITRO Solution Design Document).

---

## What this was reviewed against

The NITRO Document was located at `docs/NITRO — Executive Briefing.pdf` — *"NITRO · Solution Design Document · Executive Briefing"*, v1.0, May 2026, marked CONFIDENTIAL / INTERNAL USE ONLY. The standards it defines, and which this review applies:

| Standard | Source | Definition |
|---|---|---|
| Status model | p.4 | `Draft` → `Submitted` → `PMO Review` → `Submitted to IT` → `Approved` / `Rejected` |
| Governance classification | p.3 | A **5-question gate** (~60 seconds) producing exactly one of `Just Do It`, `PMO Triage`, `Steering Committee` |
| The 5 gate questions | p.3 | Q1 work needed outside your team · Q2 shared resource from another department · Q3 how well the solution is understood · Q4 estimated duration · Q5 intended to generate or protect revenue |
| Roles | p.6 | Administrator, PMO Manager, Approver, IT Estimate Mgr, Contributor — one Dataverse user registry, enforced at the application layer |
| Audit | p.4 | *"Every significant action is written to an append-only audit trail in Dataverse."* |
| Classification changes | p.3 | *"The PMO can adjust it during triage — and every change is recorded in the audit log with a documented reason."* |
| Prism | p.7 | Roadmap item **#4**, post-launch, *"contingent on API availability"* — **not** MVP |
| Jira | p.7 | Roadmap item **#1**, post-launch — **not** MVP |
| Tenant boundary | p.5 | *"no data ever leaves the NOD tenant in v1"* |

These were corroborated against the Power Apps source in `screens/`, which uses the Dataverse choice `nod_pr_status_choice.'PMO Review'` and the literals `"Just Do It"` (9 uses), `"PMO Triage"` (12), `"Steering Committee"` (3). The app is the working reference implementation of the doc's model; the agent should match both.

---

## Files reviewed

All 9 files parse as valid YAML (`yaml.safe_load`). None carries a `.yaml` / `.yml` extension.

| # | File | Lines | High | Med | Low |
|---|---|---:|---:|---:|---:|
| 1 | `Initiate New Project Request Intake` | 47 | 2 | 5 | 1 |
| 2 | `Discover Business Need and Intake Requirements` | 139 | 3 | 5 | 2 |
| 3 | `Clarify Request Type and Governance Attributes` | 111 | 4 | 4 | 2 |
| 4 | `Validate Intake Summary Before Submission` | 262 | 4 | 5 | 2 |
| 5 | `Submit Intake Request for Workflow Processing` | 57 | 6 | 4 | 2 |
| 6 | `Generate Intake Audit Documentation` | 23 | 3 | 6 | 2 |
| 7 | `Analyze Business Impact and Request Readiness` | 423 | 4 | 9 | 3 |
| 8 | `Review Intake for PMO Governance Compliance` | 509 | 6 | 8 | 3 |
| 9 | `Process Automated Email-Based Intake Requests` | 22 | 3 | 2 | 1 |
| | **File-level total** | **1,593** | **35** | **48** | **18** |
| — | Cross-cutting (§10) | — | 2 | 5 | 3 |

### Topic IDs and the call graph

Topic IDs in this agent do not match their display names. Confirmed mapping:

| Topic ID | Display name | Source |
|---|---|---|
| `topic.CaptureNeed` | `Discover Business Need and Intake Requirements` | Confirmed by owner |
| `topic.GenerateAuditPackage` | `Generate Intake Audit Documentation` | Inferred — sole audit-package topic |
| `topic.Untitled` | `Clarify Request Type and Governance Attributes` | Inferred from reference direction |
| `topic.Untitled_uOl` | `Validate Intake Summary Before Submission` | Confirmed by self-reference at that file's L56 |
| `topic.Untitled_Jsa` | `Submit Intake Request for Workflow Processing` | Inferred from reference direction |

With `CaptureNeed` resolved, the intake call graph is fully traceable:

```mermaid
graph TD
    I["Initiate New Project Request Intake"] -->|L44| D["Discover Business Need<br/>(topic.CaptureNeed)"]
    D -->|L126| C["Clarify / Classify Request Type<br/>(topic.Untitled)"]
    C -->|L108| V["Validate Intake Summary<br/>(topic.Untitled_uOl)"]
    V -->|L259, No-branch only| S["Submit Intake Request<br/>(topic.Untitled_Jsa)"]
    S -->|L45| G["Generate Intake Audit Documentation<br/>(topic.GenerateAuditPackage)"]
    S -->|L37 repair path| D
    S -->|L54 not approved| V
    V -.->|Yes-branch: no elseActions| X["DEAD END — V-H1"]

    style X fill:#7f1d1d,color:#fff
    style D fill:#78350f,color:#fff
    style S fill:#78350f,color:#fff
```

The `S → D` edge at `Submit:37` is a cycle back into full discovery, and it is the root of S-H4, S-H5 and S-H6 below.

### Known gaps in the export

Two things are still absent from the branch. They are recorded as findings, but if they exist in the Copilot Studio environment and simply were not exported, the associated findings should be re-checked rather than actioned:

- **Agent manifest / settings file** — absent. No bot definition, no solution metadata.
- **System topics** — no `Conversation Start`, `Fallback`, `On Error`, `Escalate`, `Multiple Topics Matched`, `Signed In`, `Goodbye`, or `Reset Conversation`.

Both `topic.CaptureNeed` and `topic.GenerateAuditPackage` are now accounted for, so no dialog reference in the agent is unresolved.

---

## 1. `Initiate New Project Request Intake`

Entry point. Greets the user, stamps a correlation ID, writes an `IntakeStarted` audit row via flow, then hands off to `CaptureNeed`.

| ID | Sev | Cat | Issue | Location | Suggested fix |
|---|---|---|---|---|---|
| I-H1 | High | NITRO | The audit flow's `success` output is bound to `Global.VarSuccess` and then never read. An audit write can fail silently. NITRO p.4 requires *every significant action* to be written to the append-only trail; intake start is currently best-effort. | L34–37 | Add a `ConditionGroup` on `Global.VarSuccess` with retry + user-visible failure. See fix below. |
| I-H2 | High | BP | `Global.auditCorrelationIdText = Text(Now())` is not a correlation ID. Two users starting intake in the same second collide, and the value is locale-dependent, so audit rows cannot be reliably joined. | L18–19 | `value: =GUID()` |
| I-M1 | Med | BP | Flow inputs use positional names `text`, `text_1` … `text_7`. Nothing at the call site says which slot is status, which is email, which is the problem statement. Any reordering in the flow silently corrupts every audit row. | L23–32 | Rename the flow's inputs to semantic names (`eventName`, `correlationId`, `requestId`, …) and rebind. |
| I-M2 | Med | BP | Hardcoded literals `"IntakeStarted"` and `"Draft"`, plus a hardcoded `flowId` GUID. The GUID breaks on ALM promotion to UAT/Prod. | L25, L32, L39 | Move status strings to a shared global; move `flowId` to an environment variable. |
| I-M3 | Med | BP | Reads `Global.VarProblemStatement`, which nothing on this path ever writes. The audit row always records `"(not yet captured)"`. | L31 | Either drop the field or move the audit write to after capture. |
| I-M4 | Med | BP | `BeginDialog` binds output `problemStatementText: Global.problemStatementText` from `CaptureNeed` (= file 2). File 2 *declares* `problemStatementText` in its `outputType` but never assigns it — it writes `Global.problemDescription` instead. The binding is schema-valid and resolves against a real declared output, so nothing errors; it just always writes blank. This is the confirmed root of the D-H1 / CC-2 data loss. | L45–47 | Fix D-H1 in file 2; this binding then works unchanged. |
| I-M5 | Med | BP | `intent: {}` — no trigger phrases. See §10 CC-6. | L7 | Add trigger phrases. |
| I-L1 | Low | BP | No `EndDialog`; no `inputType` / `outputType` declared, unlike the other topics. | L47 | Add explicit `inputType: {}` / `outputType: {}` for consistency. |

### Key fixes

**I-H1 / I-H2 — make the audit write verifiable:**

```yaml
    - kind: SetVariable
      id: setVariable_YQRHFn
      variable: Global.AuditCorrelationId
      value: =GUID()

    - kind: InvokeFlowAction
      id: invokeFlowAction_BG4y4o
      input:
        binding:
          eventName: ="IntakeStarted"
          correlationId: =Global.AuditCorrelationId
          requestId: =Coalesce(Global.VarProjectIntakeRequestId, "(not yet captured)")
          userDisplayName: =System.User.DisplayName
          userEmail: =System.User.Email
          eventTimestamp: =Now()
          problemStatement: =Coalesce(Global.problemStatementText, "(not yet captured)")
          requestStatus: ="Draft"
      output:
        binding:
          success: Global.VarAuditWriteSucceeded
      flowId: =Environment.NITRO_AuditFlowId

    - kind: ConditionGroup
      id: conditionGroup_AuditCheck
      conditions:
        - id: conditionItem_AuditFailed
          condition: =Not(Global.VarAuditWriteSucceeded = true)
          actions:
            - kind: SendActivity
              id: sendActivity_AuditFailed
              activity: I couldn't start an auditable record for this request. Please contact the PMO before continuing — I don't want you to lose your work.
            - kind: EndDialog
              id: endDialog_AuditFailed
```

Note `GUID()` also resolves the `Global.auditCorrelationIdText` / `Global.AuditCorrelationId` naming split described in CC-7; this snippet standardises on `Global.AuditCorrelationId`.

---

## 2. `Discover Business Need and Intake Requirements`

Captures the free-text business need, optionally probes once for more detail, creates the Dataverse request record via flow with retry, then hands off.

| ID | Sev | Cat | Issue | Location | Suggested fix |
|---|---|---|---|---|---|
| D-H1 | High | BP | **The captured description is lost at the topic boundary.** This topic writes `Global.problemDescription`. Its `outputType` declares `problemStatementText` — which is never assigned. Four downstream topics read `Global.problemStatementText`. The user's answer never reaches classification, summary, or submission. | L18, L63, L134–139 | Write to `Global.problemStatementText` throughout. See fix below. |
| D-H2 | High | BP | `dialog: nod_NITROIntakeAgent.topic.Untitled` — placeholder topic ID as the success hand-off. | L126 | Rename the topic ID in Copilot Studio, or reference `topic.ClassifyRequestType`. |
| D-H3 | High | BP | The probe counter is dead logic. `Global.NeedProbeCount` is set to `0` at L44, then tested `< 1` at L50 — always true. Worse, the re-prompt at L57–69 overwrites `problemDescription` and is never re-validated, so a second short answer passes straight through. The guard achieves nothing. | L40–69 | Remove the counter, or loop with re-validation. See fix below. |
| D-M1 | Med | BP | `GotoAction` back to `question_rYtlPL` on a blank answer has no retry ceiling — an unbounded loop with no escape. | L30–38 | Add a counter and an escalation path, mirroring the pattern already used at L94–122. |
| D-M2 | Med | BP | Three Power Fx idioms for the same concept in one file: `IsBlank(...)` (L34), `= Blank()` (L98, L114), `And` (L50) vs `&&` (L98). | L34, L50, L98, L114 | Standardise on `IsBlank()` and the named operators `And` / `Or`. |
| D-M3 | Med | BP | `inputType.problemStatementText` is declared but never read in the topic body. | L128–132 | Remove, or consume it to support resuming a draft. |
| D-M4 | Med | BP | Hardcoded `flowId: c3d4732b-...`. | L92 | Move to an environment variable. |
| D-M5 | Med | BP | `intent: {}` — no trigger phrases. | L7 | See §10 CC-6. |
| D-L1 | Low | BP | `allowLatencyMessage: false` on a flow that writes to Dataverse. If the write is slow the user sees nothing at all. | L79–80 | Set to `true`. |
| D-L2 | Low | NITRO | `sensitivityLevel: None` on free-text prompts that invite systems, sponsors, deadlines, and revenue detail. The NITRO document is marked CONFIDENTIAL and p.5 commits to data staying in-tenant. | L28, L68 | Raise to an appropriate sensitivity level so the value is masked in transcripts and telemetry. |

### Key fixes

**D-H1 — one variable, end to end.** Replace `Global.problemDescription` with `Global.problemStatementText` at L18, L34, L50, L63 and L85, and assign the output before the topic ends:

```yaml
    - kind: Question
      id: question_rYtlPL
      interruptionPolicy:
        allowInterruption: true
      variable: Global.problemStatementText
      prompt: |-
        Tell me about what you need.

        Feel free to include things like:
        1. Which systems might be involved
        2. Who's sponsoring it
        3. Any deadlines, and whether there's a cost or revenue benefit — I'll help organize the details afterward.
      entity:
        kind: StringPrebuiltEntity
        sensitivityLevel: None
```

and in the flow binding at L82–86:

```yaml
      input:
        binding:
          email: =System.User.Email
          text: =Global.problemStatementText
          text_1: =System.Conversation.Id
```

**D-H3 — a probe loop that actually re-validates:**

```yaml
    - kind: SetVariable
      id: bArNRF
      displayName: initialize probe counter
      variable: Topic.NeedProbeCount
      value: 0

    - kind: ConditionGroup
      id: v7Bwdg
      conditions:
        - id: PIhJSv
          condition: =Len(Trim(Global.problemStatementText)) < 15 And Topic.NeedProbeCount < 2
          actions:
            - kind: SetVariable
              id: uSHBeS
              variable: Topic.NeedProbeCount
              value: =Topic.NeedProbeCount + 1

            - kind: Question
              id: rWeiog
              displayName: Problem Statement Clarification
              interruptionPolicy:
                allowInterruption: true
              variable: Global.problemStatementText
              prompt: Can you tell me a bit more about what's not working, or what you're trying to achieve?
              entity:
                kind: StringPrebuiltEntity
                sensitivityLevel: None

            - kind: GotoAction
              id: reprobe
              actionId: v7Bwdg
```

The counter is scoped `Topic.` rather than `Global.` — it is loop state, not conversation state, and leaving it global leaks a stale value into later topics.

---

## 3. `Clarify Request Type and Governance Attributes`

Generates a title, then asks eight free-text questions covering sponsor, systems, category, benefit, deadline, revenue, scope, and use cases.

| ID | Sev | Cat | Issue | Location | Suggested fix |
|---|---|---|---|---|---|
| C-H1 | High | NITRO | **The NITRO governance gate is not implemented.** p.3 specifies a five-question gate producing `Just Do It` / `PMO Triage` / `Steering Committee`. This topic asks eight *different* free-text questions and never derives a classification. Nothing downstream can route by governance path, and the Power Apps side (`"PMO Triage"` ×12) expects one. | whole topic | Add the five gate questions as closed lists and derive the outcome. See fix below. |
| C-H2 | High | BP | Filename says **"Clarify"**, `modelDisplayName` says **"Classify"**. Two different names for one topic makes it unsearchable and ambiguous in review. | L2 vs filename | Pick one — "Classify" matches the content and the doc's language — and rename both. |
| C-H3 | High | BP | Reads `Global.problemStatementText` at L12, which no topic writes (see D-H1). The generated title is derived from a blank string, so every request gets a meaningless title. | L12 | Fixed by D-H1. |
| C-H4 | High | BP | `dialog: nod_NITROIntakeAgent.topic.Untitled_uOl` — placeholder topic ID. | L108 | Rename the topic ID. |
| C-M1 | Med | BP | `SearchAndSummarizeContent` is used as a general text generator with no knowledge source attached. That node is for grounded search over knowledge; using it for title generation is unsupported and returns blank when no source matches. There is also no fallback if `VarRequestTitle` comes back empty. | L9–12 | Use a generative prompt action, and guard the result. See fix below. |
| C-M2 | Med | BP | All eight questions use `StringPrebuiltEntity`. Category, deadline and revenue impact are all closed-domain in the app and the doc, but here they are free text — so no downstream logic can branch on them deterministically. | L18–104 | Convert category, deadline band and revenue impact to `ClosedListEntity`. |
| C-M3 | Med | BP | No validation or blank handling on any of the eight answers, and no confirmation. A user can answer "idk" to all eight and proceed. | L18–104 | Add `IsBlank` guards on the fields that gate submission (`VarProjectCategory` at minimum, per `Submit:28`). |
| C-M4 | Med | BP | `intent: {}` — no trigger phrases. | L7 | See §10 CC-6. |
| C-L1 | Low | BP | Eight near-identical `Question` blocks, 87 lines of copy-paste. | L18–104 | Acceptable in Copilot Studio, but consider a question-loop over a collection if the list grows. |
| C-L2 | Low | BP | `inputType: {}` / `outputType: {}` are empty although the topic produces nine globals consumed by three other topics. The contract is invisible. | L110–111 | Declare the outputs. |

### Key fixes

**C-H1 — the five-question gate.** Insert before the hand-off at L106, replacing nothing that exists today:

```yaml
    - kind: Question
      id: question_gate1_outsideTeam
      interruptionPolicy:
        allowInterruption: true
      variable: Global.VarGateOutsideTeam
      prompt: Will this need work from anyone outside your own team?
      entity:
        kind: EmbeddedEntity
        sensitivityLevel: None
        definition:
          kind: ClosedListEntity
          items:
            - id: Yes
              displayName: Yes
            - id: No
              displayName: No
        displayName: EmbeddedEntity-GateOutsideTeam

    - kind: Question
      id: question_gate4_duration
      interruptionPolicy:
        allowInterruption: true
      variable: Global.VarGateDuration
      prompt: Roughly how long do you expect this to take?
      entity:
        kind: EmbeddedEntity
        sensitivityLevel: None
        definition:
          kind: ClosedListEntity
          items:
            - id: Under1Month
              displayName: Less than a month
            - id: OneToThreeMonths
              displayName: One to three months
            - id: OverThreeMonths
              displayName: More than three months
        displayName: EmbeddedEntity-GateDuration
```

Repeat the same shape for Q2 (shared resource from another department), Q3 (how well the solution is understood) and Q5 (generates or protects revenue), then derive the outcome:

```yaml
    - kind: SetVariable
      id: setVariable_GovernancePath
      variable: Global.VarGovernancePath
      value: |-
        =If(
            Global.VarGateDuration = "OverThreeMonths" Or Global.VarGateSharedResource = "Yes",
            "Steering Committee",
            Global.VarGateOutsideTeam = "Yes" Or Global.VarGateSolutionClarity = "Unclear",
            "PMO Triage",
            "Just Do It"
        )
```

The three output literals match the Power Apps source exactly. **Confirm the threshold logic with the PMO before shipping** — the doc describes the inputs and the three outcomes on p.3 but does not publish the decision table, so the rule above is inferred from the descriptions ("low-complexity, short-duration"; "moderate complexity or cross-team"; "high complexity, long duration, or cross-departmental") and needs sign-off.

**C-M1 — guard the generated title:**

```yaml
    - kind: ConditionGroup
      id: conditionGroup_TitleFallback
      conditions:
        - id: conditionItem_TitleBlank
          condition: =IsBlank(Trim(Global.VarRequestTitle))
          actions:
            - kind: Question
              id: question_ManualTitle
              interruptionPolicy:
                allowInterruption: true
              variable: Global.VarRequestTitle
              prompt: I couldn't draft a title for this one. What should we call it?
              entity:
                kind: StringPrebuiltEntity
                sensitivityLevel: None
```

---

## 4. `Validate Intake Summary Before Submission`

Displays the captured summary, asks for confirmation, and on "No" attempts to match a named field and update it.

| ID | Sev | Cat | Issue | Location | Suggested fix |
|---|---|---|---|---|---|
| V-H1 | High | BP | **Answering "Yes, looks good" is a dead end.** `branchOnConfirm` has a single condition for `No` and **no `elseActions`**. The `Yes` path falls off the end of the topic. `Global.VarSummaryApproved = true` and the hand-off to Submit are both nested inside the *No* branch (L251–259), so the only route to submission is to say "No" and then successfully change a field. The happy path cannot submit a request. | L52–56, L251–259 | Add an `elseActions` approval branch. See fix below. |
| V-H2 | High | BP | Field matching uses ordered substring tests. `cond_description` (L102) matches on `"need"` and is evaluated **second**. The natural answer *"I need to change the deadline"* matches it first and silently overwrites the problem statement with the new deadline text. Similar collisions: `"date"` (L167) matches "update"; `"cost"` (L180) matches "cost centre". | L101–102, L167, L180 | Replace substring matching with a closed list. See fix below. |
| V-H3 | High | BP | After one successful field update the topic goes straight to Submit (L257–259). The summary is never redisplayed and no second correction is possible. A user with two mistakes cannot fix both. | L251–259 | Loop back to `showSummary` after each update. |
| V-H4 | High | BP | The escalation message promises *"Let me connect you with the PMO team so they can help directly — they'll follow up on your request shortly"* and then simply calls `EndDialog`. There is no transfer, no notification flow, no ticket. The user is told help is coming when nothing has been triggered. | L244–249 | Either invoke a real notification flow, or change the copy to state what actually happens. See fix below. |
| V-M1 | Med | BP | Placeholder topic IDs in the choice comparison (`Untitled_uOl`, L56) and the hand-off target (`Untitled_Jsa`, L259). | L56, L259 | Rename topic IDs; the L56 comparison must be updated in lockstep or the condition silently stops matching. |
| V-M2 | Med | BP | The summary renders `{Global.problemStatementText}` (L21), never populated — see D-H1. "Description" is always blank in the review the user is asked to approve. | L21 | Fixed by D-H1. |
| V-M3 | Med | NITRO | The summary omits the governance classification. Per NITRO p.3 the classification is *"shown to the requestor before they proceed"*. It is not shown here, and C-H1 means it is never computed. | L17–29 | Add the classification line once C-H1 lands. |
| V-M4 | Med | BP | No blank handling in the summary — unanswered fields render as bare labels with nothing after them. | L17–29 | Wrap each in `Coalesce(..., "(not provided)")`. |
| V-M5 | Med | BP | `Topic.VarFieldToChange` is free text where a closed list of the ten summary fields is available. | L63–67 | See V-H2 fix. |
| V-L1 | Low | BP | `Global.VarSummaryApproved` is never reset on entry. If the user re-enters the topic after a prior approval, the stale `true` persists into `Submit`. | L252–255 | Set to `false` at the top of the topic. |
| V-L2 | Low | BP | Ten duplicated `SetVariable` + `markMatched` pairs, 129 lines. | L88–216 | Collapsed by the V-H2 fix. |

### Key fixes

**V-H1 / V-H3 — make the happy path reachable and loop corrections.** Add `elseActions` to `branchOnConfirm` (this is the single most important change in the review):

```yaml
    - kind: ConditionGroup
      id: branchOnConfirm
      conditions:
        - id: cond_needsChange
          condition: =Topic.VarConfirmChoice = 'nod_NITROIntakeAgent.topic.ValidateIntakeSummary.main.confirmQuestion'.No
          actions:
            # ... existing correction logic ...
            # replace the terminal BeginDialog at L257-259 with:
            - kind: SendActivity
              id: confirmFieldUpdated
              activity: Got it — I've updated that. Here's the revised summary.
            - kind: GotoAction
              id: backToSummary
              actionId: showSummary

      elseActions:
        - kind: SetVariable
          id: setSummaryApproved
          variable: Global.VarSummaryApproved
          value: true

        - kind: BeginDialog
          id: startSubmitTopic
          dialog: nod_NITROIntakeAgent.topic.SubmitIntakeRequest
```

Move `setSummaryApproved` and the Submit hand-off out of the nested `checkMatchOutcome.elseActions` into this new `elseActions` block. Note the qualified name in the condition at L56 must be updated to whatever the topic is renamed to.

**V-H2 — closed list instead of substring matching.** Replace the `askWhatToChange` question and collapse `applyFieldUpdate` (L85–216) to explicit ID matching:

```yaml
            - kind: Question
              id: askWhatToChange
              interruptionPolicy:
                allowInterruption: true
              variable: Topic.VarFieldToChange
              prompt: No problem — which one would you like to change?
              entity:
                kind: EmbeddedEntity
                sensitivityLevel: None
                definition:
                  kind: ClosedListEntity
                  items:
                    - id: Title
                      displayName: Title
                    - id: Description
                      displayName: Description
                    - id: Sponsor
                      displayName: Sponsor
                    - id: Category
                      displayName: Category
                    - id: SystemsAffected
                      displayName: Systems Affected
                    - id: EstimatedBenefit
                      displayName: Estimated Benefit
                    - id: Deadline
                      displayName: Deadline
                    - id: RevenueImpact
                      displayName: Revenue Impact
                    - id: Scope
                      displayName: Scope
                    - id: UseCases
                      displayName: Key Use Cases
                displayName: EmbeddedEntity-FieldToChange
```

A closed list also removes the need for `Topic.VarFieldMatched`, `Topic.VarChangeRetryCount`, `checkMatchOutcome` and `checkRetryLimit` entirely — the recogniser handles the no-match case — cutting roughly 130 lines and resolving V-L2.

**V-H4 — make the escalation real:**

```yaml
                      elseActions:
                        - kind: InvokeFlowAction
                          id: notifyPMOOfStuckIntake
                          input:
                            binding:
                              userEmail: =System.User.Email
                              requestId: =Global.VarProjectIntakeRequestId
                              reason: ="User could not complete summary validation"
                          output:
                            binding:
                              success: Topic.VarEscalationSent
                          flowId: =Environment.NITRO_PMOEscalationFlowId

                        - kind: SendActivity
                          id: escalateAfterFailedMatch
                          activity: I've let the PMO team know you need a hand with this request — they'll follow up with you directly.

                        - kind: EndDialog
                          id: endAfterEscalation
```

If no escalation flow exists yet, change the copy instead so it does not promise contact: *"I'm having trouble with that. Your request is saved as a draft — please reach out to the PMO directly and reference it."*

---

## 5. `Submit Intake Request for Workflow Processing`

Gates on summary approval, sets status and timestamp, checks required fields, and hands off to the audit package topic.

| ID | Sev | Cat | Issue | Location | Suggested fix |
|---|---|---|---|---|---|
| S-H1 | High | BP | `value: Now()` has no `=` prefix, so it is a **literal string**, not a function call. `Global.varSubmissionTimestamp` stores the seven characters `Now()`. Any downstream date maths or Dataverse write of this value fails. | L21–22 | `value: =Now()` |
| S-H2 | High | NITRO | Status is set to `"Under PMO Review"`. That value appears nowhere in the NITRO doc or the app. The doc (p.4) and the Power Apps source both use `PMO Review` (`nod_pr_status_choice.'PMO Review'`). Worse, p.4 sequences submission as `Submitted` first, with `PMO Review` reached only after the PMO Manager triages — this topic skips a lifecycle stage. | L18–19 | `value: "Submitted"` and let PMO triage advance it. See fix below. |
| S-H3 | High | BP | The `modelDescription` promises to *"invoke workflow processing, handle success or failure responses, and communicate the outcome to the user."* None of that exists: no `InvokeFlowAction`, no success/failure branch, no confirmation message. On the happy path the user is told nothing at all. | whole topic | Add the flow invoke and outcome handling. See fix below. |
| S-H4 | High | BP | The missing-information branch sends a message, calls `CaptureNeed`, and then **ends**. It never returns to the submission check, so a user who fills the gap still has to restart. | L28–40 | `GotoAction` back to `conditionGroup_AWafsy` after capture. |
| S-H5 | High | BP | **The repair path creates a duplicate Dataverse request.** `CaptureNeed` is `Discover Business Need and Intake Requirements` (file 2), a full discovery topic — not a targeted field-repair dialog. Every entry into it unconditionally runs the create-request flow at file 2 L77–92, whose output `newrequestid` overwrites `Global.VarProjectIntakeRequestId`. So a submission missing one field spawns a second intake record and the original request ID is lost. File 2 then hands off to Classify (its L126), re-asking all eight classification questions. | L34–40 | Do not reuse the discovery topic for repair. See fix below. |
| S-H6 | High | BP | **The required-field guard can never be satisfied.** It tests `IsBlank(Global.problemStatementText)`, which is blank on every normal path (D-H1) — so the repair branch is *always* taken. The repair then binds its result to `Topic.problemStatementText` (S-M1), a different scope, leaving the global still blank. The condition is structurally unsatisfiable: no number of repair cycles can make it false. | L28, L40 | Fix D-H1, and bind to `Global.problemStatementText`. See fix below. |
| S-M1 | Med | BP | Output binds to `Topic.problemStatementText` — the only use of `Topic.` scope for this value anywhere in the agent, and it is not declared in `inputType`/`outputType`. | L40 | Bind to `Global.problemStatementText`. |
| S-M2 | Med | NITRO | Status is written to a Copilot Studio global only. The app stores it in the Dataverse choice column `'Project Intake Status'`. Nothing here persists — the status change is invisible to the PMO Queue. | L18–19 | Patch Dataverse via flow, not just a global. |
| S-M3 | Med | BP | `Global.varSubmissionTimestamp` uses a lowercase `var` prefix, unlike the `Var`/bare conventions elsewhere, and is never read by any topic. | L21–22 | Rename or remove. |
| S-M4 | Med | BP | `intent: {}` — no trigger phrases. | L7 | See §10 CC-6. |
| S-L1 | Low | BP | `=Global.VarSummaryApproved = true` — redundant comparison. | L13 | `=Global.VarSummaryApproved` |
| S-L2 | Low | BP | `dialog: nod_NITROIntakeAgent.topic.Untitled_uOl` — placeholder ID. | L54 | Rename the topic ID. |

### Key fixes

**S-H1 / S-H2 / S-H3 — correct values, real submission, real feedback:**

```yaml
            - kind: SetMultipleVariables
              id: setVariable_Feg2dq
              assignments:
                - variable: Global.VarRequestStatus
                  value: "Submitted"
                - variable: Global.VarSubmissionTimestamp
                  value: =Now()

            # ... after the required-field check passes ...

            - kind: InvokeFlowAction
              id: invokeFlowAction_SubmitRequest
              input:
                binding:
                  requestId: =Global.VarProjectIntakeRequestId
                  requestStatus: =Global.VarRequestStatus
                  submittedOn: =Global.VarSubmissionTimestamp
                  correlationId: =Global.AuditCorrelationId
              output:
                binding:
                  success: Global.VarSubmitSucceeded
              flowId: =Environment.NITRO_SubmitFlowId

            - kind: ConditionGroup
              id: conditionGroup_SubmitOutcome
              conditions:
                - id: conditionItem_SubmitFailed
                  condition: =Not(Global.VarSubmitSucceeded = true)
                  actions:
                    - kind: SendActivity
                      id: sendActivity_SubmitFailed
                      activity: I couldn't submit your request just now. It's saved as a draft — please try again shortly, or contact the PMO.
                    - kind: EndDialog
                      id: endDialog_SubmitFailed
              elseActions:
                - kind: SendActivity
                  id: sendActivity_SubmitOk
                  activity: |-
                    Your request has been submitted.

                    **Request:** {Global.VarRequestTitle}
                    **Status:** {Global.VarRequestStatus}

                    The PMO will triage it and you'll be able to track progress in NITRO at any time.
```

The confirmation message reflects NITRO p.2's *"Every requestor sees current status at any time without contacting the PMO"* — today the user submits into silence.

**S-H4 / S-H5 / S-H6 — repair in place instead of re-running discovery.** Replace the whole missing-information branch at L28–40. This asks only for what is actually missing, writes to the global the guard reads, creates no second Dataverse record, and re-checks with a ceiling:

```yaml
                - id: conditionItem_9A35Cq
                  condition: |-
                    =IsBlank(Global.problemStatementText)
                     Or IsBlank(Global.VarRequestTitle)
                     Or IsBlank(Global.VarProjectCategory)
                  actions:
                    - kind: ConditionGroup
                      id: conditionGroup_RepairCeiling
                      conditions:
                        - id: conditionItem_TooManyRepairs
                          condition: =Topic.VarRepairAttempts >= 2
                          actions:
                            - kind: SendActivity
                              id: sendActivity_RepairGaveUp
                              activity: I still don't have everything needed to submit this. Your request is saved as a draft — please contact the PMO and they'll help you finish it.
                            - kind: EndDialog
                              id: endDialog_RepairGaveUp

                    - kind: SetVariable
                      id: incrementRepairAttempts
                      variable: Topic.VarRepairAttempts
                      value: =Topic.VarRepairAttempts + 1

                    - kind: SendActivity
                      id: sendActivity_RmnjTz
                      activity: Almost there — I just need a couple more details before I can submit this.

                    - kind: ConditionGroup
                      id: conditionGroup_RepairDescription
                      conditions:
                        - id: conditionItem_NeedDescription
                          condition: =IsBlank(Global.problemStatementText)
                          actions:
                            - kind: Question
                              id: repairDescription
                              interruptionPolicy:
                                allowInterruption: true
                              variable: Global.problemStatementText
                              prompt: Can you describe what you need, in a sentence or two?
                              entity:
                                kind: StringPrebuiltEntity
                                sensitivityLevel: None

                    - kind: ConditionGroup
                      id: conditionGroup_RepairTitle
                      conditions:
                        - id: conditionItem_NeedTitle
                          condition: =IsBlank(Global.VarRequestTitle)
                          actions:
                            - kind: Question
                              id: repairTitle
                              interruptionPolicy:
                                allowInterruption: true
                              variable: Global.VarRequestTitle
                              prompt: What should we call this request?
                              entity:
                                kind: StringPrebuiltEntity
                                sensitivityLevel: None

                    - kind: ConditionGroup
                      id: conditionGroup_RepairCategory
                      conditions:
                        - id: conditionItem_NeedCategory
                          condition: =IsBlank(Global.VarProjectCategory)
                          actions:
                            - kind: Question
                              id: repairCategory
                              interruptionPolicy:
                                allowInterruption: true
                              variable: Global.VarProjectCategory
                              prompt: What area does this fall under?
                              entity:
                                kind: StringPrebuiltEntity
                                sensitivityLevel: None

                    - kind: GotoAction
                      id: recheckRequiredFields
                      actionId: conditionGroup_AWafsy
```

Initialise `Topic.VarRepairAttempts` to `0` at the top of the topic. Note the ceiling is load-bearing: without it, the `GotoAction` back to `conditionGroup_AWafsy` is an unbounded loop for as long as D-H1 is unfixed.

---

## 6. `Generate Intake Audit Documentation`

Resolves the `GenerateAuditPackage` reference from `Submit`. Announces that it is generating an audit package, builds a string, and announces that it is submitting it.

| ID | Sev | Cat | Issue | Location | Suggested fix |
|---|---|---|---|---|---|
| A-H1 | High | NITRO | **No audit record is written.** There is no `InvokeFlowAction`, no connector call, no Dataverse write — the topic sets one in-memory variable and ends. This is the topic `Submit` hands off to for the audit trail, so NITRO p.4's *"every significant action is written to an append-only audit trail in Dataverse"* is unmet on the submission path. | whole file | Add a Dataverse write. See fix below. |
| A-H2 | High | BP | The "audit package" contains **no request data**. It is a hardcoded paragraph describing the agent itself — its name, purpose, child agents, review areas. No title, problem statement, sponsor, category, status, requester or correlation ID. It is not traceability evidence for any request. | L16 | Build from request variables. See fix below. |
| A-H3 | High | BP | `{System.CurrentTime}` sits inside a plain quoted string with no `=` prefix, so nothing is interpolated — the literal text `{System.CurrentTime}` is stored as the "Review Date". Separately, `System.CurrentTime` is not a documented Copilot Studio system variable; the correct call is `Now()`. | L16 | `& Text(Now(), "yyyy-mm-dd hh:mm") &` inside an `=` expression. |
| A-M1 | Med | BP | The user is told *"Submitting NITRO audit package to Agent Auditor"* — a statement that is false (nothing is submitted) and that exposes internal agent architecture to a requestor. | L20 | Remove, or replace with a neutral confirmation once A-H1 is fixed. |
| A-M2 | Med | BP | `Global.NITROAuditPackage` is written and never read by any topic in the agent (verified across all 9 files). | L15 | Consume it in the audit write, or drop the variable. |
| A-M3 | Med | NITRO | No correlation-ID linkage. Neither `Global.auditCorrelationIdText` (set in `Initiate`) nor `Global.AuditCorrelationId` (set in the email topic) is referenced, so this package cannot be joined to the audit rows those topics create. | L13–16 | Include the correlation ID. See fix below. |
| A-M4 | Med | BP | References an *"Agent Auditor"* child agent and *"Child Agents:"* in the payload. No such agent, topic, or connector exists anywhere in the branch. | L16 | Remove the claim, or wire up the child agent. |
| A-M5 | Med | BP | `Global.NITROAuditPackage` uses neither the `Var` prefix nor the bare camelCase used elsewhere — a fourth naming convention. See §10 CC-2. | L15 | `Global.VarAuditPackage`. |
| A-M6 | Med | BP | `intent: {}` — no trigger phrases. | L7 | See §10 CC-6. |
| A-L1 | Low | BP | `inputType: {}` — the topic accepts no request identifier, so it cannot target a specific request and is not reusable across the PMO review or email-intake paths. | L22–23 | Accept `requestId` as input. |
| A-L2 | Low | BP | The payload is a single 600-character line using double spaces as pseudo-formatting. Unreadable in diffs and unmaintainable. | L16 | Use a YAML block scalar. |

### Key fixes

**A-H1 / A-H2 / A-H3 / A-M3 — an audit package that contains the request and is actually persisted:**

```yaml
inputType:
  properties:
    requestId:
      displayName: requestId
      type: String

beginDialog:
  kind: OnRecognizedIntent
  id: main
  intent: {}
  actions:
    - kind: SetVariable
      id: setVariable_B0pzko
      variable: Global.VarAuditPackage
      value: |-
        ="Request ID: " & Coalesce(Global.VarProjectIntakeRequestId, "(unknown)") &
        " | Title: " & Coalesce(Global.VarRequestTitle, "(none)") &
        " | Status: " & Coalesce(Global.VarRequestStatus, "(none)") &
        " | Governance path: " & Coalesce(Global.VarGovernancePath, "(not classified)") &
        " | Sponsor: " & Coalesce(Global.VarSponsorName, "(none)") &
        " | Category: " & Coalesce(Global.VarProjectCategory, "(none)") &
        " | Problem statement: " & Coalesce(Global.problemStatementText, "(none)") &
        " | Submitted by: " & System.User.Email &
        " | Correlation ID: " & Coalesce(Global.AuditCorrelationId, "(none)") &
        " | Generated: " & Text(Now(), "yyyy-mm-dd hh:mm")

    - kind: InvokeFlowAction
      id: invokeFlowAction_WriteAuditRecord
      input:
        binding:
          eventName: ="AuditPackageGenerated"
          correlationId: =Global.AuditCorrelationId
          requestId: =Global.VarProjectIntakeRequestId
          auditPayload: =Global.VarAuditPackage
          userEmail: =System.User.Email
          eventTimestamp: =Now()
      output:
        binding:
          success: Topic.VarAuditWritten
      flowId: =Environment.NITRO_AuditFlowId

    - kind: ConditionGroup
      id: conditionGroup_AuditOutcome
      conditions:
        - id: conditionItem_AuditFailed
          condition: =Not(Topic.VarAuditWritten = true)
          actions:
            - kind: SendActivity
              id: sendActivity_AuditFailed
              activity: Your request was submitted, but I couldn't write the audit record. Please notify the PMO so they can reconcile it.
      elseActions:
        - kind: SendActivity
          id: sendActivity_AuditOk
          activity: Audit record created for this request.

    - kind: EndDialog
      id: endDialog_AuditDone
```

The `Global.VarGovernancePath` line depends on C-H1 landing; until then it resolves to `(not classified)`, which is at least honest. Because NITRO p.4 specifies an **append-only** trail, the target flow must insert a new row — it must not patch an existing audit record.

---

## 7. `Analyze Business Impact and Request Readiness`

Verifies the caller is an active PMO member or admin, looks up a request by title or number, and emits an advisory readiness report.

| ID | Sev | Cat | Issue | Location | Suggested fix |
|---|---|---|---|---|---|
| B-H1 | High | BP | Hardcoded Dataverse org URL `https://orgceafc36e.crm.dynamics.com`. NITRO is entering UAT with Q3 2026 go-live (p.7); this breaks on every environment promotion and will silently point UAT at the dev org. | L16 | Replace with an environment variable. See fix below. |
| B-H2 | High | BP | No error handling on `InvokeConnectorAction`. If the Dataverse call fails, `Topic.VerifyPMOResult` is blank and `CountRows(Topic.VerifyPMOResult.value)` at L334 errors, dropping the user with no message. | L9–28, L334 | Guard with `IsBlank` before the row count. See fix below. |
| B-H3 | High | BP | The report prints `{Global.problemStatementText}` (L407), but the lookup flow writes the description to `Global.VarProblemStatement` (L360). Different variables — **"Description on file" is always blank**, which is exactly the field a readiness review exists to assess. | L360, L407 | Use one variable in both places. |
| B-H4 | High | BP | `Global.VarProjectIntakeRequestId` receives the user's free-text *title or number* at L342, then the flow overwrites it with a real ID at L362. Because it is `Global.`, a failed lookup leaves search text sitting in the request-ID variable for every subsequent topic in the conversation. | L342, L362 | Capture the search term into `Topic.VarRequestSearchTerm`. See fix below. |
| B-M1 | Med | BP | The `MultipleMatches` branch says *"Please enter the exact request number"* and immediately calls `EndDialog`. The user is asked a question they are given no opportunity to answer. | L382–392 | `GotoAction` back to `question_RequestLookup`. |
| B-M2 | Med | BP | `NotFound` dead-ends with no retry. A typo means restarting the topic. | L372–380 | Add a bounded retry loop. |
| B-M3 | Med | BP | Raw JSON (`{Topic.MultipleMatchesJson}`) is dumped into the chat window. | L389 | Have the flow return a formatted list, or render with `Concat`. |
| B-M4 | Med | BP | The OData `$filter` is built by string concatenation on `System.User.Email` with no escaping. An address containing an apostrophe breaks the filter; more generally this is OData injection via an identity-derived value. | L13 | Escape the value, or use a flow with a typed parameter. |
| B-M5 | Med | NITRO | Binds `prismsynced` → `Global.varPrismSynced` and `requiresprism` → `Topic.varRequiresPrism`. NITRO p.7 places Prism at roadmap **#4**, post-launch and *"contingent on API availability"*, and this topic's own `modelDescription` forbids Prism work. | L363–364 | Remove until the Prism roadmap item is scheduled. |
| B-M6 | Med | BP | The "Estimate Readiness Checklist" is three hardcoded lines that all say *"review description below"*. No assessment is performed, contradicting the `modelDescription` promise of *"structured recommendations."* Note file 8 implements a real version of this — see B-M12. | L401–405 | Port the Check1/Check2 logic from `Review Intake for PMO Governance Compliance:426–450`. |
| B-M7 | Med | BP | `question_RequestLookup` is the only `Question` in the agent with no `interruptionPolicy`. | L340–346 | Add `interruptionPolicy: { allowInterruption: true }`. |
| B-M8 | Med | BP | Three naming conventions inside one binding block: `Topic.varMatchStatus`, `Topic.ProjectCategory`, `Global.varPrismSynced`. | L356–365 | Standardise — see §10 CC-2. |
| B-M9 | Med | BP | The 320-line PMO verification block is duplicated verbatim in file 8. | L9–328 | Extract to a shared subtopic — see §10 CC-4. |
| B-L1 | Low | BP | ~300 lines of `dynamicOutputSchema` describing 40+ columns when `$select` requests only 5. | L27–327 | Trim to the selected columns. |
| B-L2 | Low | BP | `Topic.ProjectCategory` and `Topic.SponsorName` are bound from the flow and never used. | L361, L365 | Remove the bindings. |
| B-L3 | Low | BP | Hardcoded `connectionReference` and `flowId` GUIDs. | L22–24, L367 | Environment variables. |

### Key fixes

**B-H1 — environment variable for the org URL** (apply identically at file 8, L16):

```yaml
          organization: =Environment.NITRO_DataverseOrgUrl
```

**B-H2 / B-H4 — guard the connector result and stop overloading the ID variable:**

```yaml
    - kind: ConditionGroup
      id: conditionGroup_LookupFailed
      conditions:
        - id: conditionItem_NoResponse
          condition: =IsBlank(Topic.VerifyPMOResult)
          actions:
            - kind: SendActivity
              id: sendActivity_LookupError
              activity: I couldn't verify your access just now — that's a system issue, not a permissions problem. Please try again in a moment.
            - kind: EndDialog
              id: endDialog_LookupError

    - kind: ConditionGroup
      id: conditionGroup_AccessCheck
      conditions:
        - id: conditionItem_Verified
          condition: |-
            =CountRows(Topic.VerifyPMOResult.value) > 0
             And First(Topic.VerifyPMOResult.value).nod_isactive = true
             And (First(Topic.VerifyPMOResult.value).nod_ispmo = true
                  Or First(Topic.VerifyPMOResult.value).nod_isadmin = true)
          actions:
            - kind: Question
              id: question_RequestLookup
              interruptionPolicy:
                allowInterruption: true
              variable: Topic.VarRequestSearchTerm
              prompt: Please enter the request title or request number.
              entity:
                kind: StringPrebuiltEntity
                sensitivityLevel: None

            - kind: InvokeFlowAction
              id: invokeFlowAction_ResolveRequest
              input:
                binding:
                  text: =Topic.VarRequestSearchTerm
              output:
                binding:
                  currentstatus: Topic.CurrentStatus
                  matchstatus: Topic.MatchStatus
                  multiplematchesjson: Topic.MultipleMatchesJson
                  problemstatement: Global.problemStatementText
                  requestid: Global.VarProjectIntakeRequestId
                  requesttitle: Global.VarRequestTitle
                  sponsorname: Topic.SponsorName
              flowId: =Environment.NITRO_ResolveRequestFlowId
```

This also fixes B-H3 (`problemstatement` now lands in the variable the report reads), B-M5 (Prism bindings dropped), B-M7 and B-M8.

**B-M1 / B-M2 — bounded retry instead of dead ends:**

```yaml
                - id: conditionItem_MultipleMatches
                  condition: =Topic.MatchStatus = "MultipleMatches" And Topic.VarLookupAttempts < 3
                  actions:
                    - kind: SetVariable
                      id: incrementLookupAttempts
                      variable: Topic.VarLookupAttempts
                      value: =Topic.VarLookupAttempts + 1
                    - kind: SendActivity
                      id: sendActivity_MultipleMatchesMsg
                      activity: I found more than one match. Please enter the exact request number.
                    - kind: GotoAction
                      id: retryLookup
                      actionId: question_RequestLookup
```

Initialise `Topic.VarLookupAttempts` to `0` at the top of the topic, and keep a terminal branch for when the ceiling is hit.

---

## 8. `Review Intake for PMO Governance Compliance`

The PMO governance review. Verifies the caller, resolves a request, and evaluates a seven-point readiness checklist.

> **This file is truncated.** It ends mid-sentence at line 509 (`…It identifies what is present, what is`) with no closing of the `SendActivity`, no `EndDialog`, and no `inputType`/`outputType`. It still parses as valid YAML — the block scalar simply absorbs the partial text — so a YAML linter will not catch this. It was not re-exported when the other files were added, so it remains broken.

| ID | Sev | Cat | Issue | Location | Suggested fix |
|---|---|---|---|---|---|
| R-H1 | High | BP | **File truncated at line 509.** The readiness report is cut off mid-sentence, the topic has no `EndDialog`, and `inputType`/`outputType` are absent. | L509 | Re-export the topic from Copilot Studio. |
| R-H2 | High | BP | **No `elseActions` on `conditionGroup_AccessCheck`.** A non-PMO, non-admin user gets complete silence — no access-denied message, no alternative. File 7 handles this correctly at its L414–420; this file does not. | L336–339 | Add the denial branch. See fix below. |
| R-H3 | High | BP | All fourteen `Topic.VarCheck1…7Label` / `Evidence` variables are computed (L426–500) and **never rendered** — the report was truncated before reaching them. The entire governance assessment is discarded. | L426–500 | Restore the report body. See fix below. |
| R-H4 | High | BP | The report prints `{Global.VarRequestTitle}` (L504), but the flow writes the title to `Topic.RequestTitle` (L376). The report shows a stale or blank title. | L376, L504 | Bind the flow output to `Global.VarRequestTitle`. |
| R-H5 | High | BP | Hardcoded Dataverse org URL — same as B-H1. | L16 | See B-H1 fix. |
| R-H6 | High | BP | Check 2 parses LLM output with `Find("|", …)`. The prompt asks for a pipe, but if the model omits it `Find` returns blank, making `Left(text, -1)` and `Mid(text, blank+1, …)` error out mid-review with no guard. | L442–449 | Guard the delimiter. See fix below. |
| R-M1 | Med | BP | Same `Global.VarProjectIntakeRequestId` overload as B-H4 — free-text search term written into the request-ID global. | L352 | See B-H4 fix. |
| R-M2 | Med | BP | Checks 3, 4, 5 and 7 are hardcoded to `"Cannot assess"` with evidence claiming the data *"is not currently available in the intake record returned by lookup."* The data **is** collected — `VarScopeBoundaries`, `VarUseCases`, `VarSystemsAffected` and `VarSponsorName` are all captured in file 3. It is only the lookup flow that does not return them. | L451–500 | Extend the lookup flow to return these four columns, then implement the checks. |
| R-M3 | Med | BP | `Topic.MatchStatus` here vs `Topic.varMatchStatus` in file 7 — same flow output, two names. | L370 | Standardise. |
| R-M4 | Med | BP | `NotFound` and `MultipleMatches` dead-end, and raw JSON is shown to the user — identical to B-M1/B-M2/B-M3. | L390–406 | See B-M1 fix. |
| R-M5 | Med | BP | No error handling on the connector call. | L9–328 | See B-H2 fix. |
| R-M6 | Med | BP | The entire PMO verification block is duplicated from file 7. | L9–333 | See §10 CC-4. |
| R-M7 | Med | NITRO | Prism bindings (`prismsynced`, `requiresprism`) in an MVP topic. | L372, L377 | See B-M5. |
| R-M8 | Med | BP | OData filter string concatenation — same as B-M4. | L13 | See B-M4. |
| R-L1 | Low | BP | Six flow outputs bound and never used: `Benefit`, `RevenueImpact`, `ITSystemsImpacted`, `ProjectCategory`, `SponsorName`, `RequestId`. Several are exactly what R-M2 says are unavailable. | L366–379 | Consume them in checks 3–7, or remove. |
| R-L2 | Low | BP | ~290 lines of `dynamicOutputSchema` bloat. | L27–327 | Trim to selected columns. |
| R-L3 | Low | BP | `intent: {}` — no trigger phrases. | L7 | See §10 CC-6. |

### Key fixes

**R-H2 — add the access-denied branch.** Attach to `conditionGroup_AccessCheck`, matching file 7's pattern:

```yaml
      elseActions:
        - kind: SendActivity
          id: sendActivity_AccessDenied
          activity: This review is available to active PMO team members and administrators only. If you think you should have access, contact your NITRO administrator.
        - kind: EndDialog
          id: endDialog_AccessDenied
```

**R-H3 / R-H4 — restore the truncated report.** Replace the `SendActivity` at L502 onward:

```yaml
                - kind: SendActivity
                  id: sendActivity_ReadinessReport
                  activity: |-
                    **Request:** {Global.VarRequestTitle}
                    **Current status:** {Topic.CurrentStatus}

                    **Governance readiness review**
                    This review is advisory only. It identifies what is present and what is missing; it does not approve, reject, or reroute the request.

                    | # | Check | Result | Evidence |
                    |---|---|---|---|
                    | 1 | Problem and outcome stated | {Topic.VarCheck1Label} | {Topic.VarCheck1Evidence} |
                    | 2 | One coherent body of work | {Topic.VarCheck2Label} | {Topic.VarCheck2Evidence} |
                    | 3 | Scope boundaries documented | {Topic.VarCheck3Label} | {Topic.VarCheck3Evidence} |
                    | 4 | Named use cases | {Topic.VarCheck4Label} | {Topic.VarCheck4Evidence} |
                    | 5 | Known systems and dependencies | {Topic.VarCheck5Label} | {Topic.VarCheck5Evidence} |
                    | 6 | Constraints and assumptions | {Topic.VarCheck6Label} | {Topic.VarCheck6Evidence} |
                    | 7 | Named business owner | {Topic.VarCheck7Label} | {Topic.VarCheck7Evidence} |

                - kind: EndDialog
                  id: endDialog_ReviewDone

inputType: {}
outputType: {}
```

and correct the flow binding at L376 so the title resolves:

```yaml
                  requesttitle: Global.VarRequestTitle
```

**R-H6 — guard the LLM delimiter parse.** Replace L441–449:

```yaml
                - kind: ConditionGroup
                  id: conditionGroup_Check2Parse
                  conditions:
                    - id: conditionItem_Check2Malformed
                      condition: =IsBlank(Topic.VarCheck2Raw) Or Find("|", Topic.VarCheck2Raw) <= 1
                      actions:
                        - kind: SetVariable
                          id: setVariable_Check2LabelFallback
                          variable: Topic.VarCheck2Label
                          value: Cannot assess
                        - kind: SetVariable
                          id: setVariable_Check2EvidenceFallback
                          variable: Topic.VarCheck2Evidence
                          value: The coherence check could not be completed automatically. Please assess this manually.
                  elseActions:
                    - kind: SetVariable
                      id: setVariable_Check2Label
                      variable: Topic.VarCheck2Label
                      value: =Trim(Left(Topic.VarCheck2Raw, Find("|", Topic.VarCheck2Raw) - 1))
                    - kind: SetVariable
                      id: setVariable_Check2Evidence
                      variable: Topic.VarCheck2Evidence
                      value: =Trim(Mid(Topic.VarCheck2Raw, Find("|", Topic.VarCheck2Raw) + 1))
```

The `<= 1` test covers both the missing-pipe case and a leading pipe, either of which produces a negative or zero length argument to `Left`. The `Len(...)` third argument to `Mid` is also unnecessary — `Mid` runs to end of string by default.

Check 1 at L426–440 is well built — a real threshold test with generated evidence — and is the pattern the other six checks should follow.

---

## 9. `Process Automated Email-Based Intake Requests`

Intended to normalise email-originated intake. Currently 22 lines that set one variable.

| ID | Sev | Cat | Issue | Location | Suggested fix |
|---|---|---|---|---|---|
| E-H1 | High | BP | The topic is a stub. Its `modelDescription` promises to *"Extract, structure, and normalize intake information from staged email data"*; the body sets a correlation ID and ends. Nothing is extracted, structured, normalised, or persisted. | whole file | Implement, or remove from the branch until it is built. |
| E-H2 | High | BP | `inputType` declares `senderEmail` and `stagingRecordId` — neither is read anywhere in the body. There is no `outputType`, so the calling flow receives nothing back and cannot tell success from failure. | L14–22 | Consume the inputs; declare outputs. See fix below. |
| E-H3 | High | BP | Uses `OnRecognizedIntent` with `intent: {}` for what is by its own description an automation-only topic. With generative orchestration and no trigger phrases, the orchestrator can select this topic during a live chat — directly contradicting its instruction *"do not invoke for chat conversations, direct user interactions."* | L5–7 | Trigger from the flow via `BeginDialog` and keep it out of orchestration. See fix below. |
| E-M1 | Med | BP | `Global.AuditCorrelationId` here vs `Global.auditCorrelationIdText` in file 1 — two variables, one concept, never reconciled. | L11 | Standardise on `Global.AuditCorrelationId`. |
| E-M2 | Med | BP | `Text(Now())` as a correlation ID — same defect as I-H3. | L12 | `value: =GUID()` |
| E-L1 | Low | BP | No `EndDialog`. | L13 | Add one. |

### Key fixes

**E-H2 / E-H3 — consume the inputs and return an outcome:**

```yaml
kind: AdaptiveDialog
modelDisplayName: Process Automated Email-Based Intake Requests
modelDescription: Internal automation target. Invoked only by the NITRO email intake flow via BeginDialog. Not for chat orchestration.
beginDialog:
  kind: OnRecognizedIntent
  id: main
  intent: {}
  actions:
    - kind: SetVariable
      id: setVariable_EmailCorrelationId
      variable: Global.AuditCorrelationId
      value: =GUID()

    - kind: ConditionGroup
      id: conditionGroup_ValidateInputs
      conditions:
        - id: conditionItem_MissingInputs
          condition: =IsBlank(Topic.stagingRecordId) Or IsBlank(Topic.senderEmail)
          actions:
            - kind: SetVariable
              id: setVariable_FailOutcome
              variable: Topic.processingOutcome
              value: "Failed: missing stagingRecordId or senderEmail"
            - kind: EndDialog
              id: endDialog_MissingInputs

    - kind: InvokeFlowAction
      id: invokeFlowAction_NormalizeEmailIntake
      input:
        binding:
          stagingRecordId: =Topic.stagingRecordId
          senderEmail: =Topic.senderEmail
          correlationId: =Global.AuditCorrelationId
      output:
        binding:
          requestid: Global.VarProjectIntakeRequestId
          problemstatement: Global.problemStatementText
          success: Topic.VarNormalizeSucceeded
      flowId: =Environment.NITRO_EmailNormalizeFlowId

    - kind: SetVariable
      id: setVariable_Outcome
      variable: Topic.processingOutcome
      value: =If(Topic.VarNormalizeSucceeded = true, "Processed", "Failed: normalization error")

    - kind: EndDialog
      id: endDialog_EmailDone

inputType:
  properties:
    senderEmail:
      displayName: senderEmail
      type: String
    stagingRecordId:
      displayName: stagingRecordId
      type: String

outputType:
  properties:
    processingOutcome:
      displayName: processingOutcome
      description: Result of email intake normalization. "Processed" on success, otherwise a "Failed: <reason>" string for the calling flow to log.
      type: String
    requestId:
      displayName: requestId
      description: The Dataverse Project Intake Request ID created or updated from the staged email.
      type: String
```

For E-H3, the durable fix is configuration rather than YAML: mark the topic as unavailable to the orchestrator in Copilot Studio so it can only be reached by explicit `BeginDialog` from the email flow.

---

## 10. Cross-cutting findings

Agent-level issues that belong to no single file. Several are the aggregate view of file-level findings above and are not additive to the file totals.

| ID | Sev | Cat | Issue | Location | Suggested fix |
|---|---|---|---|---|---|
| CC-1 | High | BP | **No system topics and no agent manifest anywhere in the branch.** There is no `Fallback`, `On Error`, `Escalate`, `Conversation Start`, or `Multiple Topics Matched` topic. The agent has no global error handling, so every dead end catalogued above terminates the conversation in silence rather than falling back. | branch-wide | Export the system topics and customise `Fallback` and `On Error` at minimum. |
| CC-2 | High | BP | **Four competing names for the problem statement**, so it never survives a topic hand-off. Agent-wide there is exactly **one** unconditional write to `Global.problemStatementText` — file 1 L47, binding file 2's declared-but-never-assigned output, so it writes blank. The only real write is file 4 L106, reachable solely if a user opts to correct the description. Meanwhile file 2 writes `Global.problemDescription` (read nowhere), file 7's flow writes `Global.VarProblemStatement`, and file 8 uses `Topic.ProblemStatement`. Casing collides too: `Var` prefix, lowercase `var`, bare camelCase and bare PascalCase all appear, sometimes in one binding block. | files 1–5, 7, 8 | Standardise on `Global.problemStatementText`; adopt one casing convention agent-wide. |
| CC-3 | Med | BP | Topic IDs bear no relation to display names, and three remain auto-generated placeholders (`Untitled`, `Untitled_uOl`, `Untitled_Jsa`). Two more are opaque (`CaptureNeed` → *Discover Business Need*, `GenerateAuditPackage` → *Generate Intake Audit Documentation*) — resolvable only by asking the owner. `Validate Intake Summary Before Submission:56` embeds one placeholder in a Power Fx choice comparison, so renaming requires a coordinated edit or the condition silently stops matching. | files 1–5 | Rename topic IDs to match display names; update the L56 comparison in the same change. |
| CC-4 | Med | BP | The PMO verification block — `InvokeConnectorAction` plus its `dynamicOutputSchema` — is duplicated near-verbatim between files 7 and 8: **640 of those two files' 932 lines**. Any change to the role model must be made twice. | file 7 L9–328, file 8 L9–328 | Extract to a single `VerifyPMOAccess` subtopic returning `isVerifiedPMO` as a boolean, and `BeginDialog` into it from both. |
| CC-5 | Med | BP | Environment-specific values hardcoded throughout: one Dataverse org URL (×2), one connection reference GUID (×2), and three distinct flow GUIDs. None is parameterised. There is no working ALM path from dev to UAT to production, and NITRO is entering UAT now with Q3 2026 go-live (p.7). | files 1, 2, 6, 7, 8 | Move every GUID and URL to Power Platform environment variables. |
| CC-6 | Med | BP | `intent: {}` on **all nine topics** — the agent has zero trigger phrases. Routing depends entirely on generative orchestration over `modelDescription`. The descriptions are well written and mutually exclusive, which mitigates this, but there is no deterministic fallback if orchestration is disabled or misroutes, and no way to test routing coverage. | all files, L7 | Add 5–10 trigger phrases per topic as a deterministic floor. |
| CC-7 | Med | BP | Two correlation-ID variables (`Global.auditCorrelationIdText`, `Global.AuditCorrelationId`), both assigned `Text(Now())`, never joined. Neither is a GUID; both collide under concurrent use and are locale-dependent. Audit rows written by file 1 cannot be correlated with the package built by file 6. | file 1 L18, file 6, file 9 L11 | One variable, `Global.AuditCorrelationId`, assigned `=GUID()`. |
| CC-8 | Low | BP | No file carries a `.yaml` or `.yml` extension. Editors, YAML language servers, and CI linting all skip them — which is why the truncation in file 8 (R-H1) went unnoticed. | all files | Rename to `*.yaml` and add a YAML lint step in CI. |
| CC-9 | Low | BP | An empty 1-byte file named `AI Topic` sits at the repo root. | `/AI Topic` | Delete, or move into `Topics/` if it was meant to be a real topic. |
| CC-10 | Low | NITRO | The status `Rejected` appears nowhere in the agent or the app source, though the NITRO status model (p.4) defines it as a terminal state. | branch-wide | Confirm rejection is handled somewhere in the solution. |

---

## Summary

### Findings by severity

| Severity | File-level | Cross-cutting | Total |
|---|---:|---:|---:|
| **High** | 35 | 2 | **37** |
| **Medium** | 48 | 5 | **53** |
| **Low** | 18 | 3 | **21** |
| **Total** | **101** | **10** | **111** |

All nine files are valid YAML and use correct Copilot Studio schema keys. Every dialog reference resolves. The defects are in flow logic, variable plumbing, and alignment with the NITRO document — not in syntax. That distinction matters: **none of the High findings would be caught by a YAML linter**, including the file truncation.

### Fix these in order

The top two findings interact, and **the order matters** — see the sequencing warning below.

**1 — The user's description never leaves the first topic.** `Discover` writes `Global.problemDescription`. It *declares* `problemStatementText` as an output but never assigns it, so file 1's binding at L47 — the only unconditional write to `Global.problemStatementText` in the agent — always writes blank. Classification, summary, submission and both PMO topics then read that empty variable (CC-2, D-H1). The title is generated from a blank string, the summary shows an empty Description, the readiness reports render nothing where the problem statement should be, and `Submit`'s required-field guard can never pass (S-H6). *One rename across five files fixes the highest-impact data defect in the agent, and it is the prerequisite for fix 2.*

**2 — Nothing can be submitted through the agent today.** `Validate Intake Summary Before Submission` has no `elseActions` on `branchOnConfirm` (V-H1), so answering *"Yes, looks good"* falls off the end of the topic. The approval flag and the hand-off to Submit are both buried inside the *"No"* branch. The only path to submission is to say "No" and then successfully rename a field. Even if a user gets there, `Submit` stores the literal string `Now()` as the submission timestamp (S-H1), sets a status value that exists in neither the doc nor the app (S-H2), never invokes a workflow, and never tells the user anything happened (S-H3).

> **⚠ Sequencing warning — do not fix V-H1 before D-H1.** Today the V-H1 dead end is inadvertently acting as a circuit breaker. `Submit`'s required-field guard tests `Global.problemStatementText`, which is always blank, so the repair branch always fires; that branch calls `CaptureNeed` — which is the *full* `Discover` topic — re-running the create-request flow and spawning a duplicate Dataverse record (S-H5), then chaining onward through Classify → Validate → Submit. Closing the V-H1 dead end on its own converts that into an unbounded loop that writes a new intake record on every pass. Land D-H1 (and the S-H5/S-H6 repair rewrite) first, then V-H1.

**3 — The audit trail required by the NITRO document is not being written.** p.4 commits to *"every significant action written to an append-only audit trail in Dataverse."* In practice: `Initiate` calls an audit flow but discards the `success` result (I-H1); `Generate Intake Audit Documentation` writes nothing to Dataverse at all and its "package" is a hardcoded paragraph about the agent rather than the request (A-H1, A-H2); and the two correlation IDs are non-unique timestamps that cannot be joined (CC-7). With UAT underway and Q3 2026 go-live, this is the finding most likely to fail a governance check rather than a functional one.

### Also fix before UAT sign-off

- **`Review Intake for PMO Governance Compliance` is truncated** at line 509 (R-H1) and has no access-denied branch (R-H2), so non-PMO users get silence. Re-exporting the file is mechanical and should happen regardless of the rest of this review.
- **The NITRO 5-question governance gate is not implemented anywhere** (C-H1). No topic derives `Just Do It` / `PMO Triage` / `Steering Committee`, yet the Power Apps side uses those literals 24 times. The agent and the app currently disagree about what intake produces.
- **Hardcoded org URLs and flow GUIDs** (CC-5) will break the promotion to UAT and production.

### What is working well

Worth preserving as the patterns to standardise on: the `modelDescription` blocks are consistently written with explicit negative scoping (*"do not perform governance reviews…"*), which is what makes generative orchestration viable despite CC-6. The retry-with-ceiling-then-escalate pattern in `Discover` (L94–122) is the right shape and should be the template for the dead-end fixes in files 4, 7 and 8. Check 1 in the governance review (file 8, L426–440) is a genuine threshold test that generates its own evidence string — that is the model the other six checks should follow. And the access-denied handling in file 7 (L414–420) is exactly what file 8 is missing.

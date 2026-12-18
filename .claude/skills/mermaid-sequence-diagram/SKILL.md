---
name: mermaid-sequence-diagram
description: Turn raw, informal flow steps ("user clicks login, we call IAM, if MFA send OTP via notification...") into a correct Mermaid sequenceDiagram for architecture docs in any Markdown / MkDocs repo, saved as a .mmd file and/or inlined in a component page, together with the numbered narrative and important considerations. It analyzes the steps, lists the participants, branches and gaps it found, and asks clarifying questions before drawing anything. Use this whenever the user pastes steps, bullet notes, a ticket, or a description of an interaction and wants a sequence diagram, flow diagram, call flow, interaction diagram, "mmd", or wants to add or fix a flow in a factsheet, even if they never say "Mermaid" or "sequence".
---

# Mermaid Sequence Diagram

Raw steps are almost never complete: they skip the reply arrows, name the same participant three different ways, and leave the failure path implicit. Your job is to turn them into a diagram a reviewer can trust. That means you must first make the ambiguities visible to the user and settle them, and only then draw.

`<skill-dir>` means the directory this SKILL.md lives in.

The work happens in four phases. **Don't skip phase 2.** A diagram drawn on guesses looks authoritative, and the wrong guesses get copied into designs.

## Phase 1: Analyze (read, don't write yet)

1. Read the raw steps the user gave you, and any file they point to.
2. Learn the project. Find where component pages and diagrams live (grep for `sequenceDiagram` and `*.mmd`), and the project's short name, used as the topic prefix (an existing prefix in topic names, else the lowercase initials of the project name from `mkdocs.yml` `site_name` or the README H1: *Personal AI Assistant* → `paia`). If the flow belongs to a component, read its page: its existing participants, APIs (endpoints, sync or async, status codes), topics and tables, so the diagram agrees with them. Read one existing flow there to copy the local style; the example in Phase 3 is the fallback.
3. Build an analysis table for yourself. You'll show it to the user in phase 2:

| What to extract | Look for |
|---|---|
| Participants | Every actor and system. Merge synonyms ("auth service", "IAM", "Cognito" may be one participant). Mark which are ours and which are external |
| Messages | Each request with its reply. Raw steps usually only state the request |
| Sync vs async | HTTP or gRPC calls are sync (`->>` then `-->>`). Kafka publish/consume and outbox are async (no reply, or a later result event) |
| Branches | Words like "if", "otherwise", "when it fails", "only for", "optionally" mean `alt` / `else` / `opt` |
| Loops and retries | "for each", "retry 3 times", "poll" mean `loop` |
| Persistence | Which DB writes happen, and which must be in one transaction (business row plus outbox row) |
| Failure paths | What happens on timeout, error, invalid input or duplicate. Raw steps rarely say |
| Contradictions | Steps that disagree with the component page (status code, endpoint, topic name) |

## Phase 2: Ask (one batch, then wait)

Send the user one message containing:

1. **What I understood:** the participant list (as `alias: Display Name`, ours or external) and the happy path as numbered one-liners. Keep it short. It is a playback for the user to check, not the final diagram.
2. **Questions**, only for the things that would change the diagram. Each question has a recommended default, so the user can just say "go with defaults". Typical ones:
   - Participant identity: "Is 'auth' the IAM Provider (Cognito) or the Identity Component?"
   - Missing failure path: "What should happen if the IAM call fails? Default: return 5xx and end the flow with no retry."
   - Sync or async: "Does Notification send the email inline or via Kafka? Default: Kafka with an outbox, like the registration flow."
   - Branch scope: "Is 'MFA' optional per user (`opt`) or an alternative path (`alt`)?"
   - Output target: "Save as a `<flow>.mmd` next to the component's other diagrams, inline it in the component page under Sequence Diagrams, or both? Default: inline, plus a `.mmd` only if that component already keeps `.mmd` files."
3. **Conflicts** you found with the existing page, if any.

Then **stop and wait for the answers.** If the user already said "don't ask" or "assume defaults", skip the wait. Use the defaults, and list every assumption in your final report.

## Phase 3: Draw

Follow this house style unless the project's existing flows consistently use another one:

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Identity as Identity Service
    participant IAM as IAM Service
    participant DB as PostgreSQL
    participant Broker as Message Broker

    User->>Client: Click Logout
    Client->>Identity: POST /identity/api/v1/logout
    alt Logout from current session
        Identity->>IAM: Revoke current session
        IAM-->>Identity: Revocation successful
    else Logout from all sessions
        Identity->>IAM: Revoke all user sessions
        IAM-->>Identity: Revocation successful
    end
    Identity-->>Client: 200 OK
```

Rules, with the reason for each:

- **`autonumber` always.** The numbered narrative refers to these numbers, so readers can match text to arrows.
- **Declare every participant up front** with a short alias and a display name, in left-to-right call order: User, Web Application, the component, its database, then broker and external systems. Undeclared participants appear in random order and with raw aliases.
- **Diagrams say "Service":** `Identity Service`, `IAM Service`, `External Email Service (AWS SES)`. This is the default convention (follow the project if its diagrams differ). The prose around the diagram says *component* or *provider*, but the diagram labels keep the service names.
- **Arrows:** `->>` for a request, `-->>` for a reply, `-)` for fire-and-forget async (Kafka publish). Every sync request gets a reply arrow, otherwise the diagram implies a hang.
- **Messages name the real thing:** the method plus path (`POST /identity/api/v1/logout`), the topic (`Note over Broker: <project>.<category>.<env>.topic`, with the project short name), or the DB action ("Insert USER and OUTBOX_EVENTS in one transaction"). Use status codes on replies when the API defines one.
- **Blocks:**
  - `alt` / `else` for alternatives.
  - `opt` for optional steps.
  - `loop` for retries and iteration.
  - `rect rgb(…)` only to group a transaction.
  - Every block closes with `end`.
- **No Mermaid syntax inside labels:** avoid `;`, `#` and unbalanced quotes. Never write a bare `end` inside a message, because it closes a block. Write "End session" instead.
- One diagram per flow. If a flow passes about 25 arrows, split it at a natural boundary (for example "Registration" and "OTP Verification") instead of shrinking it.

After the diagram, write:

1. A **numbered narrative**, one step per arrow, using the same numbers. Start each step with the actor, in component wording: "Identity Component validates the request." For branches, use `- **On success:**` / `- **On failure:**`, or `###### N.1 <Branch>` sub-headings for big flows.
2. An **Important Considerations** list, or a `!!! note`, for the invariants: idempotency, retry safety, data ownership, and ordering guarantees.

### Where it goes

- **Inline in a component page:** add `#### <Flow Name> Flow` under `### Sequence Diagrams`, then the diagram, the narrative and the considerations. Edit nothing else on the page unless the flow forces it, such as a new dependency that belongs in Dependencies.
- **A `.mmd` file:** the raw diagram only, with no ```` ``` ```` fence, named `<flow-name>.mmd` (kebab-case), next to the component's other diagrams. The narrative stays in the page.

## Phase 4: Verify, then report

```bash
python3 <skill-dir>/scripts/lint_sequence.py <file.mmd | page.md>
mkdocs build --strict -d /tmp/site-check     # when a page was edited and the project uses MkDocs (use its venv if any)
```

The linter checks the mistakes that silently break rendering or mislead readers:

- unbalanced `alt`/`loop`/`opt` … `end`
- `else` outside `alt`
- participants used but not declared
- a missing `autonumber`
- sync requests without a reply

Fix everything it reports. If a browser preview is available (`mkdocs serve`), open the page and confirm that the diagram renders, not "Syntax error in text".

Report back in a few lines:

- where the diagram was written
- the participant count, arrow count and branches
- every assumption you made (the defaults used)
- any open question or conflict with the component page

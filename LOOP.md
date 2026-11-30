# The command loop, end to end

Version 0.4 · 2026-11-25 · the commands as they exist today

This is the operational view: **what you actually type, who types it, and what happens when it
refuses.** Only commands a person runs appear below — the MCP tools an agent calls in between are
an implementation detail of one step, and live in [ARCHITECTURE.md](ARCHITECTURE.md) § 2.1 with the
rest of the component view. [USAGE.md](USAGE.md) is the same loop with real terminal output.

Where something is designed but unbuilt, it is marked rather than drawn as though it worked —
product rule 1 applies to this document too.

---

## The loop

```mermaid
flowchart TD
    SETUP["<b>constat init --reader mcp</b> · <b>constat repo add &lt;path&gt; --name &lt;alias&gt;</b><br/>once per workspace — the repositories are read, never written"]

    WORK["<b>The work lands in the repositories</b><br/>developer — the commits name the ticket"]

    DOC["<b>/mcp__constat__document 402</b><br/>developer, in an MCP client<br/>1 · gathers what the ticket changed, read-only<br/>2 · the model reads it and proposes rules in business terms<br/>3 · every anchor grounded, the ungrounded discarded with a reason<br/>4 · stored as proposals — <b>nothing is accepted</b>"]

    DECIDE{"<b>A person decides, rule by rule</b><br/>reviewer — accept or reject"}

    CIRCULATE["<b>constat review 402</b><br/>operator — a page per proposal under decisions/to-review/,<br/>each carrying one rule and the cases it decides"]

    REFRESH["<b>constat review 402</b> again, after the verdicts<br/>operator — the same command: it refreshes the status page,<br/>every area page and the index (CON-134)"]

    NOTICKET["<b>No ticket changed it?</b><br/>constat baseline &lt;area&gt; --as &lt;REF&gt; reads an area as it stands ·<br/>then constat publish, which is the only time you run it"]

    WAYS["<b>Not in an MCP client?</b><br/>constat ticket add 402, then either a provider<br/>reads it or constat rule submit --from does.<br/>constat gather 402 re-reads it once more commits land"]
    DISCARD["<b>What the reading discards</b><br/>an anchor naming a path not in the evidence ·<br/>a near-duplicate, flagged not merged ·<br/>code leaking into business prose"]
    DOORS["<b>Two doors, and a model is behind neither</b><br/>constat rule accept 1 ·<br/>or write approved on that rule's own page, then<br/>constat review 402 --record-decisions"]
    REWORKNOTE["<b>Reject means inconclusive, not wrong</b><br/>another pull request is expected · the critique<br/>itself is NOT carried into the next reading — out of scope, D-129"]

    SETUP -.- WORK
    WORK --> DOC --> CIRCULATE --> DECIDE
    DECIDE -->|"every rule decided"| REFRESH
    DECIDE -.->|"not accepted — rework"| WORK
    REFRESH -->|"next ticket"| WORK

    DOC -.- WAYS
    DOC -.- DISCARD
    DECIDE -.- DOORS
    DECIDE -.- REWORKNOTE
    REFRESH -.- NOTICKET

    classDef cmd fill:#15181F,stroke:#15181F,color:#FFFFFF
    classDef people fill:#FFFFFF,stroke:#9AA5B1,color:#1C222B
    classDef decide fill:#FAF0F1,stroke:#8C2F39,color:#8C2F39
    classDef note fill:#F7F8FA,stroke:#8B96A3,color:#404A56
    classDef gap fill:#FAF0F1,stroke:#8C2F39,color:#8C2F39
    classDef setup fill:#F7F8FA,stroke:#9AA5B1,color:#404A56

    class DOC,CIRCULATE,REFRESH cmd
    class WORK people
    class DECIDE decide
    class WAYS,DISCARD,DOORS,NOTICKET note
    class REWORKNOTE gap
    class SETUP setup
```

**Three steps and a decision**, and `review` is two of them. It comes *before* the decision to
circulate the pages under `decisions/` that a verdict is written on, and again *after* it to refresh
the record — `status.md`, every area page and the index (CON-134). `publish` is not a step in this
loop at all: it is what you run when **no ticket changed anything**, after `constat baseline`.
That correction is CON-134's: the loop was drawn with four steps because `review` used to leave the
area pages stale, so `publish` looked mandatory. Everything else Constat can do is a question you
ask of it rather than a stage the work passes through — those are in [Any time](#any-time) below.

---

## Who does what

Constat has no role model in the code: any of these may be the same person, and nothing is enforced
by permissions. The distinction that **is** enforced is narrower and more important — a model may
propose, and a person must decide.

| Role | Does | Where |
| --- | --- | --- |
| **Developer** | writes the code, names the ticket in the commits, runs the reading | the repositories, then an MCP client |
| **Reviewer** | decides, rule by rule | a terminal, or the published page |
| **Operator** | sets the workspace up, publishes | a terminal |

## The reading, three ways

One step, three ways to drive it. The gates are identical on all three, because no path
reimplements an operation.

| | What you type | What it needs |
| --- | --- | --- |
| **MCP** | `/mcp__constat__document 402` | an MCP client. The host supplies the model, so Constat holds no API key and the ticket is opened for you |
| **Provider** | `constat ticket add 402` | `CONSTAT_AI_PROVIDER` and an API key, billed separately. The reference must be one a repository recognises, or `--even-if-absent` |
| **By hand** | `constat ticket add 402`, then `constat rule submit 402 --from reading.json` | nothing — any model, anywhere, or no model at all |

With no provider configured the evidence path still runs in full. The two commands whose purpose
*is* to produce rules — `gather` and `ticket add` — refuse with exit 5 rather than reporting that
no rules were identified. On a workspace set to read through an agent they do not refuse and need no
flag, because the question was answered once at `init` (D-060).

## At the decision: two doors

| Channel | Attribution | Verification | What backs the decider's name |
| --- | --- | --- | --- |
| `cli` | `stated` | `asserted` | a `--by` string nothing checks |
| `cli` | `inferred` | `asserted` | git config on the machine that ran the command |
| `git_pages` | `commit` | `git_commit` | a commit author, attested by the repository's history |
| `git_pages` | `commit` | `signed_unverified` | the above, and a signature nobody here could check |
| `git_pages` | `commit` | `signed_commit` | git checked the signature and was satisfied |

An approval made by someone who never opens a terminal is therefore **better evidenced** than one
made at the command line. The second door is reached by writing `approved` or `rejected` on
**that rule's own page** — `decisions/to-review/402/26-….md`, one page per proposal, seeded once and
never rewritten — committing it, and running `constat review 402 --record-decisions`;
`--read-decisions` shows what Constat read without recording anything. Recording refreshes
`status.md` too, so the record never lags behind the decisions.

**A ticket's pages move when its last rule is decided**, from `decisions/to-review/` to
`decisions/reviewed/`, so the target's own page tree shows what is still waiting (D-128). The cost
is stated rather than hidden: a URL somebody pasted into a chat stops resolving. `index.md` always
links to the current path.

**There is no `accept` tool on any MCP surface**, and a test asserts the *live* tool list to keep it
that way — which is also why acceptance cannot be packaged as a skill instead: a skill is prose
telling a model to run a command it can already reach, and only a tool list is enforceable (D-132).
A tick on the published page is inert on purpose — a checkbox carries no author.

## When it refuses

The loop is built so that something Constat cannot support never quietly becomes a claim.

- **A reference matching no commits in any repository** is refused rather than opened. A typo does
  not become a ticket.
- **A credential in the evidence** refuses the export; **a credential in the document** refuses the
  publish. The same scanner guards every exit.
- **An anchor naming a path absent from the evidence** is discarded with its reason. This is the
  commonest refusal and the whole point: a rule may not invent its own evidence.
- **A near-duplicate of a rule already in the catalogue** is flagged, never silently merged.
- **An unreadable repository** is reported, not skipped, because its files are missing from the
  grounding map and silence would make a rule look wrong rather than unread.

Exit codes are in [USAGE.md](USAGE.md) § 8. The two that mean "partly done" are `7` — accepted, but
the ticket's branch did not land — and `8` — the target was read, but at least one decision could
not be recorded.

## Any time

None of these are stages in the loop. They are questions you ask of the catalogue.

| Command | Answers |
| --- | --- |
| `constat state` | what the product does now, and what is agreed but not yet shipped |
| `constat publish` | the same picture as pages, for the people the documentation is for. Needed only when no ticket changed anything — `review` refreshes all of it otherwise (CON-134) |
| `constat gather 402` | re-reads a ticket once more commits land. `ticket add` already gathered once (D-033) |
| `constat rule proposals` | everything awaiting a decision, across every ticket |
| `constat rule show R-1` | one rule as the catalogue holds it |
| `constat rule show R-1 --history` | every accepted version of one rule, by citation, area label or name |
| `constat message` | the user-facing messages, each checked against the code |
| `constat baseline <area> --as <REF>` | documents an area no ticket changed. You read the repository; Constat grounds the anchors against mainline |
| `constat ticket requirement` | records what a person says the work answers — supplied, never fetched |
| `constat checkpoint take` / `checkpoint changes` | freezes the catalogue, and says what has moved since |
| `constat area list` | the declared areas, so two readings do not invent two names for one thing |
| `constat config target <url>` | where `review` and `publish` write, set once instead of per command |
| `read_catalogue_tool` / `read_rule_tool` | over MCP, so your agent can ask what is already documented without a reading (D-132) |

## Designed, not built

Named here so the diagram above is not read as a finished machine.

| What | Ticket | Consequence today |
| --- | --- | --- |
| Comments carry the critique into the next reading | **withdrawn, D-129** — out of MVP scope | A reviewer who disagrees with one sentence must reject the whole reading, and the substance of the objection is lost. Permanently, not for now |
| Release lines in parallel | CON-99 | Shipping is answered against one mainline per repository, so a product with two supported lines cannot be documented per line. This is the one unmet product rule (6) |

## What the demo covers

`demo.sh` runs this loop end to end with no API key and no network, against a throwaway repository.
It covers setup, the reading by hand, the queue, the decision, `state`, a second reading that
revises the rule, checkpoints, and three refusals. **It publishes nothing** — reaching a
documentation target needs somewhere to write, so that half is exercised by the test suite against a
bare repository rather than by the demo.

---

Git is the evidence, and Constat only reads it. The one exception is merge-on-accept — off by
default, performed in a temporary clone, refusing on any ambiguity. No credential is stored, and
the documentation target is reached with plain `git`, so the loop runs on any git host and needs no
forge API.

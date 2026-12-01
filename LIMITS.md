# What Constat does not do

Version 1 · 2026-11-20 · the honest half of CON-20

`README.md` says what Constat is for, `LOOP.md` draws the command loop and `USAGE.md` says how to
run it. This says what Constat does **not** do, what it has **not verified**, and where it states
an intention it does not yet meet.

It exists because every one of these is recorded somewhere in `DECISIONS.md` — twenty-eight
entries as of this version — and a reader should not have to assemble them. Nothing here is a bug report. Each
item is a decision, with the entry that made it.

---

## 1. It will not decide anything

| | |
| --- | --- |
| **Nothing is accepted without a person** | No tool, flag, setting or MCP call can accept a rule proposal, and a test asserts the live MCP tool list to keep it that way. Two channels reach acceptance, both of them human acts: the command line, and a decision a reviewer commits in the documentation target. D-048, D-055, D-106 |
| **A rejection means inconclusive, not wrong** | So a later reading of better evidence is expected rather than precluded. D-036 |
| **Nothing is retired automatically** | A rule whose anchors have vanished is a *candidate*, never a retirement. A person decides, with a reason. D-070, D-084 |
| **Nothing judges staleness** | Cache age and mainline drift are reported with numbers and no verdict. "Older than a week is stale" is a judgement about your release cadence, not a fact about your repository. D-093, CON-76 |

## 2. It will not write to your code

Read-only against every repository it reads, with two stated exceptions and one that is not an
exception at all:

| | |
| --- | --- |
| `merge_on_accept` | **Off by default.** With it on, accepting a rule merges the ticket's branch into the default branch and pushes. The merge happens in a temporary clone; the registered repository is never written to; every ambiguity refuses. D-062 |
| `constat review` / `constat publish` | Write one Markdown page to a documentation target. Never to a subject repository, never a code push, never a pull-request comment. D-058 |
| The remote cache | Cloning a registered URL writes **inside the workspace** (`~/.constat/cache/`). Nothing is written to the remote: it is a read whose result was kept. D-092 |

No credentials are ever stored. Git's own helpers supply them, and a URL needing authentication
Constat cannot provide fails as a clone failure with git's message.

## 3. It assumes trunk-based development

**One mainline per repository, and that mainline is what is shipped.** If your default branch is not
your production line, Constat draws a confident wrong picture — `README.md` has the table of how each
model breaks. In short: Git Flow, long-lived parallel release lines, environment branches and
fork-based workflows are out of scope today. D-076

**It no longer draws that picture silently.** `repo add` names the mainline ref it resolved, and warns
when the repository looks like Git Flow: a default branch called `develop`, or a
`master`/`main`/`production` branch carrying commits mainline does not. A warning and never a
refusal, because what is detectable is a naming convention rather than a fact about a release
process — and it is deliberately quiet for a repository that looks trunk-based. D-101

**Product rule 6 is retired, not unmet (D-141).** It said "release streams are distinct — do not
assume one linear timeline", and was carried as an invariant the product intended and the code did
not hold. The author's premise is that **always one version of the product is live at the same
time**, so there is one mainline worth measuring against and nothing to reconcile. An invariant
nobody intends to satisfy is not an invariant; recording it as intended work for twelve days made a
limit look like a debt.

**So parallel production lines are out of scope by premise**, not pending. What a reader needs to
know is unchanged and is above: if your default branch is not your production line, Constat draws a
confident wrong picture, and `repo add` warns when it looks like that.

**A declared release used to sit here and no longer does.** Between D-102 and D-133 a rule version
could be agreed for a named release, and it was worth saying that this did not lift the limit: those
were several staging sets ahead of *one* trunk, which is coherent trunk-based development and not
parallel production lines. The concept is removed (CON-131) because it decided nothing — so there is
now no object in the schema that could be mistaken for support for parallel lines. The limit is
unchanged, and nothing lifts it: CON-99 built a release line on 2026-12-01 and D-141 removed it the
same day, on the premise above. D-076, D-133, D-141

**It needs SQLite 3.35 or later** (March 2021), because the migrations drop columns. Checked before
a migration starts rather than discovered during one, and named here because it is a requirement of
the *product* and not only of its tests: migration 1 has dropped a column since D-032, and nobody
had written the requirement down until CON-131 added a second one. D-133

## 4. What it cannot check

| Claim | Why not |
| --- | --- |
| **Whether a rule is true** | Nothing verifies that a statement describes the product. Gates check that a sentence is business language and that its anchors exist; the truth is the reviewer's whole job. D-066, D-077 |
| **Whether an example's outcome is right** | Same reason, said again because it is the most tempting thing to pretend. A test deliberately stores a plausible-but-wrong example. D-077 |
| **Commercial disclosure** | Publication refuses credentials, internal hostnames, addresses, connection strings and described weaknesses. It does **not** detect a real customer, price or volume: a figure with a currency is what a business rule legitimately says, so a detector would refuse "a transfer above 500 euros is refused". D-095 |
| **A credential with no recognisable shape** | The scan knows published formats. A passphrase of one character class is not detected, and an empty scan is not a clean bill of health. D-044 |
| **A rule accepted after its ticket landed** | A landed ticket contributes no evidence, so there is no pointer to check against mainline. Reported as *shipping not checked* rather than silently trusted. D-031, D-087 |
| **A message whose text is mostly placeholder** | Verification searches the longest literal run; below twelve characters there is nothing to search for, and it says so. D-083 |

## 5. What is declared and unused

| | |
| --- | --- |
| `test_evidence` | Nothing runs tests and no test result is read. No ticket owns it. D-094 |
| `assumption` | Has no producer, and that is a finding rather than a gap: every inference is either a reading (`ai_interpretation`) or an admission (`unknown`). D-094 |
| `commit_set` selection | Reserved in the schema since CON-07. D-025 |

The two remaining provenance types are kept in the taxonomy rather than removed, and every rendered
document lists them, so an absence is not mistaken for having been checked. `requirement_ref` was the
third until CON-18 gave it a producer (D-104) — and what it produces is a **supplied** reference:
Constat records the pointer and never opens it, so "a requirement is cited" never means "a
requirement was checked". Sending supplied requirements to an AI provider is also unbuilt, and
deliberately so: it needs a disclosure decision first.

## 6. What a business reader cannot do

**They can now decide, and that gap is closed.** `constat review <REF>` puts a document where a business
audience can read it and seeds a decision file beside it they can write in — any git repository, no
forge API, no token. Since D-106 `constat review <REF> --record-decisions` records what they wrote
against the catalogue, with the decider taken from the commit rather than from a typed name, so an
approval made there is better evidenced than a CLI `--by` string. `--read-decisions` still reports
without recording, for seeing what Constat read first.

**What still cannot be decided that way.** A tick on the rendered page records nothing and will not:
a checkbox carries no author. A rule citation (`R-7`) is not a proposal id and is refused. A verdict
rewritten after it was recorded is reported rather than applied, because a recorded decision is
append-only — retiring the rule is the way back. And no agent can accept: there is no `accept` tool
on any MCP surface and a test asserts the live tool list (D-048, D-055 as amended by D-106). **That
absence cannot be repackaged as a skill** — a skill is prose telling a model to run a command it can
already reach, and only a tool list is enforceable (D-132).

**What that guarantee does and does not cover.** It is about Constat's *agent surface*, not about
what a shell can reach. An agent with shell access can run `constat rule accept 1`, and the record
would show `channel: cli`, `verification: asserted`, and a name taken from git config — the same row
a person's acceptance writes. Nothing distinguishes them. Whether that should change is an open
question, recorded here rather than left to be discovered.

So the remaining gap is narrower, and what is left of it is now permanent. **Free-form comments are
withdrawn as out of MVP scope (D-129):** a reviewer's input is a verdict and nothing else, so
someone who disagrees with one sentence rejects the whole reading, and D-036 files that as
inconclusive. The rejection's reason field is the only channel for the substance, and it attaches to
the proposal rather than to the sentence. And whether a business reader would ever go to a wiki page
to approve is **unverified**: `DISCOVERY.md` § 4 calls that the most load-bearing and least tested
assumption in the product, and no discovery conversation has been held (D-088). Building the
mechanism does not test the assumption.

## 7. Deferred by decision

Web dashboard · multi-tenant SaaS · authentication · billing · Kubernetes · Kafka · graph database ·
multi-agent orchestration · automatic approval · any *required* AI API call. `PRODUCT_SPEC.md` § 6.2,
unchanged since 2026-11-08.

Also unbuilt, each with a ticket: forge metadata and pull-request linkage (CON-16, CON-17),
traceability references (CON-18), Confluence/GitBook/GitLab publishing backends (CON-59), and
providers other than Anthropic (CON-62, CON-63).

**A glossary is withdrawn rather than unbuilt** (D-100). A term's meaning lives in the rule that uses
it — its statement, its worked examples (D-077) and the exact message a user sees (D-082) — and a
definition in a second place can contradict a frozen version with nothing to detect it.

## 8. What has not been verified

| | |
| --- | --- |
| **The name** | No trademark register search and no attorney opinion. Whether `CONSTAT` is registrable in FR/EU, or descriptive for software that produces findings, is **unanswered** — and `e-constat auto` is an existing French software product. The risk is accepted, not cleared. D-086 |
| **The problem** | Zero discovery conversations have been held. Every design judgement in this repository about what a business reader needs was made without one present. `DISCOVERY.md` holds the script; CON-26 holds the count, which is nought. D-088 |
| **The provider transport** | The Anthropic path is implemented and has never been billed. The MCP path is what has been exercised. D-057 |
| **An authenticated push, for `merge_on_accept`** | Narrowed on 2026-11-21. **Publishing** now has pushed to a real authenticated host — `constat publish` wrote the catalogue to a private GitLab project over https, with git's own credential helper and no configuration from Constat. What remains untested is the *merge* path: `merge_on_accept` has still only ever pushed to a bare repository on disk, and a **protected-branch refusal** is untested on both paths. D-062, D-058 |
| **A shallow clone** | Nothing creates one. `git log` and `merge-base --is-ancestor` against a truncated history is the shape that produced the D-087 lesson — exit 128 is not an answer — so the behaviour is plausible, not known. D-099 |
| **A submodule** | Never exercised. A registered repository containing one is read as whatever `git` reports for a gitlink, which has not been looked at. D-099 |

## 9. What this project is

A **demonstration of practice**, not a product being taken to market (D-088). The decision log, the
test discipline, the mutation checks and the written reasoning are the artefact; the software is the
medium. `PRODUCT_SPEC.md` § 10's validation track is not the governing plan, and § 8's success
signals are not the measure.

The failure mode that creates — prose about rigour with nothing checking the rigour — is mitigated by
one rule: **Constat has to run on a real repository.** `demo.sh` is the smallest version of that, and
it has already found two defects that the test suite did not.

---

Everything above is a decision with an entry. If one of them is wrong, the entry is the thing to
argue with.

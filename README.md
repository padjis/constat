# Constat

> Constat turns software changes into evidence-backed, human-approved knowledge about how a
> product behaves.

**Status: the loop works end to end, on real repositories.** A ticket's changes are gathered across
every registered repository, read into business rules by an agent over MCP or by a provider Constat
calls itself, circulated as one page per rule, decided by a person — at a terminal or in a browser —
and published as a catalogue of what was agreed. Decisions made on the published pages are
attributed to the commit that made them, which the repository attests.

It is still **early software**. [BACKLOG.md](BACKLOG.md) is what exists and what does not;
[LIMITS.md](LIMITS.md) is what it cannot check and has not verified. Read the second one before
trusting anything here.

**New here?** [ABOUT.md](ABOUT.md) explains what this is for without the implementation.

## What problem this addresses

Software changes are scattered across commits, pull requests, tests, issues, APIs, schemas and
multiple repositories. Technical release notes rarely explain the *impact* in language that product
owners, business analysts and engineering leaders can all use. Documentation goes stale, and
AI-generated explanations can sound confident without being supported by evidence. Teams need a
reviewable record of proposed changes and a trustworthy history of what was actually approved.

## What makes Constat different

- **Product-level view** — one ticket's changes are gathered across every registered repository, and
  a rule describes the product rather than a commit.
- **Evidence first** — an anchor must name a path really present in the evidence, or the rule is
  discarded with the reason named. Code facts, AI interpretation, supplied requirements and human
  decisions stay distinguishable.
- **A model proposes, a person decides** — there is no accept tool on the MCP surface and a test
  asserts the live tool list. Approved versions are immutable and rejections stay on the record.
- **Better evidenced off the terminal** — a verdict written on the published page is attributed to
  the commit that wrote it, which git attests and a signature can verify. A `--by` string is not.
- **Release awareness** — intended, not built. Parallel release lines are CON-99, and the limit is
  stated below rather than implied away. A *declared release* existed briefly and was removed
  because it decided nothing (D-133).

## The loop, in one sentence

A local Python CLI and MCP server that gathers what a ticket changed across your repositories,
has it read into business rules with every claim anchored in that evidence, circulates one page per
rule for a person to approve or reject, and publishes what was agreed as a durable catalogue.

| Step | What you type | What happens |
| ---- | ---- | ------------ |
| 1 | `constat repo add <path> --name <alias>` | Register the repositories. Read-only, once. |
| 2 | `/mcp__constat__document 622` | Gather the ticket's evidence; your agent reads it and proposes rules. Nothing is accepted. |
| 3 | `constat review 622` | Publish one page per proposed rule, where the people who decide read it. |
| 4 | `approved` on that page, or `constat rule accept 1` | A person decides, rule by rule. |
| 5 | `constat publish` | The catalogue: what the product does, by area, as agreed. |

Rejected means *the evidence did not settle it*, not that the work was wrong — another pull request
is expected, and `review` is run again.

## What Constat assumes about your branching model

**Constat assumes trunk-based development: one mainline per repository, and that mainline is what
is shipped.** Mainline is the default branch's remote-tracking ref, resolved per repository and
never assumed to be `main` (D-028, D-068). Everything ahead of it is work in progress, whatever it
sits on — `develop`, `release/*` or an open ticket branch are all read the same way (D-031).
Rebasing and squash-merging are fine; neither is assumed against.

If your default branch is not your production line, Constat will draw a confident wrong picture:

| Your model | What goes wrong |
| --- | --- |
| **Git Flow** (`develop` for integration, `master`/`main` for production) | If `origin/HEAD` points at `develop`, "already landed" means merged to `develop`, and `constat state` presents unreleased behaviour as current product behaviour. If it points at `master`, the whole `develop` tree reads as never landed. Which you get depends on a repository setting, not on your workflow. |
| **Long-lived parallel release lines** (1.x and 2.x both supported) | **Out of scope by premise** (D-141): Constat assumes one version of the product is live at a time. There is one mainline, so behaviour shipped only in 1.x is either invisible or reads as unlanded. |
| **Environment branches** (a `production` branch downstream of `main`) | The same inversion as Git Flow. |
| **Fork-based or patch/email workflows** | A ticket's work is not reachable from any ref in the registered clone, so it reads as matching nothing. |

This is a stated limit, not a bug to report. See
[D-076](DECISIONS.md) for the reasoning, including what it means for product rule 6.

## Explicitly out of scope for the MVP

Web dashboard, multi-tenant SaaS, authentication, billing, Kubernetes, Kafka, graph database,
multi-agent orchestration, automatic approval. These are added only when a validated user need
justifies them. See [ARCHITECTURE.md](ARCHITECTURE.md) § "After the MVP".

## Documents in this repository

| File | Purpose |
| ---- | ------- |
| [ABOUT.md](ABOUT.md) | **What Constat is for, in business terms.** No commands, no architecture — start here if you arrived from a link. |
| [PRODUCT_SPEC.md](PRODUCT_SPEC.md) | What Constat is, the MVP scope, acceptance criteria, non-negotiable product rules, open questions. |
| [ARCHITECTURE.md](ARCHITECTURE.md) | The smallest architecture that supports the MVP, and the shape to grow into later. |
| [DECISIONS.md](DECISIONS.md) | Dated decision log. Why things are the way they are. |
| [PROJECT_STATUS.md](PROJECT_STATUS.md) | Current state, the 20-session build roadmap, and the next single task. |
| [BACKLOG.md](BACKLOG.md) | Ticket register (`CON-NN`), including the non-code legal and validation work. |
| [LOOP.md](LOOP.md) | **The command loop, end to end** — which command, run by whom, and what happens when it refuses. Start here. |
| [USAGE.md](USAGE.md) | How to run it: the loop, the MCP setup, exit codes, and what each refusal means. |
| [CLAUDE.md](CLAUDE.md) | Working agreement for AI-assisted sessions. |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to contribute, and the required DCO sign-off. |
| [LICENSING_STRATEGY.md](LICENSING_STRATEGY.md) | Why Apache-2.0 + DCO, and what it means for a future sale. |
| [BRAND_NAME_REVIEW.md](BRAND_NAME_REVIEW.md) | Trademark, domain and positioning review of the working name. |
| [LIMITS.md](LIMITS.md) | **What Constat does not do**, cannot check, and has not verified. Read it before trusting anything above. |
| [DISCOVERY.md](DISCOVERY.md) | The discovery script (CON-26): who to ask, what to ask, and the assumptions it tests. |

## Getting started

Requires Python 3.11 or newer and `git`. One runtime dependency, Pydantic, for schema validation
of persisted records (D-026). Two optional extras: `mcp` for the agent surface, `ai` for a provider
Constat calls itself. Neither is needed for the evidence pipeline.

On Linux, one command:

```bash
./install.sh                       # a .venv of its own, with the agent surface
./install.sh --extras dev,mcp      # add pytest, to run the suite
./install.sh --help
```

It checks Python and `git` **before** writing anything, installs nothing globally, never calls
`sudo`, and verifies the result by running `constat --version` rather than trusting that `pip`
exited zero — which is the exact failure CON-46 was: a wheel missing every subpackage while the
editable install kept importing from the working tree. Re-running it is safe.

Or by hand, which is all the script does:

```bash
python3 -m venv .venv
source .venv/bin/activate          # or spell out .venv/bin/… every time
pip install -e ".[dev,mcp]"
constat --version
```

**Activate the virtual environment**, or `pip` and `constat` are not on your `PATH`. Without it
you get `pip: command not found` on a system with no global pip — NixOS, for instance — and
`constat: command not found` everywhere. The alternative is to spell out `.venv/bin/pip` and
`.venv/bin/constat`. An MCP config always needs the absolute path, because your client has neither
your `PATH` nor an activated venv. **The installer cannot do this for you** — a script runs in a
child shell, so nothing it does to `PATH` survives it. It prints the absolute path and says so,
rather than appearing to have set it.

Then the whole loop, with an agent doing the reading:

```bash
constat init --reader mcp         # your agent will read the evidence
constat repo add ~/git/billing --name billing
constat ticket add 622            # gathers evidence across every registered repository
#   …ask your agent to propose the rules this ticket changed…
constat rule proposals 622        # what it proposed, awaiting your decision
constat rule accept 1             # the only thing that creates a rule
constat review 622                # the ticket page, where it is decided
constat publish                   # the catalogue, the record of what was agreed
```

Both writing commands go through the credential gate. Where they write is a workspace setting —
`constat config target <url>` — or, unset, the wiki of the current repository's remote.

`--reader` says who reads the evidence, once per workspace: `mcp` for an agent through the MCP
server, or `provider` for Constat calling a model itself with `CONSTAT_AI_PROVIDER`. Change it
later with `constat config reader`.

**[USAGE.md](USAGE.md) is the manual** — the three ways to have the evidence read, the MCP setup,
every exit code, and a table of what each refusal means. Start there.

**Or see the whole loop in one command.** `./demo.sh` builds a throwaway repository in a temporary
directory, runs gather → read → decide → publish-nothing against it, and prints what each step
demonstrates. It needs **no API key and no network**, and never touches your own `~/.constat`:

```bash
./demo.sh
```

It also shows the refusals, which are the product working rather than failing — an ungrounded
anchor and a statement that leaks code are both discarded with the reason named.

Run the tests:

```bash
python -m pytest
```

> **On NixOS** there is no system-wide `pip`. The `venv` above supplies one via `ensurepip`, so the
> commands work unchanged once activated — just don't expect `pip install` to work outside the
> virtual environment.

## Naming

In French law a *constat* is a formal written statement of observed fact — a `constat d'huissier` is
admissible evidence. That is what this product emits: observed facts, formally recorded, attested by
a named person, kept distinguishable from inference.

The project was briefly called "Claudine"; it was renamed on 2026-11-08 over a trademark conflict
with Anthropic's registered CLAUDE mark, before any commit was published. The reasoning is in
[BRAND_NAME_REVIEW.md](BRAND_NAME_REVIEW.md) (decision D-013).

⚠️ **The name is chosen but not cleared.** No USPTO, EUIPO or INPI search has been performed, and no
primary domain has been acquired — `constat.com`, `.ai`, `.dev` and `.io` were all registered as of
2026-11-08. Both are tracked in [DECISIONS.md](DECISIONS.md) open items.

## Licence

[Apache License 2.0](LICENSE). Contributions require a Developer Certificate of Origin sign-off —
see [CONTRIBUTING.md](CONTRIBUTING.md).

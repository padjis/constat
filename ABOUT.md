# Constat

**You let an AI change your product. What does it do now?**

Constat reads what actually landed in your repositories and writes it down as business rules in
plain English — each one pointing at the commits it was read from, and none of it official until a
person approves it, rule by rule.

It is an MCP server, so your assistant does the reading. It is a command-line tool, because the
approving is yours.

---

## The problem it is for

AI-assisted work lands faster than anyone can read it. The diff is still there and it is still
true, and nobody has the afternoon it would take. So what the product *does* drifts away from what
anyone can say it does — not because a change was wrong, but because nobody wrote the change down.

That gap is quiet and it compounds. Six months later the question "what happens to an article after
90 days?" has no answer anybody trusts, and the only place the answer exists is in code that three
people have since edited.

Constat is the writing down. Not a summary of a diff, which decays the moment the next commit
lands, but a **catalogue of rules a person has agreed to**, each with its evidence still attached.

## What it produces

A rule, written for the people who decide. No file paths, no diffs, no jargon:

> **an-article-is-retired-in-two-stages-by-age** — An article is withdrawn from the product in two
> stages: after 30 days it is archived and no longer offered to readers, and after 90 days it is
> destroyed along with the images only it used.
>
> | In this situation | This happens |
> | --- | --- |
> | An article published 40 days ago | Archived: readers no longer see it, and it can still be recovered |
> | An article published 120 days ago | Destroyed, together with any image no other article uses |
>
> *read from ticket 632 · accepted by a person on 2026-11-22*

The evidence sits *behind* it rather than on it. One command gives you the commits, the files and
the tests that rule was read from. Two audiences, two views, deliberately not conflated: a business
reader gets the sentence, an engineer gets the proof.

## How it works

Five steps, and a person is in the middle of them.

1. **Register your repositories, once.** They are read and never written to.
2. **Ask your assistant to document a ticket.** Constat gathers what that ticket changed across
   every registered repository; the model reads the evidence and proposes rules in business terms.
   Every claim has to point at a file that is really in the evidence — one that does not is thrown
   away, with the reason named.
3. **Circulate it.** Constat publishes a page per proposed rule to a wiki or docs repository: what
   it says, what it said before if it is a change, and the cases it decides. One page, one rule.
4. **Someone writes `approved`** on the rule's page and commits — in a browser, no terminal
   needed. Who decided comes from the commit, which the repository attests, rather than from a name
   somebody typed. Or you decide at the terminal.
5. **Publish the catalogue** — what the product does, by area, as agreed.

Rejected readings stay on the record. A rejection means *the evidence did not settle it*, not that
the work was wrong.

### Nothing an AI proposes is ever accepted by an AI

There is no accept tool on the MCP surface, and a test asserts the live tool list so the absence
cannot be lost quietly. A model can read, propose and explain; a person decides. That is the design,
not a setting you could change.

## What it does not do

Stated here rather than discovered later.

| It does not | Why |
| --- | --- |
| **Review your code, or warn you about it** | Constat documents what the product *does*. It does not judge the implementation or predict how it will break. A tool that did both would be trusted for neither, and "here is a concern" from the thing that wrote the summary is not a review. |
| **Write to the repositories it reads** | Read-only by construction. One narrow exception, off by default, merges a ticket's branch when a rule is accepted — in a temporary clone, never in your repository. |
| **Guess when it is unsure** | `unknown` is a valid result. An ungrounded claim is discarded rather than softened into a hedge. |
| **Carry your comments into the next reading** | A reviewer accepts or rejects. Free-form critique that changes the next draft is out of scope, and that gap is documented rather than implied away. |
| **Store a credential, or need one** | The evidence pipeline runs with no AI provider configured at all. Everything leaving your machine passes a credential scan first — and that scan knows known formats only, which it says rather than implying a clean bill of health. |
| **Assume one release line** | Intended, not done. Today it assumes one mainline per repository, and a workflow with a long-lived integration branch has produced wrong answers that are now fixed and recorded. |

[LIMITS.md](LIMITS.md) is the full list, and it is worth reading before trusting anything above.

## Who it is for

- **Someone shipping with AI assistance** who wants a record of what changed in business terms,
  not another summary to skim.
- **A team with more than one repository**, where "what does the product do" spans several and no
  single README holds it.
- **Anyone who has to answer a question about behaviour** — support, product, compliance, a new
  joiner — and would rather read a sentence a colleague approved than a diff.

It is **early software**, written in the open, with its limits and its reversals on the record.

## Why "Constat"

In French, a *constat* is a formal written statement of observed fact — what a bailiff writes down,
or what two drivers sign after a collision. Not an opinion, not a recommendation. A record of what
was found, by somebody willing to put their name to it.

## Try it

```bash
git clone https://github.com/padjis/constat && cd constat
./install.sh                 # Linux; Python 3.11+ and git
./demo.sh                    # the whole loop, no API key, no network
```

`demo.sh` builds a throwaway repository, runs gather → read → decide → publish against it, and
prints what each step demonstrates. It never touches a workspace of your own. It also shows the
**refusals**, which are the product working rather than failing: an ungrounded claim and a statement
that leaks code are both discarded with the reason named.

## Where to go next

| | |
| --- | --- |
| [README.md](README.md) | The repository, and how to run it |
| [USAGE.md](USAGE.md) | The manual: every command, every exit code, what each refusal means |
| [LOOP.md](LOOP.md) | The loop end to end — what you type, who types it, what happens when it refuses |
| [LIMITS.md](LIMITS.md) | What Constat does not do, cannot check, and has not verified |
| [DECISIONS.md](DECISIONS.md) | Every design decision, why it was made, and which ones were reversed |
| [BACKLOG.md](BACKLOG.md) | Open work, each item with the decision behind it |

## Contributing

Very welcome. Apache-2.0 with a DCO. [CONTRIBUTING.md](CONTRIBUTING.md) has the working agreement;
the parts that are unbuilt are marked as unbuilt rather than described as though they worked.

If you only read one other file, read `LIMITS.md`. A tool whose whole purpose is not overstating
what it knows should be held to that about itself.

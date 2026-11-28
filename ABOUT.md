# Constat

**You let an AI change your product. What does it do now?**

Constat reads what actually landed in your repositories and writes it down as business rules in
plain English — each pointing at the commits it was read from, and none of it official until a
person approves it, rule by rule.

---

## The problem

AI-assisted work lands faster than anyone can read it. The diff is there and it is true, and nobody
has the afternoon it would take. So what the product *does* drifts from what anyone can say it does
— not because a change was wrong, but because nobody wrote it down.

Six months later, "what happens to an article after 90 days?" has no answer anybody trusts, and the
only place the answer exists is code that three people have since edited.

Constat is the writing down.

## How it works

```mermaid
flowchart TD
    WORK["<b>Work lands</b><br/>your repositories, read-only"]
    READ["<b>Your assistant reads it</b><br/>and proposes rules in business terms"]
    DECIDE{"<b>A person decides</b><br/>rule by rule"}
    AGREED["<b>The catalogue</b><br/>what the product does, as agreed"]

    WORK --> READ --> DECIDE
    DECIDE -->|"approved"| AGREED
    DECIDE -->|"rejected — the evidence did not settle it"| WORK
    AGREED -->|"next change"| WORK

    classDef people fill:#FFFFFF,stroke:#9AA5B1,color:#1C222B
    classDef machine fill:#15181F,stroke:#15181F,color:#FFFFFF
    classDef agreed fill:#F2F6F3,stroke:#4C7A5A,color:#2E4A38
    classDef decide fill:#FAF0F1,stroke:#8C2F39,color:#8C2F39

    class WORK people
    class DECIDE decide
    class READ machine
    class AGREED agreed
```

A model proposes. **A person decides.** There is no accept tool on Constat's agent surface and a
test asserts it, so that is the design rather than a setting you could change.

The approving happens wherever the decider already works — a terminal, or a page in your wiki. On a
page, who decided comes from the commit that wrote it, which the repository attests and a signature
can verify. That is better evidence than a name typed into a form.

## What you get

A rule, written for the people who decide. No file paths, no diffs, no jargon:

> **An article is withdrawn from the product in two stages: after 30 days it is archived and no
> longer offered to readers, and after 90 days it is destroyed along with the images only it used.**
>
> | In this situation | This happens |
> | --- | --- |
> | An article published 40 days ago | Archived — readers no longer see it, and it can still be recovered |
> | An article published 120 days ago | Destroyed, together with any image no other article uses |
>
> *read from ticket 632 · accepted by a person on 2026-11-22*

The evidence sits *behind* it, not on it: one command gives you the commits, files and tests that
rule was read from. A business reader gets the sentence; an engineer gets the proof.

## What it does not do

| It does not | Why |
| --- | --- |
| **Review your code, or flag concerns** | Constat documents what the product *does*. It does not judge the implementation or predict how it will break — and "here is a worry" from the thing that wrote the summary is not a review. |
| **Write to the repositories it reads** | Read-only by construction. |
| **Guess when unsure** | An unsupported claim is discarded, with the reason named, rather than softened into a hedge. |
| **Need an API key** | The evidence pipeline runs with no AI provider configured at all. |
| **Assume one release line** | Today it assumes one mainline per repository. Intended, not done. |

[LIMITS.md](LIMITS.md) is the full list — worth reading before trusting anything above. A tool whose
purpose is not overstating what it knows should be held to that about itself.

## Who it is for

Someone shipping with AI assistance who wants a record in business terms rather than another summary
to skim. A team whose product spans several repositories, where no single README holds the answer.
Anyone who has to answer a question about behaviour — support, product, compliance, a new joiner —
and would rather read a sentence a colleague approved than a diff.

It is **early software**, written in the open, with its limits and its reversals on the record.

## Why "Constat"

In French, a *constat* is a formal written statement of observed fact — what a bailiff writes down,
or what two drivers sign after a collision. Not an opinion, not a recommendation. A record of what
was found, by somebody willing to put their name to it.

## Try it

```bash
git clone https://github.com/padjis/constat && cd constat
./install.sh        # Linux, Python 3.11+, git
./demo.sh           # the whole loop on a throwaway repository — no key, no network
```

`demo.sh` also shows the **refusals**, which are the product working rather than failing.

**Then:** [README.md](README.md) for the repository · [USAGE.md](USAGE.md) for the manual ·
[DECISIONS.md](DECISIONS.md) for why everything is the way it is, including what was reversed.

Contributions very welcome — Apache-2.0, DCO, [CONTRIBUTING.md](CONTRIBUTING.md).

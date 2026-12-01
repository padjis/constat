# Decision log

Append-only. Newest first. Never rewrite a decision — supersede it with a new entry that references
the old one.

Format: `## D-NNN · YYYY-MM-DD · Title` → **Decision**, **Context**, **Consequences**, and
**Status** (`accepted` / `superseded by D-NNN`).

---

## D-142 · 2026-12-01 · The rewind is derived from the migrations, and the fresh DDL follows them

**Closes CON-132.**

**Decision.** Three things, and the first matters most.

**The test helper's maps are computed from `MIGRATIONS`, not written by hand.** `INTRODUCED_AT`,
`TABLES_INTRODUCED_AT` and `REMOVED_AT` listed what each migration added and took away, maintained
by whoever wrote the migration. They are now derived by reading the statements, and a shape the
deriver cannot invert **raises** rather than being skipped.

**The fresh DDL lists columns in the order the migrations produce**, not where they read best. Nine
tables moved. `ALTER TABLE` can only append, so a column a migration added sits at the end of a
migrated workspace's table forever; aligning the DDL costs a little readability, and aligning the
data would mean rebuilding the tables that hold every frozen decision — which migration 23 declined
to do for a smaller reason.

**One trigger converges by migration.** Migration 19 wrote `rule_retirement is append-only: a
retirement cannot be undone`; the fresh DDL said `… undone — accept a new rule`. Migration 26
recreates it, so a workspace that passed through 19 stops carrying the shorter text. **Migration 19
is left as it was** — editing its text would make this file describe something it did not do, and
would fix nothing, because a workspace that already ran it holds the old trigger in its own schema.

A migrated workspace now matches a fresh one from **every version a rewind can build**: 5 upward,
where 5 is computed as the version the newest table rebuild arrives at (migration 4 creates a
replacement, copies, drops the original and renames, and nothing should invert that by pattern).

**Context.** The maps had drifted and nothing said so. `attribution` was recorded as introduced at
8 when `MIGRATIONS[8]` is what adds it, so it exists from 9 — an off-by-one that made a workspace at
8 impossible to wind back, and which was invisible because `EQUAL_FROM = 19` meant nothing ever
tried. The release line, added and removed within one day, needed an entry put into one map and then
moved to another: the same trap re-set hours after the ticket describing it was written.

**What the lower floor then found.** Two more column-order divergences the ticket had not listed, in
`rule_proposal_decision` and `rule_proposal` — reachable only once the floor dropped from 19 to 5.
The ticket said "eight tables"; it is nine.

**A SQLite behaviour, and the first explanation of it was wrong.** Dropping a column failed with
"incomplete input", and this entry first said a `--` comment inside a `CREATE TABLE` was the cause.
It is not: comments are fine, and so are parentheses inside them. **A comma is the cause** — in
either comment style — because SQLite rewrites the stored DDL by splitting column definitions on
commas and does not skip comment text, so a comma in a comment reads as a column separator. Pinned
by reproducing it against SQLite 3.51.2 and varying one thing at a time, after the plausible
explanation was written down unverified.

**It was latent in `rule_version`**, the table holding every frozen decision: a five-line note with
commas sat inside its parentheses for a day, and the next migration to drop a column there would
have failed. Found by scanning the schema once the mechanism was understood, not by the suite.
`tests/test_schema.py` now refuses any comma in a comment inside a table body, and asserts the
failure against SQLite directly rather than taking this explanation on trust — because the previous
explanation was also plausible.

Not fixable from here, and entirely avoidable: notes go above the `CREATE TABLE`, not inside it.

**Consequences.** Adding a migration no longer means remembering to edit a map. Removing a table no
longer means moving an entry between two of them. A statement shape nobody has taught the deriver
fails loudly on the next test run, which is the behaviour this whole mechanism exists to have:
`tests/test_schema.py` now has a class about the derivation itself, including that the off-by-one
cannot come back.

**Also corrected.** The script that reordered the columns treated those five comment lines as column
definitions and appended a comma to each, which made the hazard worse while the explanation of it
was wrong. Both are fixed; the note is above the table now.

**Not done.** Versions below 5 stay uncheckable, and that is a floor rather than a gap: inverting a
table rebuild by pattern-matching is how a test comes to prove a property about a workspace that
never existed.

**Status.** accepted

---

## D-141 · 2026-12-01 · One version of the product is live at a time; product rule 6 is retired

**Reverts CON-99 and D-140 the same day they landed. Supersedes D-090. Retires product rule 6.
Withdraws CON-136.**

**Decision.** The premise, stated by the author when asked whether the release-line concept was
worth keeping: **always one version of the product is live at the same time.** Constat is built on
that. There is one mainline per repository, it is what is shipped, and nothing in the product
describes a second live version.

So the release line is removed. Schema 26 drops `line` and `line_ref`, `constat line` and
`state --line` are gone, and `product_state` takes no line. **Product rule 6 — "release streams are
distinct, do not assume one linear timeline" — is retired rather than left unmet**: an invariant
nobody intends to satisfy is not an invariant, and recording it as "intended work" for twelve days
made a limit look like a debt.

**What settled it.** Three arguments, and the second is the one I should have reached before
building anything:

1. **A line is a branch.** `line_ref` stores a ref per repository, so the concept was a naming
   layer over something git already has — worth its weight only for a *set* of refs across
   repositories, which needs more than one repository with more than one live version.
2. **`state` already answers what is coming.** D-087's three-way split gives *in effect*, *agreed
   but not yet shipped*, and *uncheckable*, all against mainline. "Agreed but not shipped" **is**
   the develop story. The line added nothing for the only question anyone here actually has.
3. **The case that would justify it does not exist.** Two versions live at once, with different
   behaviour and different customers. Asked directly, the answer was no.

**A claim in D-140 was wrong and is withdrawn.** It said the line was "also the Git Flow answer".
It was not, for the part that hurt: D-121, D-125 and D-131 were defects in *gathering and
attribution*, each fixed by its own ticket. `state --line` let somebody look at `develop`; it fixed
none of the three. I wrote the sentence from the shape of the problem rather than from what the
three tickets had actually changed.

**What this says about how the ticket got built.** D-090 made CON-99 look large and important, and
it stayed on the register for twelve days as intended work. I implemented it rather than asking
whether the need was real — and the author asked that question, correctly, twice in two days: once
about the release concept (D-133) and once about this. Two concepts added and removed in two days is
not two mistakes about code; it is one about evidence. D-133 set the standard and I did not apply it
to the next thing: **a concept earns its place by someone needing it, not by a ticket existing.**

**What is kept, because it was true independently of lines.** Nothing in the code — `off_line` and
`undescribed` go with the concept. But the finding behind them is recorded here, because whatever
asks that question next will hit it: **a rule whose anchors were never looked for is not a
retirement candidate.** Declaring a line covering one of three repositories put fourteen rules under
*Rules whose anchors are gone* — the confidently-wrong claim the product exists to prevent, produced
by the feature meant to prevent it. The distinction that fixed it: "looked in" must mean
*attempted*, not *succeeded*, because a repository that could not be read was still looked in and
keeps the caveat D-070 wrote for that case.

**Consequences.** `README.md`'s branching table and `LIMITS.md` § 3 change from "a limit CON-99 will
lift" to "out of scope by premise" — the honest form, and a shorter document. `PRODUCT_SPEC.md` § 7
records rule 6 as retired with the date and the reason. **`CLAUDE.md` lists the product rules I am
expected to defend and still carries rule 6; that is the author's file and is flagged rather than
edited.**

Migration 24 → 25 stays in `MIGRATIONS` beside 25 → 26. A workspace at 24 still passes through, and
a reader meets the concept being created and then removed rather than finding no trace of it.

**Status.** accepted

---

## D-140 · 2026-12-01 · Acceptance is not per line; shipping is

**Implements CON-99 and corrects D-090's estimate of what it costs.**

**Decision.** A **release line** is a named set of refs, one per repository. `constat state --line
2.x` reads the same catalogue against those refs instead of each repository's mainline, and a rule
reads as in effect on the lines whose code carries it.

**A rule version is agreed once.** Acceptance carries no line, and `rule_version` gains no column.
Which lines a rule is live on is a fact about refs, answered by the ancestry check that already
answers it for mainline (D-087).

The author confirmed this directly before any of it was written. The case that would have broken it
— approving a rule for 2.x only while identical code runs on 1.x — got the answer that **for the
same code the same rule is recorded**. Where behaviour genuinely differs between lines the code
differs and the check sees it; where it differs by configuration, that is one conditional rule
(D-071).

**What D-090 got wrong, and it is worth naming.** That entry said a rule version would have to be in
effect on one line and not another, "which the single `rule` / `rule_version` shape cannot express —
`rule` holds one current state per rule, and every renderer assumes it". It does not. *In effect* has
been derived since CON-96, so a second line needed a **second ref to ask against**, not a second
catalogue. The estimate was made by reasoning about the schema instead of reading what computes the
answer, and it kept the ticket looking like a rewrite for twelve days.

**Schema 25** is two tables, `line` and `line_ref`. **Mutable, unlike most of this store**: a line
records *where to look*, not what somebody decided, so a ref typed wrongly is corrected rather than
preserved. That is the reasoning that leaves `repository` mutable, and the opposite of `area`, which
a person declares *as* a statement about the product.

**A ref is taken literally.** `resolve_mainline` prefers `origin/<branch>` because a branch name is
all it has; `resolve_declared_ref` does not guess. Given `origin/release/2.x` it would otherwise try
`origin/origin/release/2.x`, fall back, and report `from_remote=False` — putting "only as current as
your last pull" on a picture read from the shared ref. A wrong disclosure is worse than none,
because it is read as information.

**Two things running it found that the design had not.**

**A repository the line does not name is reported as outside it**, with its own state rather than an
`error`. "Could not be read" and "this line does not describe this repository" license entirely
different conclusions, and the second is not a fault — a line covering one of three repositories is
a normal thing to declare.

**And a rule anchored only in those repositories is not a retirement candidate.** Declaring
`develop` for one of the three live repositories put **fourteen** rules under *Rules whose anchors
are gone* — because their anchors are in the two repositories the line says nothing about. That is
the confidently-wrong claim this product exists to prevent, produced by the feature meant to prevent
it. They now render under *Not described by this line*, which says nothing either way. The
distinction that makes it work: `looked_in` means **attempted**, not succeeded — a repository that
could not be read was still looked in, and keeps the caveat D-070 wrote for exactly that case.

**Consequences.** The default is unchanged: a workspace that declares no line behaves exactly as
before, which is what makes this safe to land on one holding 25 accepted rules.

**This is also the Git Flow answer**, which is what has actually been costing us. `LIMITS.md` § 3's
limit produced three wrong answers in one session (D-121, D-125, D-131), none of them from parallel
supported lines and all of them from an integration branch. Declaring `develop` as a line turns that
into a picture that says which ref it read. The limit is not lifted — gathering still measures
pending-versus-landed against mainline alone — and saying so is the next ticket rather than a
sentence here.

**Not done, deliberately.** Publishing a page per line, and gathering per line — raised as CON-136.
Gathering per line makes a ticket's `pending`-versus-`landed` status a per-line answer, which
cascades into the review page, so it is a ticket rather than a flag.

**Status.** accepted

---

## D-139 · 2026-12-01 · The validation tickets are dropped, not held open

**Amends D-088's disposal, not its reasoning.** That decision deferred CON-26, CON-27 and CON-28
"rather than withdrawn, because the purpose could change again". The author's decision today is to
drop them.

**Decision.** CON-26 (discovery conversations), CON-27 (a design partner) and CON-28 (pilot
commitments) are **withdrawn**. The validation track is not paused; it is not the plan. Nothing
replaces them — the measure set by D-088 stands: whether a reader of this repository can follow why
each thing is the way it is, and whether what is claimed is true.

**Context.** A deferred ticket is a claim about the future, and these made one nobody intends to
act on. Three rows reading ⏸️ for two weeks put *discovery* in every count of open work and in
every answer to "what is left", which is misleading in a register whose whole purpose is that a
reader can see the real state. Withdrawn is the honest marker: it says somebody decided, and when.

**Consequences.** `DISCOVERY.md` stays exactly as it is. It was written in the mistaken frame
D-088 owned up to, and it remains a usable artefact — the script, the outreach message, the record
template and the ten assumptions it would have tested. What changes is that nothing in the register
points at it as pending work. If the purpose ever changes, the work is to open a new ticket, not to
revive one of these: a ticket reopened two years later carries a context nobody still has.

`PRODUCT_SPEC.md` § 10's note is updated to say withdrawn rather than deferred. § 8's success
signals were already not the measure (D-088) and are left as the record of what was once intended.

Open tickets go from nine to six, and **none of the six is waiting on a decision.**

**Status.** accepted

---

## D-138 · 2026-12-01 · The coverage figures stay on the business page, and the last paths come off it

**Closes CON-109**, which had been amber since 2026-11-19 with one question left open.

**Decision.** The coverage figures — `631 file(s), 10 claimed by a rule (1.6%)` — **stay** on
`constat state` and on the published catalogue page, by the author's decision. They measure the
*catalogue*, not the code, so they are not the conflation product rule 8 forbids: nothing in them
is a path, a filename, a class or a method.

What is added is a line immediately under the heading, because a bare `1.6%` invites being read as
a score: *a low share is normal, most files implement no business rule of their own, so this
measures how much has been written down rather than how much of the product works.* The fuller
D-038 note at the foot of the page is about the whole-product total and stays where it is.

**And the guard the ticket should have shipped with.** The property — no business page names a
file, class or method — is now asserted across **every** business page kind, in
`tests/test_business_pages_carry_no_code.py`, with a second test that fails if a new page kind is
added to `publish/port.py` without being checked.

**Context, which is why the guard matters more than the decision.** This property has now regressed
three times, each time in a place the previous fix did not reach:

- **D-117** — the business repository had Java in it. D-115 took paths off the catalogue page, and
  an hour later a ticket page carrying 6 KB of `backend/src/main/java/…` went to the same
  repository. CON-109 had been scoped to a *renderer* when what mattered was the *target*.
- **D-120** — `render_state` and `render_area` emitted the same rule prose from two places, and
  only one of them knew which directory it was writing from.
- **Today** — writing the guard found the third: `## Rules whose anchors are gone` still rendered
  `anchored to \`backend/…/DeleteService.java\``. It survived D-115 for three weeks because the
  section only appears when a rule's anchors have vanished, which no routine run produces. A
  property proved on the pages that happen to render is not proved.

That section now says `1 anchor(s), none of them still in mainline — \`constat rule show R-13\`
names them`. Nothing is lost: what a reader of a business page can act on is *which rule may have
stopped describing the product*, and the paths are how you investigate that — which is what the
evidence view is for (D-115, D-118).

**Consequences.** One test in `test_product_state.py` reversed: it required the vanished path on the
page. The reversal is recorded in the test rather than applied silently, as `test_no_path_is_named`
records CON-109's first reversal — a flipped assertion with no explanation is indistinguishable from
a bug.

The guard asserts what Constat's **renderers** emit, not vocabulary a person chose. A rule statement
somebody approved could legitimately say "the site serves a robots.txt", and refusing that would be
a different and wrong rule.

Product rule 2 is unweakened throughout: every anchor stays stored and stays inspectable in
`rule show`.

**Status.** accepted

---

## D-137 · 2026-11-30 · Three commands become three flags, and one of them fixed a defect

**Closes CON-135. Amends D-060's surface (not its decision), D-107 and D-108's command shapes.**

**Decision.** Three merges, taking **26 sub-actions to 20** — better than the 21 predicted, because
two of the three collapse their subparsers entirely.

**1 — `config reader|merge-on-accept|target` → `constat config [KEY] [VALUE] [--unset]`.** Three
subcommands with identical shapes in front of a settings table. **Bare `constat config` now shows
every setting with its value**, which the split could not do at all: it printed the help, which
lists the keys and none of the values — and that is the first question anybody has about a workspace
they did not set up.

The cost is real and is paid in one place: argparse no longer validates the value, because the
accepted set depends on the key. It is validated in the runner instead, and the refusal has to be at
least as good as the one argparse wrote — it names the key, the value given and the alternatives.
**One test changed from asserting `SystemExit` to asserting the behaviour** (exit 2, and a message
naming both readers), which is the stronger assertion and was worth making: the old test pinned
argparse's mechanism rather than the product's promise.

**2 — `message list|verify` → `constat message`, with `--no-verify` for the fast path.** There was
no reason to want the list without its status, and the status already has an honest third answer —
*cannot be checked*, for a message with no literal run long enough to search for (D-083). So the
listing carries it:

```
1 message(s), checked against mainline:

  M-1  "Transfer declined — daily limit reached"
      shown by 1 rule(s) · found — billing:limits.py

1 found, 0 not found, 0 not checkable.
```

The two reads are joined on the **text**, which is a message's identity (D-082). `ref` is the
obvious key and is wrong: a message accepted before it was cited has none, and a test strips the
citations to pin that.

**3 — `rule show` + `rule history` → `rule show [--history]`, and this one fixed a defect.**
Identical signatures, same object, two views of it. But `show` resolved its argument with raw
`catalogue.find` while `history` went through `_resolve_rule` — so **`rule show AR-2` answered "no
rule" for an area label the area page had just shown the reader**, while `rule history AR-2` worked.
`_resolve_rule` is a strict superset: it refuses a bare number (CON-81's trap) and resolves the
derived area label (CON-118). Merging put `show` on it.

**This is the family D-107 fixed and missed.** CON-103 was written because `rule history 1` meant
row 1 while `rule accept 1` meant proposal 1; it made the arguments consistent and never asked
whether two commands were needed — and left one of the two resolving differently. The confusion was
a symptom.

**Consequences.**

- **1653 tests pass**, eleven new. 16 `rule history` invocations rewritten across seven files.
- **The merges were proposed and refused once, by me.** Asked whether any actions could be merged, I
  said no and defended each pair from the decision log. The author pushed back; reading the surface
  instead found all three in a few minutes. D-136 recorded the same lesson for a defect. **The log
  says why a thing was built, never whether it still earns its shape.**
- No schema change, and nothing a reader of the catalogue sees is different.
- **`checkpoint list`/`changes` was examined and left.** Mergeable in principle, but "which
  checkpoints exist" and "what moved since the last one" produce very different output, and
  conflating them makes the common answer longer. The weakest of the four candidates.
- `demo.sh` exits 0 with both new forms.

**Status.** accepted

---

## D-136 · 2026-11-30 · `review` refreshes every page it counts, and `document` becomes `gather`

**Closes CON-134. Amends D-018's choice of the word `document`, and D-111's division of labour
between `review` and `publish`.**

**Decision.** Four changes, from being asked where the flow could be simplified. One is a defect
fix; the other three make the surface say what it does.

**1 — `review` refreshes all three generated page kinds, not two.** It published the ticket page,
the status page and the index, and **left the area pages alone**. Since CON-116 the status page is
an *index* of areas rather than a listing of rules, so a business reader's path is status page →
area page, and the area page is the one carrying the rules. A verdict recorded through `review
--record-decisions` therefore updated the count and not the page it counted: the status page said
*payments — 3 rules* while the payments page still held two.

**This is the CON-119 failure exactly** — D-123 found that one *"by asking why the review pages were
empty: the index listed four and the wiki held two."* What let it through is that **no test asserted
it**: `publish_areas` was only ever called directly in tests, never through `review`. Two tests now
cover it, and both fail when the call is removed.

**2 — `document` is renamed `gather`.** D-018 chose `document` as the ticket-scoped verb and
reserved `review` for the governance act. The first half has not aged well: since D-111 and D-118,
`review` and `publish` write the pages people read while the ticket's *document* is the technical
view that stays at the terminal. So the command named after the published artefact was the one that
does not produce it. `gather` says what it does, matches `operations.gather` underneath, and leaves
the MCP prompt free to keep the name `document` honestly — the prompt runs the whole loop (gather,
read, submit), which is a different job from collecting evidence.

**Retired rather than aliased**, the posture D-109 took for `analyse` and `snapshot`: `constat
document` now exits 2 naming the valid commands.

**3 — the demo stops teaching a flag the design removed.** D-060 made the reader a workspace
setting so that no per-run flag is needed — `PROJECT_STATUS.md` has said *"no flag needed, ever"*
since then — and `demo.sh` set `--reader mcp` and then passed `--no-provider` on every call anyway.
Verified: on an MCP workspace `ticket add 402` exits 0 and reports *"no rules identified — this
workspace reads through an agent"*. The demo is what a new person copies, so it was teaching the
opposite of the decision. Dropping the flag also makes D-060 visible there for the first time.

**4 — `LOOP.md` draws three steps instead of four.** `publish` was drawn as a mandatory stage after
the decision **because of the defect in 1**: with the area pages stale, it really was necessary.
With `review` refreshing everything, `publish` is what you run when **no ticket changed anything** —
after `constat baseline` — which is an entry point rather than a stage. All five mermaid diagrams
were verified to parse with `mermaid.parse` under jsdom rather than assumed, per `CONTRIBUTING.md`.

**Consequences.**

- No schema change. **1642 tests pass**, two new; 24 CLI invocations renamed across eight test
  files, and the MCP prompt name, the `document` table and the stored-document concept left
  untouched — the renamed thing is one command.
- `demo.sh` exits 0 with the flag gone.
- **Three merges were identified and not done**, on the author's challenge that the surface could be
  smaller: `config reader|merge-on-accept|target` → `config <key> [value]` (three identical shapes
  in front of a settings table), `message list|verify` → one command that lists *with* status, and
  `rule show` + `rule history` → `rule show --history` (identical signatures, two views of one
  object; D-107 already found this pair a correctness trap and fixed the arguments without asking
  whether two commands were needed). That would take 26 sub-actions to 21. Raised as **CON-135**,
  because it is a surface change with no defect behind it and this ticket had one.
- **The four findings came from a question, not from the code.** Asked to find simplifications, the
  defect in 1 fell out of comparing what `review` publishes against what `publish` publishes — two
  lists that should have matched and never had a test saying so. That is the fifth time this
  register records a defect found by reading the surface rather than by running the suite.

**Status.** accepted

---

## D-135 · 2026-11-30 · A decision page carries the exact words the user is shown

**Closes CON-133. Extends D-130's reasoning to the field it missed; D-082 is unchanged.**

**Decision.** A rule proposal's messages travel to the documentation target on `Awaiting` and are
quoted on the page a verdict is written on, under the statement and the examples. The quotation goes
through `guard_publication` like every other field that reaches a target.

**It is D-130's argument one field over, and the sharper case.** CON-127 put the examples on the
decision page because *approving a statement without its cases is approving a sentence*. Messages
were stored from CON-82, shown by `rule proposals`, carried on the proposal — and absent from the
one page where a human decides. The asymmetry matters more here than it did for examples, because a
message is **the only part of a rule anybody can check**: a reviewer may be unsure whether a limit
is really enforced, and is never unsure whether the screen says what the catalogue claims.
Approving "the user is told why" with the words on another page is approving a claim whose evidence
the reviewer cannot see.

**How it was found, which is the part worth recording.** Not by review and not by a test. The author
asked whether folding the message display into the rule's page was *"just about documentation
structure"* — and checking that answer honestly meant reading what `Awaiting` carries. It carries
`id`, `name`, `statement`, `previous`, `examples`. The question was about layout; the answer was a
missing field on a decision surface.

**The scan was extended with the field rather than after it.** This is the CON-123 defect a third
time — content reaching a published page by a route `guard_publication` does not read — and the
third time it was anticipated rather than shipped. `_awaiting_text` gains the message texts in the
same change, and the test was **run against unfixed code to watch it fail open**: with the one line
reverted, a credential inside a message publishes without refusal.

**D-082's exemption is untouched, and a test pins both directions.** A message is exempt from the
*code-leakage* gate (D-066) because real product text contains file names and error codes, and
refusing those would corrupt the one field whose whole value is being verbatim. That exemption is
about D-066 and nothing else: a credential quoted inside an error string is still a credential
leaving the machine. So `Could not read render.ts` publishes, and a message carrying a token
refuses.

**A blockquote, and that is a correctness choice rather than a style one.** `parse` reads a decision
**wherever it appears** — only an *unreadable* line is confined to below the `## Decisions` heading.
A message is verbatim product text and may say anything, so a string that happens to read
`7: approved` would otherwise arrive as a verdict nobody gave. `DECISION_LINE` is anchored, so it
cannot match a line beginning `>`: the quotation is safe where a bare line would not be. A newline
inside a message is re-prefixed for the same reason, because an escaped second line is a line
`parse` reads.

**Consequences.**

- No schema change. The data has been stored since schema 18; only the surface was missing.
- **1640 tests pass**, six new: the quotation reaching the page, absence when there are no messages,
  the verdict-shaped message, the newline, the credential refusal, and the file-name exemption
  holding.
- **The separate message section in the catalogue is left alone**, and is the part that *is* only
  structure. Two of 26 actions and a page section for seven strings is disproportionate, but it
  costs a reader nothing they cannot skip. Folding it is a rendering ticket nobody has raised.
- `rule proposals` at the terminal already showed messages, which is why this was invisible: the
  information existed on the path a developer uses and was missing from the path a business reviewer
  uses. **That is the shape of all four defects CON-120, CON-122, CON-127 and this one found.**

**Status.** accepted

---

## D-134 · 2026-11-30 · The forge tickets are withdrawn, and D-133's command count was wrong

**Withdraws CON-16 and CON-17. Corrects a figure in D-133**, which cannot be edited.

**Decision.** No forge integration is built. `CONSTAT` identifies a repository and traces a proposal
using `git` and nothing else.

**CON-16 — read GitHub repository metadata — withdrawn because Constat must stay
platform-agnostic.** D-105 already settled this and settled it on the stronger argument: the
decision-reading path uses plain `git` — clone, read one file, `git blame` — so it runs on any git
repository and holds no credential, where a forge API needs a backend and a secret per platform.
The ticket's own done-when is met by a better mechanism in any case. Repository identity is the
**root commit** (D-025), which survives a move, a rename and a re-clone where a forge id and a path
both fail; and the documentation target is **derived** from the remote rather than guessed (D-058,
CON-108).

**CON-17 — link pull requests to change proposals — withdrawn because it is not a requirement.** A
proposal already traces to its evidence commits (D-073), and **a commit outlives the forge where a
PR number does not**. CON-18 gave traceability its producer with the opposite posture to fetching:
`requirement_ref` is *supplied never fetched, by a person never a model* (D-104), so opening a pull
request would have Constat read an artefact it currently refuses to open on principle. A forge token
would also be a new credential class against product rule 7, which has been widened exactly once
(D-062) with an instruction in that entry not to widen it further.

**What is given up, named so this is not read as "unnecessary".** A pull request is where review
conversation lives, and getting from a rule back to the discussion that produced it is a legitimate
want — more so since D-129 withdrew comments and left a rejection's reason field as the only channel
for a reviewer's prose. If that want becomes concrete it returns as a **new ticket**, and as an
optional extra behind a port (the CON-59 shape), never on the critical path and never a required
credential. Both ids stay struck through with the reason attached, the posture D-086 took.

**The correction.** D-133 states *"13 top-level commands, down from 14"*. **Both figures are wrong:
there are 14, and there were 15.** The error was carrying forward `PROJECT_STATUS.md`'s "sixteen
top-level commands become fourteen" (D-109, which retired `analyse` and `snapshot`) as the
pre-removal number — but `release` was added *after* that, by CON-85 on 2026-11-21, taking it to 15.
So removing it went 15 → 14.

The authoritative surface, counted from the parser rather than from a document: **14 top-level
commands, 26 sub-actions across eight of them, 33 distinct leaf invocations**, plus **7 MCP tools**
and **3 prompts**, with 4 names asserted absent. Nothing functional is affected and no test
depended on the figure — which is the point. This is the drift CON-130's audit existed to catch
("five tools where there are seven", "697 tests where there are 1686"), reappearing in the entry
written one session later, which says something about how easily a count is copied rather than
checked.

**Consequences.**

- `PROJECT_STATUS.md` and `BACKLOG.md` are corrected in place; **D-133 is not edited**, and a reader
  who meets its figure finds this entry named beside it in both documents.
- The commit that carried D-133 is pushed and its message keeps the wrong figure. A commit message
  is immutable and rewriting published history to fix prose would be worse than the error.
- **A count in a document should cite where it is counted from.** No action beyond this entry, but
  it is the third time a stale figure has been found by somebody asking a plain question about the
  surface rather than by any test.
- Dead imports of `compare_revisions` and `summarise_state` in `cli.py`, left by D-109 retiring the
  two commands that used them, are removed here as the one-line clean-up they are.

**Status.** accepted

---

## D-133 · 2026-11-30 · The release concept is removed; a release line is a different object

**Supersedes D-102. Amends D-103 and D-114 by reverting what they built. Withdraws CON-86.**

**Decision.** The *declared release* is removed from Constat. Schema 24 drops the `release` table
and `rule_version.release_id`; `constat release` and `rule accept --release` are gone;
`CatalogueHistory`, the release page and the index's "By release" section go with them. CON-85,
CON-87 and CON-112 are **reverted** — not withdrawn, because the code worked and its tests passed.
What was wrong was the concept, not the implementation, and the register should be able to tell
those apart.

**The evidence is nine days of use.** The concept shipped on 2026-11-21. Measured on 2026-11-30, the
only live workspace there is holds **0 declared releases and 0 versions agreed for one, against 25
accepted rule versions** — including the eight approved in a browser, the first decisions ever taken
by somebody who never opened a terminal. It was available for every one of them and nobody reached
for it. That is the standard this project already applies: three times in four days, running the
product found what the suite did not (D-091, D-096, D-097). This is the same instrument pointed at a
feature rather than a defect.

**It decided nothing, and D-087 is why.** CON-96 was written as depending on CON-85/86's two-state
model, where closing a declared release would put versions into effect — and D-087 answered the
question a different way, by checking whether a rule's evidence commits are ancestors of mainline.
That is verified where a declared release's ship is only *asserted* (D-085's own stated weakness),
so `product_state` never consulted the `release` table and nothing in the current picture did. What
remained was a label that grouped versions by name. D-103 then had to decline two of CON-87's own
words — "in effect" is not knowable and "at a release" has no ordering — which is the shape of a
concept that cannot answer the question it was named for.

**It was also actively misleading.** Asked whether removing it would make Constat suitable for
non-trunk projects, the answer is no: the trunk assumption lives in D-028/D-068 (one mainline ref
per repository) and D-087 (shipping checked against that ref), and CON-99 is what lifts it. But a
`release` table in the schema *looked* like partial support for parallel lines, which `LIMITS.md` §
3 had to spend a paragraph denying. Removing it means nothing in the store resembles an answer to a
question the code cannot answer.

**A release line is not a release, and that is why CON-99 is unaffected.** CON-99's object is a
named set of **refs**, one per repository — which can be verified against, exactly as mainline is.
A release had no ref and therefore nothing to check. Removing the label that decides nothing leaves
the object that does real work, and removes a name collision from the ticket that lands next.

**Dropping a table that recorded a human act, and the reason it is allowed here.**
`release.declared_by` is a person's name, and product rule 5 says history is durable. What makes
this safe is **not a principle but a fact: the table is empty**, here and in the only live
workspace. A `release` with rows would need migrating somewhere, not deleting. Stated plainly so
this entry is never read as licence to drop a table of human records.

**Consequences.**

- **Schema 24, six statements, no table rebuild.** `idx_rule_version_release` comes off first
  because SQLite refuses to drop an indexed column; after that `release_id` drops cleanly despite
  `rule_version` being append-only by trigger and referenced by five tables plus itself. The
  children-out-first rebuild migration 4 had to do is twenty statements against the table holding
  every frozen decision, and was not worth the case it covered.
- **`tests/test_schema.py` is new, and the rehoming came first.** The only check of a property the
  schema comments have claimed since CON-81 — *a migrated workspace matches a fresh one* — lived in
  `test_releases.py`, housed there because schema 21 happened to be the migration that wrote it
  down. Deleting that file wholesale would have dropped it, which is the near-miss D-109 recorded
  when deleting `test_models.py` nearly dropped the only coverage of `Frozen`. It was moved and seen
  to pass before anything was deleted. `test_a_release_does_not_make_a_version_current_behaviour`
  was rehomed the same way, restated as a guard on D-087.
- **The rewind helper could only undo additions, and this is the first migration that removes.** A
  workspace wound back to 23 lacked the `release` table a real schema-23 workspace has, so migration
  23 failed trying to drop it. The failure was in the helper, and the tempting fix — making the
  migration tolerate a missing table — would have hidden it. `REMOVED_AT` now replays the DDL for
  what a later migration took away, and it needs **both** bounds: the one-bound version restored
  `release` into a workspace wound back to 20, where migration 20 then failed on `table release
  already exists`.
- **Pre-existing schema drift found and not fixed, raised as CON-132.** Generalising the
  fresh-versus-migrated test past its old single rewind point shows that every point from 18 down
  diverges: column order in eight tables (`ALTER TABLE` appends; the fresh DDL lists columns where
  they read best) and one trigger's message text at migration 19. Neither is a correctness bug — no
  query depends on column order and the trigger aborts identically — but both are exactly what the
  property exists to catch. `EQUAL_FROM = 19` records what is actually checked rather than
  pretending the chain is clean.
- **SQLite 3.35 is now a stated requirement** (`LIMITS.md` § 3), checked before a migration starts.
  Not a new requirement: migration 1 has dropped `ticket.title` since D-032, so the product has
  needed it since schema 2 and nobody wrote it down.
- **Verified on real data.** `constat state` is **byte-identical** before and after, run against two
  copies of the live workspace — the pre-change code at schema 23, the new code having migrated the
  other copy to 24. The live workspace itself was not touched.
- **13 top-level commands**, down from 14. `constat release` exits 2 naming the valid choices.
- **1634 tests pass** (`pytest -n auto`), down from 1658: 1,033 lines of release tests removed, 11
  schema tests added. `demo.sh` exits 0.
- **`as_at` went with the rest, and it was the reusable half.** Reconstructing the catalogue at a
  moment needs no release concept and could be a dated read of its own. It is not kept as dead code
  — nothing called it but `read_release` — and building `state --as-at` now would be building ahead.
  It is in git history if a ticket ever wants it.

**Status.** accepted

---

## D-132 · 2026-11-25 · The catalogue is readable over MCP, and a read is a front door

**Decision.** Two read-only tools: `read_catalogue_tool` lists the rules a person has accepted, by
area, and `read_rule_tool` returns one in full — its behaviours, its cases, the exact user-visible
text it quotes, and the paths it is anchored to with what grounded each one. Accepted rules only:
no proposal ids, no queue, nothing a model could mistake for a decision it may make.

Both pass through `guard_read`, a fourth entry point to the scanner, **unconditionally** — not only
when a provider is configured.

They write nothing, not even an override record.

**Context.** From *"can we implement the actions which cannot be used through mcp as skills?"*,
answered no. A skill is one vendor's instruction-packaging format where MCP is the protocol
(D-045), and D-055's absence of an `accept` tool is enforceable only *as a tool list*: a skill
telling a model to run `constat rule accept 1` with the shell it already has is the same act behind
a weaker guard.

Asking it was useful because it exposed that "not on MCP" had been covering three unrelated
reasons, and only one of them is a principle:

1. **A person must decide** — `rule accept`, `reject`, `retire`. Never exposed, by any mechanism.
2. **It writes outside the workspace** — `review`, `publish` (D-058).
3. **Nobody got round to it** — everything read-only.

This is the third group, and the gap was narrower than it first looked: `get_payload` already
carries the catalogue (D-098), so a reading sees it *during* a document run. Outside one, an agent
asked "what do we already say about retention" had no way to find out — and a reading that cannot
see the catalogue proposes duplicates (D-050).

**Consequences.**

**`guard_read` is credentials only, deliberately.** `scan_disclosure` exists for a page published
to a business audience and refuses on hostnames, addresses and described weaknesses; its commercial
detector would refuse "a transfer above 500 euros is refused", which D-095 names as this project's
own canonical example of a legitimate business rule. An accepted rule handed back to the agent that
will propose against it is not a published page.

**The gate was proved rather than assumed.** With `guard_read` stubbed out, `read_catalogue` returns
a credential sitting in an accepted rule's statement. CON-123 shipped this defect twice — a field
added to what leaves, without the scan reaching it — so it is now checked by stubbing the gate and
watching the leak before the gate is kept.

**Paths are included, and that does not contradict D-115.** That decision took file paths off
*published business pages*. The audience here is the reading that will propose against the rule, and
an anchor without its path tells it nothing. `grounded_in` comes too, so it can tell a rule read
from a ticket's own changes from one grounded in mainline (D-072).

**Nothing is recorded.** An export records a run when a human accepted findings, because the payload
then left and that acceptance is an event. Here the same acceptance is reported to the caller and
the read is repeatable, so a run row would be an event with no decision in it.

**The tool list is seven and the test still asserts it exactly**, so the absence of `accept` cannot
be lost quietly — the property that made the answer to the original question "no".

**Status.** accepted

---

## D-131 · 2026-11-25 · A commit found by message is excluded by what is named *first*

**Decision.** `find_ticket_commits` applies an exclusion to commit-message attribution and to the
landed check, not only to branch-name attribution. The rule is **narrower** than the branch one and
deliberately not shared with it:

1. **The subject naming this ticket settles it.** `Fix #622 and #630 in one pass` belongs to both
   and is kept for both.
2. **Otherwise the ticket named first wins.** A message leads with the work it does and refers to
   other tickets afterwards, so a ticket named before this one is the one the commit belongs to.

Exclusions are reported on the landed path too, which they were not.

**Context.** D-125 built this exclusion for branch-name attribution and left the sibling path
without it. Found by running the product: `document 632` returned exactly one commit and it was
**631's merge**, mentioning `#632` only in prose about what 631 fixes that "632's drain cannot fix".
Rules for 632 would have been anchored to 631's files — wrong evidence, which product rule 2 exists
to prevent and which is worse than a wrong summary.

**Why the two paths cannot share one rule.** A branch carries whatever it was cut from, so there
*any* mention of another ticket is enough, and over-excluding is the accepted cost. A commit that
names this ticket is strong evidence, and excluding it on any other mention would drop `Fix the
crash for #622 / Fixes the regression from #612` from 622's evidence. D-125 chose that error
direction on purpose: **under-excluding is visible, over-excluding is silent.**

**Why "first named" and not "the subject".** The first implementation let the subject arbitrate and
was wrong on the second live case within minutes: `Stop offering the owned-article system tag as a
followable interest` names no ticket in its subject at all, and its body opens "237feed-ai #631, the
half #632's drain cannot fix". A subject-only rule keeps that for 632. Ordering catches it, and rule
1 keeps ordering from eating the genuinely-both case.

**Consequences.** On the live repository 632 goes from *pending, one commit, which was 631's* to
*landed, four commits of its own*, with three of 631's excluded and named. 630 drops 631's merge
too. Nothing was lost: every excluded commit is still attributed to the ticket it belongs to.

**It remains a heuristic, and still reports itself.** `NAMES_A_TICKET` sees `#631`, `feat/631-` and
`ABC-123` and nothing else — a subject saying "631's work" in prose is invisible to it, which a test
records rather than hides. The narrowness is the point: a message says "30 days" and "22,100
articles" far more often than it names a ticket.

One cost: the message path now reads each candidate commit's full message, one `git show -s` per
candidate, where it previously had only the subject. Candidates are the commits matching a ticket
grep, so this is a handful per repository.

**Status.** accepted

---

## D-130 · 2026-11-25 · A decision page carries the rule's examples, and says its effect in two lines

**Decision.** `Awaiting` carries the proposal's examples to the target, and a decision page renders
them as a two-column table — *In this situation* / *This happens* — under the statement. The
statement is introduced in plain words rather than in Constat's vocabulary: **It says:** for a new
rule, **It changes a rule. It said: … It would now say: …** for a revision. The instructions below
are shortened, because every one of these pages repeats them.

The examples go through `guard_publication` from the moment they are carried, not afterwards.

**Context.** *"I do not see example for rules in the decision, add them with a more succinct
explanation of the new rules effect."* Examples have been stored since CON-80 and shown by `rule
proposals`, and the one page where a person has to judge a rule did not carry them. A statement is
one sentence; the example is the case that tells a reviewer whether they agree with it. Asking
someone to approve a rule while withholding the cases it decides is asking them to approve a
sentence.

The `**NEW** —` / `**WAS** —` / `**NOW** —` labels went with it. They are Constat's internal
vocabulary for a revision, on a page whose only reader is a business reviewer.

**Consequences.** Two that are worth stating.

**The scan was extended with the field, not after it.** CON-123 shipped a defect of exactly this
shape one field earlier — a statement travelling to the target as `Awaiting` data the target renders
itself, by the one route `guard_publication` could not see. Examples are free text from a model and
can carry anything a statement can. `_awaiting_text` includes them, and the test proving it fails
open was run against the unfixed code before the fix was kept.

**An existing page cannot gain them.** D-105 means a decision page is written once and never again,
so the examples reach only pages seeded after this. The three pages for 632 were deleted and
reseeded by hand — checked for a written verdict first, none held one. Any page a reviewer has
already written on keeps the older layout, which is the correct trade: their verdict is worth more
than the formatting.

**Status.** accepted

---

## D-129 · 2026-11-25 · Comments are out of MVP scope; the MVP ships with accept and reject

**Decision.** CON-39, CON-47 and CON-48 are withdrawn. The MVP has no comment: a reviewer's input
is a verdict — `approved` or `rejected`, with an optional free-text reason on the rejection — and
nothing else.

**This supersedes the "Comment" row of D-043's table**, which listed three forms of human input and
is the only place Constat ever promised the first one. D-043 is not rewritten (it never is): its
reasoning about authorship stands in full, and the row describing a mechanism is superseded here.
Two of its three forms remain, and they are the two that were built.

**Context.** The author's decision, asked for in those words. Comments were never on the critical
path for what this MVP is: the loop that works end to end is evidence → reading → verdict → record,
and a comment improves the *quality* of the next reading without being needed for the loop to close.

The investigation that preceded this is worth keeping, because it is the reason withdrawing is
cheap rather than lossy. CON-122's page-per-proposal turned out to supply the durable anchor CON-39
owed: one file per rule proposal, written once, never rewritten, with `git blame` already attributing
every line. And `parse` already hands back every line it cannot read as a verdict, verbatim and with
its number — so a reviewer's prose is already *in Constat's hands* at the moment it is reported and
discarded. Had this been built, it would have been mostly "stop throwing that away". It is withdrawn
on scope, not on difficulty.

**Consequences.** One real capability is given up, and it is stated plainly rather than filed as
pending:

- **A reviewer who disagrees with one sentence must reject the whole reading.** D-036 records a
  rejection as *inconclusive* rather than wrong, so what they actually objected to is lost. The
  rejection's reason field is the only channel left, and it is attached to the whole proposal rather
  than to the sentence.
- **Nothing a human says reaches the interpretation pass.** A second round re-reads the new commits
  and proposes against them. That is the evidence half of the feedback loop and now all of it there
  is, permanently rather than for now.
- **`get_payload` will not grow a comments field**, and no MCP tool will ever submit one. That part
  was never only about scope: a comment directs the next reading, so a model writing its own
  comments would close a loop on itself — the same reasoning that keeps acceptance off the agent
  surface (D-045).

`ARCHITECTURE.md` § 2.1 and `LIMITS.md` § 5 already describe both consequences. What changes is why:
they were sequencing, and they are now the shape of the product.

**Status.** accepted

---

## D-128 · 2026-11-25 · The state of a ticket is in its path, and a rule's page is named

**Decision.** `decisions/` has two subfolders. A ticket with rule proposals awaiting a verdict is
published at `decisions/to-review/<REF>.md`, with its rules in `decisions/to-review/<REF>/`; a
ticket with nothing awaiting is at `decisions/reviewed/<REF>.md`. Deciding the last rule **moves**
the page and the folder, by `git mv`, so content and history survive.

A rule's page is named `<id>-<name>.md` — `26-an-article-that-reaches-nobody-is-counted.md`. A rule
proposal's name is immutable once stored, so the filename does not churn. The page is found by its
**id**, not its filename, so a page seeded under the older scheme is never duplicated and a verdict
is still read from inside the file.

Both folders are read when looking for a verdict, and so are the paths this moved past.

The page CON-124 added — `awaiting.md`, "what needs a decision" — is **withdrawn**. It existed to
make the division visible, and the folder does that where a reader actually navigates.

**Context.** *"I was expecting to have two sub folders under decisions instead, one for tickets
reviewed and one for tickets to review. Also add a title to every decision page in the navigation
panel, the format expected is number-the-title-here.md"*, after *"there is no visible division
between reviewed and to review"* — said while the division was already on the index, as two
near-identical tables under a small `###`.

Both halves are about one surface: the target's own page tree. The index can say whatever it likes
and a reader browsing the tree never sees it; and a tree of `26.md`, `27.md`, `28.md` says nothing
about what any of them is.

I argued against putting the state in the path and was overruled, which was the right call: the
objection was about a cost, not a defect, and the cost buys the only division that shows up where
people look.

**Consequences.** Stated rather than hidden: **a ticket's URL changes when its last rule is
decided.** A link pasted into a chat stops resolving, and the pages that move include files a
reviewer wrote — Constat moves them, having never read or altered them. Everything that links to a
ticket page now has to know its state: `_page_link` takes `decided`, and `render_rule`,
`render_area` and `render_index` take the set of references with nothing awaiting, computed from the
queue rather than stored, because a cached flag is one more thing that can disagree with the truth.

The ticket page is two folders deep, so a link from it to a root page climbs `../../`. That depth is
derived in two places — the renderer and the target — and stays in step only because a test asserts
they agree.

The CON-123 collision guard is now moot for the case that motivated it: nothing Constat writes lands
on `decisions/<REF>.md` any more, so that file is only ever read. The guard stays for a page a
person writes at the ticket's own path, because the cost of being wrong there is a decision somebody
believes they made and the cost of the check is a string comparison.

**Status.** accepted

---

## D-127 · 2026-11-25 · One folder for deciding, and the index splits waiting from decided

**Decision.** `reviews/` is gone. A ticket's page is published at `decisions/<REF>.md`, directly
above the `decisions/<REF>/<N>.md` pages it links to — one folder for the whole act of deciding,
nesting the way a wiki already nests it. The ticket page lists each proposal by **name and link
only**: the statement lives on the page the verdict is written on and nowhere else.

The index's ticket list splits in two: *Awaiting a decision*, with a count of rules per ticket, and
*Decided*. The second says in terms that it is **not** a claim the work shipped, because Constat
records no ship (CON-86 is unbuilt).

The ticket page moved **onto** the path the reviewer's own file used to occupy. So the generated page
carries `<!-- constat:generated -->`, and a file at that path without it is treated as a person's:
publishing **refuses**, naming `--record-decisions`, and nothing is written. Reading does the
converse — an unmarked file there is still read as a reviewer's (D-126).

**Context.** From *"is there a way to merge reviews and decisions, the layout feels confusing to
me"*, with *"also divide reviewed tickets and tickets to review"*. The confusion was real and had
two causes. Two sibling folders for one act, so the path told a reader nothing about which page to
open; and each statement printed twice, once on the ticket page and once on the page where it is
decided, which reads as two places to decide the same thing. The only thing that genuinely has to
stay separate is **what Constat regenerates** from **what a person wrote** — that is one file
boundary, not two folders.

The index's single list answered "what has been published", which nobody asks. The question a
reviewer opens that page with is "is there anything for me to do".

**Consequences.** A real defect fell out of it. The credential gate scanned the page body, and this
change took the statements off the page and left them travelling to the target as `Awaiting`, which
the target renders itself — so a credential in a rule statement would have reached a target by the
one route the gate could not see. `guard_publication` now scans the body **and** every awaiting
proposal's name, statement and previous statement. Found by `test_a_credential_in_a_statement_refuses`
failing open rather than by review.

A target published before this needs a one-off migration: the old `reviews/` pages and any
`decisions/<REF>.md` are deleted by hand after their verdicts are recorded. Done on
`237feed/237feed-ai-gate` and its wiki on 2026-11-25; every file removed was checked for a written
verdict first and none held one.

**Status.** accepted

---

## D-126 · 2026-11-25 · One decisions page per rule proposal

**Decision.** A rule proposal awaiting a verdict gets its own page on the target:
`decisions/<REF>/<N>.md`, holding that proposal's name, its statement — WAS and NOW when it revises
a rule — and one blank line to write a verdict on. The review page links to it per proposal
(*Decide `#26`*). The page is seeded when the proposal first appears and never written again.

This supersedes the appending half of D-119: there is no ticket-wide decisions file to append to any
more, so the amendment D-119 made to D-105 is withdrawn and **D-105's original promise stands
literally** — Constat writes a reviewer's file once and never touches it again.

A target published before this keeps its `decisions/<REF>.md`. Constat neither rewrites nor deletes
it, **and keeps reading it**: it may already hold verdicts nobody has recorded, and a reader that
stopped looking there would drop a decision somebody believes they made — the substitution D-041
exists to prevent. Verdicts are now reported in proposal order (numeric ids first, in order;
non-numeric names after), because the order of the files is no longer the order somebody typed in.

**Context.** From *"it seems like i still cannot provide a decision per rule"*, looking at
`decisions/630` on a wiki. Every mechanism for deciding one rule at a time already existed — one id,
one line, independently recorded (D-106) — and the thing in the reviewer's way was the **page**. A
wiki has one Edit button per page, so a page carrying three proposals is a form for deciding three
proposals, whatever the file format allows. D-119 made the ids visible; it did not make them
separately editable.

A page per proposal also makes the unit of history the unit of decision: the commit that carries a
verdict touches that rule's page and no other, which is what the attribution read in D-106 claims to
describe.

**Consequences.** `decisions/` grows a directory per reference. The append machinery CON-115 built —
`mentioned()`, the prompt writer, the ticket-wide template — is gone, and with it the class of bug
it carried (a prompt counted as already written, a file staged only when seeded). Two decision files
can now exist for one reference during the transition, which is why the reader looks in both.

**Status.** accepted

---

## D-125 · 2026-11-22 · A commit that names another ticket is not this ticket's evidence

**Closes CON-121.** Narrows the branch-name half of D-031.

**Decision.** Branch-name attribution still takes everything a named branch
adds to mainline, **except** a commit whose message names a different ticket.
The exclusions are carried on the match and printed in the document.

**Context: wrong evidence, not a wrong summary.** `gather_evidence("630")`
returned five commits, four of them 632's. `feat/630-interest-filter-phase0`
was branched from a `develop` that already held 632's unmerged work, and
"everything this branch adds to mainline" is therefore everything develop had
too. Rules written from that payload would have been anchored to
`DeleteScheduler.java` and presented as what 630 changed — the failure
product rule 2 exists to prevent, and the third face of the Git Flow limit
today after D-121.

**Where the branch and the commit disagree, the commit wins.** A commit
saying *"Merge feat/632-… for 632"* is 632's, whatever branch carries it.

**The pattern is narrow and errs towards keeping.** `#632`, `feat/632-`,
`ABC-123` — and nothing else. A message says "30 days" and "22,100 articles"
far more often than it names a ticket, so a bare `for 632` is **not**
excluded. That limit is deliberate and tested: under-excluding leaves
evidence a reader can see and argue with, while over-excluding drops real
evidence silently.

**Reported, never applied in silence.** A commit of this ticket's own work
that mentions another in passing — "fixes the regression from #612" — is
excluded too. The document names every exclusion with its SHA and the ticket
it was attributed to, so a reader can disagree with the heuristic.

**What this does not fix.** Message attribution is unchanged: a commit naming
two tickets is evidence for both, which is why 631's commits appear under 632
— they say `#632` in terms. That is a positive claim by the commit rather
than an inheritance, and it stays.

**Status.** accepted

---

## D-124 · 2026-11-22 · A prompt says what is being decided, and a revision shows both statements

**Closes CON-120. Extends D-119.**

**Decision.** The prompt Constat appends to a decisions file carries the
proposal's name and statement, indented above the line to write on. A
proposal that revises a rule shows **WAS** and **NOW**. The review page shows
the same pair.

```
    #26 daily-limit
    WAS — A transfer above 250 euros is refused.
    NOW — A transfer above 500 euros is refused.
26:
```

**Context.** D-119 put ids in the file so a reviewer need not copy them from
the review page. It left them bare, so the reviewer still read the statements
on one page and wrote verdicts on another — and for a revision **neither page
said what had changed**. The review page rendered the new statement alone,
which cannot answer the reviewer's actual question: *is this a change, and is
the change right.*

**The context is indented**, which `parse` already skips — the same mechanism
that stops the template's worked examples arriving as decisions nobody made
(D-105). So nothing Constat writes into the reviewer's file can be read back
as a verdict, which keeps the file's one safety property intact.

**A missing "before" is shown as a new rule, never guessed.**
`revises_rule_id` is a claim rather than a key (D-050): if the rule it names
is gone, the reviewer sees no WAS line rather than an invented one.

**Consequences.**

- Prompts already written stay bare. Constat never alters a line it has
  written into that file, so a file seeded before this keeps its ids without
  context and only new proposals get the fuller form. The alternative is
  rewriting the reviewer's file, which is the one thing D-105 forbids.
- `Target.publish` takes `Awaiting` records rather than id strings. A target
  that ignores them still works.

**Status.** accepted

---

## D-123 · 2026-11-22 · The index lists the pages published to *this* target

**Closes CON-119. Narrows D-113.**

**Decision.** `published_pages` takes a target and the index is rendered
after the target is resolved, so it lists only what was published **there**.

**Context: two of four links went nowhere.** On the live wiki the index
listed four review pages and the target held two — one had gone to the
project repository and one to a throwaway bare repo days earlier. The page
whose own last line says *"a page it never published is not [listed],
however much the work exists"* was linking into nothing.

**The record always held the target**; nothing read it. `publish_document`
has stored `location` — `<url> :: reviews/632.md` — since D-058, and D-113
read every row regardless of where it went. The fix is a filter and an
ordering: resolve the target first, then render, because an index cannot
know which target it is for after the fact.

**What stays true.** The index still lists what Constat *published* rather
than what is on the target now: a page deleted by hand is still listed, and
the page says so. Reading the target to find out would make the index a
report on the filesystem rather than on Constat's own record, and the two
answer different questions.

**Status.** accepted

---

## D-122 · 2026-11-22 · A rule is shown under a per-area label, which is not its citation

**Closes CON-118.** Does **not** supersede D-081.

**Decision.** On an area page a rule is shown as ``AR-2`` beside its citation
— `` `AR-2` (`R-13`) ``. The prefix is initials for a multi-word area, the
first two letters for a single-word one; the number is the rule's position
within that area. Both are **derived at render and never stored**.

**Why this is a label and not a citation.** D-081 made `R-7` flat on the
reasoning that an area is mutable by design (D-079), and that an identifier
encoding a mutable fact becomes a false claim the moment that fact changes.
That reasoning is untouched and is the reason the two coexist:

| | `R-13` | `AR-2` |
| --- | --- | --- |
| stored | yes | no |
| survives the rule being re-filed | yes | no |
| survives a rule above it moving away | yes | no |
| what a command takes | yes | also, by resolution |

A reader on the *article retention* page sees rules numbered within the thing
they are reading, which is what was asked for. A reader quoting `AR-2` a year
later may find it names a different rule — which is exactly what D-081
predicted and is accepted here, because the citation beside it does not move.

**It resolves.** `rule show AR-2` and `rule history AR-2` work, by
recomputing the mapping rather than looking it up. A label nobody can type
back is decoration (CON-81's argument, applied one level down).

**An unplaced rule gets no label.** It is not in an area, and inventing a
prefix for the absence of one is the false claim D-081 names.

**Collisions are broken deterministically**, by lengthening from the area's
own letters rather than appending a number — a number beside a number reads
as part of it. The mapping depends on the set of areas and nothing else, so
two runs over one catalogue agree.

**Consequences.**

- An area page rendered without the mapping still shows citations and is
  still correct. The label is an aid, never a dependency.
- Re-filing one rule renumbers those below it in both areas. That is the cost
  of a derived number, and it is why nothing stores one.

**Status.** accepted

---

## D-121 · 2026-11-22 · A merge commit is not checked for shipping

**Closes CON-117. Amends D-087.**

**Decision.** The shipping check skips commits with more than one parent. A
merge introduces no change of its own — the work is in its parents — so
asking whether a merge is an ancestor of mainline answers a question about
branch topology rather than about the product.

**Context, found in the live workspace rather than in a fixture.** Ticket
632's evidence was two commits: the work, and a merge of its branch onto
`develop`. Accepting the rules merged the same branch onto `main`, producing
a second merge commit with **identical parents** — one commit object per
branch, carrying the same change. The develop-side merge can never be an
ancestor of `main`, so all five rules reported as *"agreed, not yet shipped"*
while the commit carrying the change was in mainline and had been for hours.

That is `LIMITS.md` § 3's Git Flow limit producing a **confidently wrong
claim about the present** — the exact failure D-087 was written to prevent,
arriving through a case D-087 did not consider.

**Skipped, never counted as shipped.** If a rule's evidence is all merges,
nothing is checked and it falls through to *uncheckable*, which stays in the
picture and is flagged. A merge is not evidence that work landed; it is
evidence Constat declines to read.

**A commit git cannot read is not a merge**, deliberately. Saying otherwise
would skip it, and skipping is how a commit stops being checked at all — a
vanished commit must still reach `contains_commit` and be reported as
**unknown** (D-087's third answer).

**What this does not fix.** Constat still assumes one mainline (D-076), and a
rule read *only* from a develop-side merge now reports as uncheckable rather
than as shipped. That is the honest answer and not a good one; the limit
stands until CON-99.

**Status.** accepted

---

## D-120 · 2026-11-22 · The status page indexes the areas; a rule is rendered once

**Closes CON-116.** Completes CON-111's done-when, which was half-built.

**Decision.** Three changes to the published business pages:

1. **`render_rule` is the single place a rule becomes prose.** `render_state`
   and `render_area` each emitted the citation, statement, read-from line and
   examples table.
2. **The status page indexes the areas rather than listing the rules.** Each
   area is one line with a link and a count; the rules live on their own page.
3. **`the-product-as-it-stands` is renamed `status`.**

**Context: the duplication was found by asking whether it existed.** The two
pages carried the same bytes for every rule — and only one renderer had been
taught which directory it wrote from, so **every "read from" link on every
area page resolved nowhere** while the status page's copy of the identical
line was correct. That is the third value this afternoon derived in two
places and drifted (D-113 and D-116 are the others), and the first where the
output was visibly wrong for a reader rather than for a test.

CON-111's done-when already said *"the catalogue page lists the areas rather
than every rule"*. The pages were built and that half was not, which is how
one catalogue came to be rendered twice.

**The status page keeps what only it can say**: which revision of each
repository was read, what is agreed but not yet shipped, what could not be
checked against mainline, and how little of the product any of this
describes. Those are claims about the catalogue as a whole, and no area page
can make them.

**On the rename.** `the-product-as-it-stands` described the page well and
read as a sentence rather than a name; `status` is what a reader looks for.
The old page is **not migrated** — a workspace that published before this
leaves it behind, as it did for the flat layout (D-117).

**Status.** accepted

---

## D-119 · 2026-11-22 · The decisions file is prompted, one line per undecided proposal

**Closes CON-115. Amends D-105** in one clause.

**Decision.** When a ticket page is published, Constat **appends** a line to
its decisions file for every proposal awaiting a verdict that the file does
not already name:

```
## Decisions

17:
18:
```

The reviewer writes `approved` or `rejected — why` after an id. A line already
in the file — theirs or an earlier prompt — is never read for meaning, moved,
rewritten or removed.

**Context: "I would have expected to be able to approve every rule changed one
by one."** The mechanism always allowed exactly that — one proposal, one id,
one line. What was missing is that nothing put the ids in front of the
reviewer: they were on the review page, and the file where a verdict goes was
blank below its heading. Reading ids off one wiki page to retype into another
is the friction, and it is worst for the audience the page is for.

**Seeding once cannot do it.** D-105 seeds the file when the page is first
published and never writes it again, so a queue that grows between review
rounds leaves the file describing the first round forever.

**Appending is not rewriting, and the distinction is the whole safety
property.** D-105 exists so Constat cannot destroy a verdict. Adding a line
below the last one destroys nothing. The clause amended is "never writes it
again", which becomes: **seeded once, and thereafter only ever appended to
with an id, never altered.**

**An unanswered prompt is silent.** `17:` with nothing after it matches
`UNANSWERED_LINE` and is neither a decision nor a refusal. Without that every
proposal nobody had reached yet would come back as unreadable on every read —
the noise that buries the lines that matter, which is the same reasoning that
produced the `## Decisions` marker (D-105).

**Two bugs, both found by running it:**

- `mentioned()` counted the template's own worked examples, which are
  indented and use `1:` and `2:` — the first two proposal ids of any
  workspace. The first two proposals anyone ever reviews were never prompted
  for.
- The decisions file was staged **only when it was created**, so a prompt
  appended to an existing file was written to the working tree and never
  committed. Every second-round prompt was silently lost.

**Consequences.**

- `Target.publish` takes `awaiting`. A target may ignore it; the port says
  what it means and that a prompt is only ever appended.
- A reviewer may fill a prompt in place or answer below it. Both work, and the
  leftover empty prompt is silent.
- Nothing prompts on a generated page: it has no decisions file at all
  (D-117).

**Status.** accepted

---

## D-118 · 2026-11-22 · The evidence is not published, only pointed at

**Closes CON-114. Amends D-056 and supersedes the publication half of D-117.**

**Decision.** A ticket's published page is the **proposals awaiting a
verdict** — the statement, the id to decide against, who read it — and nothing
else. It is written by `render_review`, lives under `reviews/`, and
`constat review <REF> --show` prints exactly what would be published. The
stored document keeps the evidence and stays at the terminal.

**Context.** D-117 separated the evidence pages into a folder, which answered
"the business repository has Java in it" without answering whether the
evidence belonged on a page at all. It does not, for a reason that was
available the whole time and that nobody had said out loud:

**a published page of diffs looks like an archive and is not one.** It is
rewritten on every run, and once the ticket lands it regenerates with no diffs
at all, because a landed ticket contributes no evidence (D-031). The durable
record is the `run_commit` pointer — a commit SHA and a subject, deliberately
not a copy (CON-79, D-002) — reached by `rule show` and `constat document`.
So the page duplicated what the workspace holds, in a form that decays.

**D-056 is amended, not abandoned.** "What lands is exactly what
`document --show` prints" became false the moment the page stopped being the
document. The property it protected — a reviewer and a reader cannot be shown
different things — is kept by `review --show`, which prints the page itself.
Two tests assert the published bytes equal that rendering.

**The credential gate got stronger, and its tests moved.** A credential in a
diff can no longer reach the target **by construction**, rather than by a
detector catching it: the diff is not published. What can still reach it is a
rule's own statement, since the proposals are the page — so that is where the
gate is tested now. The old tests planted a credential in the stored document
and asserted a refusal; they assert it is never published instead, with a
second set driving the refusal from a statement.

**Consequences.**

- `evidence/` existed for about an hour and is gone from the live target.
  `reviews/` is the folder, named for what the page is.
- Publishing is cheaper and smaller: a page of proposals rather than a page
  of diffs.
- **A reviewer with no terminal cannot see what was read.** That is the cost,
  it is accepted, and it is reversible — the rendering is one function. The
  day such a reviewer exists, this is the decision to revisit.

**Status.** accepted

---

## D-117 · 2026-11-22 · One target, three folders: the evidence view is separated, not stripped

**Closes CON-113.** Supersedes nothing; it settles where D-058's two page
kinds live now that there are five of them.

**Decision.** The documentation target has a shape:

| | |
| --- | --- |
| the root | the business pages — catalogue, index, releases |
| `areas/` | one page per area |
| `evidence/` | one page per ticket: the technical view, made of paths |
| `decisions/` | a reviewer's verdicts, one file per **ticket** |

**Context: the business repository had Java in it.** D-115 removed file paths
from the catalogue page, and an hour later a ticket page was published to the
same repository — 6 KB of `backend/src/main/java/...`, linked prominently from
the index under "By ticket". The ticket was satisfied and its intent was not:
CON-109 was scoped to a *renderer* when the thing that mattered was the
*target*.

**The evidence view is separated rather than stripped.** Removing paths from
the ticket page was considered and rejected by the author: it is the technical
half product rule 8 asks for, and a reviewer judging a reading needs to see
what was read. A second repository was also rejected — two settings, two
credentials, two explanations. A folder gives the separation with one of
each, and a reader can tell from the path which half they are in.

**Three things this broke, each found by running it:**

- **A page in a folder reaches the root through `../`.** `_page_link` now
  takes the page doing the linking, because a link that forgot its own
  directory resolves nowhere.
- **A fresh clone has no `evidence/`.** The publisher never created the
  directory it was writing into.
- **The tombstone comparison broke again.** An area's reference and the
  reference rebuilt from its filename differ whenever the name needed
  sanitising, so the comparison is on **resolved paths** now — the third
  spelling of a bug D-113 and D-116 each fixed in one place and left
  reachable from another.

**A decisions file is seeded for a ticket page and nothing else.** The
catalogue, the index and an area page carry no rule proposal and say so in
terms, and `--record-decisions` reads a ticket's file and no other — so
seeding one beside them invited a verdict nothing would ever read, which is
the failure D-041 exists to prevent. Six such files existed on the live
target and were removed by hand.

**A decisions file stays keyed on the reference**, not on the page's path, so
moving the page did not move a reviewer's verdicts.

**Consequences.**

- `Target.page_for` routes by page kind, and `is_generated` on the port is
  the single place that distinguishes a generated page from a ticket's.
- The old flat pages on a live target are not migrated by Constat. They were
  removed by hand, and a workspace that published before this change will
  leave its own behind.

**Status.** accepted

---

## D-116 · 2026-11-22 · A page per area, and a tombstone when one empties

**Closes CON-111.**

**Decision.** `constat publish` writes a page per area the catalogue holds,
under a reserved `area-` prefix, and the index lists them. An area page is the
business half only — no file, class or method, by D-115 — and links out to the
catalogue and the index.

**An area that no longer holds a rule is rewritten as a tombstone**, not
deleted and not left as it was.

**Context: the hard part was never the page.** An area is free text frozen on
each accepted version (D-079, CON-88) — there is no area identity, no row to
point at, and **no rename operation**. An area therefore stops existing when
the last rule filed under it is re-accepted elsewhere, and nothing in the
workspace remembers a page was ever written for it: Constat's own publication
record covers ticket pages only, because an `operation` requires a document
(D-110).

So **the target is asked what it holds.** `Target.references_published(prefix)`
is new on the port, implemented by cloning and globbing. The three options for
a page with no content behind it were weighed:

- *Delete it* — breaks a link somebody may hold.
- *Leave it* — serves rules no longer filed there, with nothing on the page
  saying so. The failure this project refuses everywhere else.
- *Rewrite it* — the URL keeps resolving and the page stops claiming to be
  current. Chosen.

**The tombstone does not claim to record what was there.** It is a rewrite,
not an archive, and it says so and points at `rule history` — which is where
that question is actually answered.

**A bug found by running it, and worth recording.** The first implementation
compared **references** against **filenames**: `app install` is the reference
`area-app install` and the file `area-app-install.md`, so every area with a
space was tombstoned the instant after being written, and the catalogue page
and the area page disagreed. Comparison is now on page names throughout. The
same class of defect D-113 guarded against with a test asserting `_page_link`
and `page_for` agree — guarded in one place and reintroduced three functions
away.

**Consequences.**

- The sanitising is **one-way**, so a tombstone is titled from the filename
  stem rather than from a reconstructed area name. It does not pretend to know
  the exact name.
- A page somebody added by hand starting with `area-` is tombstoned too.
  Constat cannot tell it from one of its own and must not assume it can.
- Records no operation, on D-110's narrowing.

**Status.** accepted

---

## D-115 · 2026-11-22 · The business page names no file

**Closes CON-109, in its scoped half.**

**Decision.** The catalogue page — `constat state` and the page published from
it — no longer prints the paths a rule's anchors match. A rule is its
statement, its messages, its examples, and a link to the ticket page it was
read from. Anchors stay stored, stay in `rule show`, and stay on the ticket's
evidence page.

**Context: product rule 8, applied to the page that was breaking it.** Every
rule on the catalogue was followed by `- in 237feed-ui: src/components/Hero.tsx`
— the technical evidence view conflated into the business explanation, which
that rule forbids in terms. A reader who wants to know what the product does
was handed a TypeScript path; a reader who wants the evidence is better served
by the ticket page, which carries the diffs and the commits.

**Product rule 2 is not weakened and the test says so.** The test that
asserted the paths *appeared* is reversed — it had the right instinct and the
wrong page — and a second test asserts `rule show` still names them, so the
property it protected is protected somewhere rather than dropped.

**What is deliberately still on the page**, and why none of it is a code
reference:

- **The link to the ticket page** — a page name, not a path, and the way a
  reader reaches the evidence at all (D-113).
- **The messages a rule shows** — user-facing text is business content.

**What is deliberately left undecided**, because it is not a code reference
and the answer is not mine:

- **The "Read from" block** — repository names, revisions, file counts and
  coverage percentages. A revision is meaningless to a business reader, but
  the coverage figure is a claim about how little the catalogue describes
  (D-038), which that audience arguably needs most. Removing it would be a
  change to what the page *claims*, not a tidying.
- **Rule names** are kebab-case identifiers and read like code on a page meant
  for people.

Both are recorded in CON-109's row rather than settled here.

**Status.** accepted

---

## D-114 · 2026-11-22 · A declared release is published as a page

**Closes CON-112.**

**Decision.** `constat publish` writes a page per declared release, from the
reading `release show` already produces, and the index lists them. The
reference is the release name under a reserved `release-` prefix.

**It needs no release lifecycle, and that is the finding.** CON-86 — closing a
release putting its versions into effect — is still open and undecided, and
this does not wait on it. The page says **agreed**, which is a fact Constat
holds, rather than **in effect**, which it does not. D-103 had already drawn
that line for the terminal; this carries it to a page.

**The three kinds of claim stay apart**, because a page is read by people who
were not in the conversation and cannot ask:

- `agreed` is a **fact** — somebody accepted each version for this release.
- `stood` is a **reconstruction** derived from it, and the page says
  "reconstructed rather than recorded" rather than letting a reader assume a
  snapshot was taken at the time.
- **Nothing says the release shipped.** No ship is recorded (CON-86) and a
  release name is never parsed for ordering (D-102), so "what was in effect at
  release X" has no answer. The page says so and points at `state`, which
  verifies the present against mainline (D-087).

**A prefix is reserved rather than a name.** A release name is free text that
Constat never interprets, so a release page cannot be named by parsing. The
`release-` prefix is reserved for the reason the two whole names are: every
page is named from a reference, and a ticket called `release-2026.11` would
silently overwrite one.

**Consequences.**

- **Every declared release is republished every time**, like the catalogue: a
  release page that lags is read as current.
- A workspace with no releases publishes none, and that is not a failure —
  `release list` already says that no declared release is not a statement that
  nothing shipped.
- Records no operation, on D-110's narrowing: a release belongs to no ticket.
- If CON-86 ever lands, the page gains "in effect" and loses nothing: the
  fact/reconstruction split survives it.

**Status.** accepted

---

## D-113 · 2026-11-22 · Pages name each other, and the publication record is finally read

**Closes CON-110.**

**Decision.** A rule on the catalogue page links to the ticket page whose
reading produced it; a ticket page links to the catalogue and to an index; and
`index` is a new generated page listing every ticket page this workspace has
published. `index` joins `the-product-as-it-stands` as a reserved reference —
a ticket cannot be published over either.

**Context.** There were **no links at all** between published pages, and
nothing enumerated them. A reader on the catalogue had no path to the evidence
behind a rule, a reader on a ticket page had no path to what the product does,
and ticket pages accumulated in the target with nothing listing them. None of
that was decided; the renderers never emitted a link.

**The index reads the publication record, which nothing had ever done.**
`publish_document` has written an `operation` row since D-058, and
`PROJECT_STATUS.md` has recorded since CON-57 that nothing read one back — so
"where has this document been published" was unanswerable. The index is built
from those rows rather than from `ticket list`, and the difference is the
point: **it lists pages that were published, not pages that could be.** A
ticket nobody published is absent, because there is no page to link to. Said
on the page itself, because the inverse is also true — a page deleted from the
target by hand is still listed, since Constat records what it did rather than
what is there now.

**The catalogue page carries no row id, so the chain is looked up**:
`rule -> rule_version -> rule_proposal -> run -> document -> ticket`.
`Review.references_for` is the new read, and `RuleState` carries the result so
the renderer never queries. A rule that cannot be resolved — accepted before
Constat kept the link — renders **nothing** rather than a guessed page.

**`_page_link` duplicates `GitPages.page_for` rather than importing it**, and
a test asserts the two agree on four references including `../../etc/x`. The
sanitising exists so a reference from a commit message cannot become a path;
a renderer that sanitised differently would emit links resolving nowhere. The
duplication is in the renderer because `operations` must not depend on one
target implementation — the port is the boundary (D-058).

**Consequences.**

- **The index is written whenever anything is**, by `publish` and by `review`.
  An index that lags what was published is worse than none, because it is read
  as complete.
- **Links are relative**, so they resolve on the target where the pages sit
  side by side. In a terminal `constat state` now prints
  `read from [622](622.md)`, which names the reference either way.
- Like the catalogue page, the index **records no operation** — it belongs to
  no ticket, and `operation.document_id` is `NOT NULL` (D-110).

**Status.** accepted

---

## D-112 · 2026-11-21 · Where documentation is published is a workspace setting

**Closes CON-108.**

**Decision.** `constat config target <url>` records where `review` and
`publish` write. Three sources resolve it, most specific first: `--target` on
the command, the workspace setting, then the current repository's remote by
the `.wiki.git` convention. `--unset` returns to deriving it.

**Context.** The target had one source and one override, which suits a
workspace over a single repository. Constat's own live workspace spans three,
so no remote is the obvious home and `--target` had to be typed on `review`,
on `publish` and on every `--record-decisions` run. The same argument D-060
made for `reader`: a workspace has one answer and it does not change between
runs, so ask once.

**The remote stays the fallback, deliberately.** The alternative — requiring
the setting once it exists — would break the first run of every new
workspace to buy explicitness nobody asked for. A configured target widens
*where* you can publish; it does not make Constat willing to guess. An
unrecognised host still refuses, and a test asserts that holds with a setting
present.

**Unset is its own operation**, not an empty string. `""` would read as a
configured target that happens to be blank, and every later refusal would
have to disambiguate it from "nothing configured".

**Consequences.**

- Unlike `reader` and `merge_on_accept`, this setting's default is safe to
  leave unanswered, so it has no strict-by-default argument. Nothing about
  what Constat *does* changes until a command writes.
- **Setting it publishes nothing**, and a test says so. Configuration that
  wrote to a remote would be exactly the surprise D-058 exists to prevent.
- `detect_target` takes the workspace now. Every caller already held one.

**Status.** accepted

---

## D-111 · 2026-11-21 · `review` circulates a ticket, `publish` records the catalogue

**Closes CON-107. Amends D-058's "only command" phrasing**, not its substance.

**Decision.** `constat review <REF>` writes a ticket's page and refreshes the
catalogue page; `constat publish` writes the catalogue alone and takes no
reference. The decision flags — `--read-decisions`, `--record-decisions` —
move to `review`, which is the only page that carries proposals.

**Context: the loop was drawn with publishing in the wrong place.** `LOOP.md`
had *document → decide → publish*, and the author asked the obvious question
of it: if publishing happens after acceptance, the page is documentation, so
how can anyone approve on it? They were right. A ticket page carries the
**undecided queue** (`operations.py:554`), and the decisions file seeded
beside it says "the number is the rule proposal's id, shown on the document
page beside each rule". The approval path D-105 and D-106 built needs
publishing to happen **before** the decision — so the diagram made the
capability unreachable.

One verb for both moments is what hid it. `publish 622` meant *circulate this
for a verdict* before any decision and *keep this as a record* after, and
nothing in the name distinguished them.

**The command says which moment it is at, read from the queue rather than
asserted by a flag:**

```
circulated for review — 4 proposal(s) on this page await a decision
published as a record — every proposal on this page is decided
```

A flag would let the two disagree with the catalogue. Counting undecided
proposals cannot.

**`--record-decisions` now refreshes the catalogue page.** Recording accepts
rules, so the record changed; leaving it stale would put two pages on one
remote contradicting each other about what was agreed. Reported and never
raised if it fails: the decisions are recorded and durable by then, and an
error reading as "they were not" is the failure D-062's posture exists to
prevent.

**What D-058 keeps and what it loses.** Two commands now write outside the
workspace where there was one. The property worth holding was never the count
— it is that **every exit goes through one port and one scanner**, and both
commands call the same `publish/` and the same `guard_publication`. The
sentence is amended to say two commands and one gate. Nothing else writes
outside the workspace.

**`publish <REF>` is removed rather than deprecated**, on the reasoning
D-109 used for `analyse` and `snapshot`: no users, and two ways to say one
thing is worse than a rename that will never be cheaper than today.

**Consequences.**

- `LOOP.md` is four steps and a decision, with `review` before it and
  `publish` after. The spine is longer and it is no longer wrong.
- A reviewer reading the output learns whether there is anything for them to
  do, which is the question they actually have.
- The flags cannot be asked of the catalogue page at all now — `review`
  requires a reference, so the parser enforces what a runtime check used to.

**Status.** accepted

---

## D-110 · 2026-11-21 · The catalogue is published as a page of its own

**Closes CON-106.**

**Decision.** `constat publish` with no reference publishes the catalogue as
`constat state` renders it, to a single page named `the-product-as-it-stands`.
`constat publish <REF>` publishes that ticket's document **and** refreshes the
catalogue page, so publishing always leaves the catalogue current. The page
name is reserved: a ticket cannot be published over it.

**Context.** Found by attempting the next task and stopping before it.
Publishing would have put a page in front of a business reader stating that no
rules apply, while the catalogue held eight across two declared areas.

A ticket document is an **impact view** — `_render_catalogue` answers which
rules have anchors in what *this ticket changed* (D-035, D-038). A landed
ticket (615, 628) or one opened for a baseline (`baseline-app-install`)
contributes no evidence in that window, so "none of the 8 rule(s) … has an
anchor in what this ticket changed" is the honest answer. **The document was
never wrong.** The catalogue simply had no publication, and `constat state`
reached only a terminal.

**Declined: filling a baseline's document.** It would distort an impact view
into listing things nothing impacted, to avoid building the artefact that was
actually missing.

**Two page kinds, which is product rule 8 rather than duplication.** The
catalogue page is the business explanation and carries no evidence section;
the ticket page is the technical evidence view and carries no catalogue.
Conflating them is the thing that rule forbids, so `publish` with a reference
writes both rather than choosing.

**Nothing on the catalogue page can be decided, and it says so twice** — in
the page and in the command's output. It shows rules a person has already
accepted, so there is no proposal on it to approve, and it is rewritten in
full on every publish, so a verdict written there would not survive. The
approval loop (D-105, D-106) stays on ticket pages, where the proposals are.
`--read-decisions` and `--record-decisions` therefore refuse without a
reference.

**No operation is recorded for the catalogue page**, and this is a stated
narrowing rather than an oversight. `operation.document_id` is `NOT NULL` and
this page belongs to no ticket; making a publication documentless is a schema
change that buys nothing today, because the page is derived from accepted rule
versions and each already carries the decision that created it. What is lost
is the answer to "when was the catalogue page last published". `ticket show`
will not list it.

**Consequences.**

- **A refresh that fails after the ticket page is live is reported, not
  raised as a failure of the whole command.** The ticket page is published by
  then, and an error reading as "nothing was published" is the one outcome
  D-058 says publishing must never produce.
- The reserved-name refusal arrives as a refusal rather than a traceback —
  `_run_publish` now catches `InvalidInput`. The same defect shape D-104 found
  in `ticket add`, caught here before release rather than after.
- **Still untested against a real host.** Everything here ran against a bare
  repository over `file://`, as `LIMITS.md` § 8 already records for
  publishing generally. An authenticated push remains unverified.

**Status.** accepted

---

## D-109 · 2026-11-21 · `analyse` and `snapshot` are retired

**Closes CON-104. Supersedes D-016 and D-021**, and retires the command half of
D-022. The *distinction* those entries drew — a state question and a change
question need different vocabulary — is unchanged and still enforced; what goes
is the pair of commands that asked them.

**Decision.** `constat analyse` and `constat snapshot` are removed, with
everything that existed only to serve them: `constat/config.py` and
`constat/mapping.py` entirely, and nine models in `constat/models.py`
(`Proposal`, `ChangeSelection`, `StateSelection`, `SelectionKind`,
`RevisionRef`, `RepositoryRef`, `CommitRecord`, `FileChangeRecord`,
`EvidenceRecord`, `Completeness`). Fourteen top-level commands remain, from
sixteen.

**Context.** They predate the ticket workflow and were documented as not part
of it — one `README.md` paragraph, absent from `USAGE.md`, `LOOP.md` and
`demo.sh`, with no test file of their own beyond the CLI's. `snapshot --help`
described itself as "what an initial baseline is made from", and that is now
`constat baseline` (CON-89), which grounds anchors, records provenance and
declares an area where `snapshot` printed a file list.

**Why removal rather than deprecation.** The argument for keeping them was
real and was weighed: working code, removal is irreversible for anyone
depending on it, and "unused by the documented loop" is not "unused". It loses
to the state of the project — no users, and a tool whose premise is that
documentation should match the code cannot ship two commands its own
documentation disowns.

**What the deletion revealed.** The chain was bigger than the two commands.
`mapping.py` was imported by nothing else, `config.py` by nothing else, and
the nine models were reachable only through them — roughly 400 lines that no
path from the ticket workflow could reach. Retiring the commands without this
would have left the project carrying a second, dead model of what a proposal
is, beside the live one.

**Consequences.**

- `tests/test_models.py` and `tests/test_config.py` are deleted with their
  subjects, and three test classes leave `tests/test_cli.py` (19 cases).
- **`tests/test_model_contract.py` is new**, and the reason matters: the
  deleted file was the only place asserting that published models are
  immutable and refuse unknown fields. Those two properties belong to `Frozen`,
  not to the models that went, so they are now asserted against `Rule` — a
  model that is actually persisted. Deleting a file wholesale can drop
  coverage that was only incidentally housed there.
- **`summarise_state` stays.** It answers the state question for
  `operations.mainline_files`, which is how an anchor is grounded against
  mainline (D-072). The command went, the capability did not.
- A workspace or script invoking either command now gets argparse's
  `invalid choice`, which names the fourteen that remain.

**Status.** accepted

---

## D-108 · 2026-11-21 · `ticket add` refuses a reference no repository knows

**Closes CON-105.**

**Decision.** `constat ticket add <REF>` searches before it opens. A reference
no registered repository recognises is refused at exit 4, leaving no ticket
behind, exactly as `gather_evidence` already refuses it. `--even-if-absent`
opens one anyway, for work that has not started or is tracked where Constat
cannot see.

**Context.** D-063 reasoned that *at a terminal a mistyped reference should be
a question rather than a new ticket*, and that an agent may open one because it
cannot run a CLI command first. It put the guard on the agent path and left the
terminal — the place the argument was actually about — with no guard at all.
`ticket add 99998` opened a ticket at exit 0 for a reference nothing knew.

Found by running it while checking exit codes, against the live workspace
rather than a throwaway one. Tickets 99998 and 99999 are still there: the store
is append-only and there is no `ticket remove`. The defect demonstrated itself.

**Two refusals, because two different things are wrong.** A reference nothing
matched says so and names the repositories searched. A workspace with **no
repositories registered** says *that* instead — "searched 0 repository(ies)"
blames the reference for an empty registry, which is absence of evidence read
as evidence of absence, the mistake the unreadable-repository branch already
avoids. Both name the way through.

**Consequences.**

- **The CLI and the agent path now give one answer to one question.** A test
  asserts them together rather than separately, because the defect was the
  disagreement, not either behaviour alone.
- **The duplicate guard runs first**, so an existing ticket gets the same
  message whichever path the reference would have taken.
- `--even-if-absent` does not bypass the duplicate guard, and still gathers:
  opening without filling would leave an empty document saying nothing.
- Four tests in `test_cli.py` ran against a workspace with no repositories and
  now pass the flag. One had its premise changed outright — an unmatched
  reference used to open a ticket reporting `not_found`, and the distinction
  it was asserting is sharper now that it is refused.
- **Still unanswered:** whether a ticket opened by mistake should be removable
  or markable void. `rule retire` is the precedent for "it no longer applies"
  without deletion. Not ticketed, because it is a product decision.

**Status.** accepted

---

## D-107 · 2026-11-21 · A rule is addressed by citation or name, never by a number

**Closes CON-103.**

**Decision.** `rule retire` and `rule history` take `RULE` — the citation
(`R-7`) or the rule's name — where they took a row id. **A bare integer is
refused**, with a message naming both accepted forms. `rule accept` and
`rule reject` are unchanged: they address a *proposal*, which genuinely is
numbered, and the queue prints that number.

**Context.** Four commands took a small integer and two of them meant a
different object from the other two. `rule accept 1` means proposal 1;
`rule retire 1` meant rule row 1. Nothing distinguished them, `rule history R-1`
was a usage error while `rule show R-1` worked, and the number a reviewer
actually has in front of them is the citation, because that is what every
document, page and `state` output prints.

**Why this is a correctness problem and not ergonomics.** `ref` is a stored
column precisely because `R-{id}` is a trap (CON-81): a citation that depends
on rowids surviving a table rebuild is not a citation, and `rule` has been
rebuilt once already. The two coincide today only because migration 17
back-filled `ref = 'R-' || id`. The day they diverge, `rule retire 1` retires
the wrong rule — silently, finally, and with no reinstatement row, because
D-084 made retirement final on purpose. Guessing is worse than refusing
exactly where the damage is irreversible.

**An unknown rule exits 4, a bare number exits 2.** Two different failures and
they should not share a code: one says the argument was the wrong kind of
thing, the other that the catalogue does not hold it. 4 is what `rule show
R-99` and `document 99999` already return.

**Consequences.**

- `Catalogue.identify` is new — a read, resolving in the same order as `find`.
  It is on the exact-list surface test, argued for there rather than slipped
  in, because that test exists to stop a writer arriving as a convenience.
- **`rule history` of a rule that does not exist now refuses.** It used to
  print "rule 7 has no accepted versions" at exit 0 — a statement about a rule
  the catalogue has never held, which is the shape of claim product rule 1
  forbids.
- `demo.sh` and the documented examples use `R-1`. A test, not the docs, is
  what keeps them honest.
- **This is a breaking change to a published command**, taken without a
  deprecation period because the project has no users and a wrong retirement
  cannot be undone.

**Status.** accepted

---

## D-106 · 2026-11-21 · An approval committed in the documentation target is a recorded decision

**Closes CON-58** and **amends D-055 and D-048**, which put acceptance at the command line only.
This is the amendment D-089 promised, arriving with the mechanism that enforces it rather than
before it.

**Decision.** `constat publish <REF> --record-decisions` records what a reviewer wrote in the
target against the catalogue: `approved` calls the same `Review.accept` the CLI calls, `rejected`
the same `Review.reject`. Schema 23 adds four columns to `rule_proposal_decision` — `channel`,
`verification`, `source_commit`, `source_line` — and every decision ever recorded before this is
migrated to `cli` / `asserted`, which restates what those rows already meant rather than upgrading
one of them.

**What D-055 was protecting, and what it was not.** The objection was never the channel; it was
that **a model must not be able to accept** (D-089). Nothing here gives one a way: there is still no
`accept` or `reject` tool on any MCP surface, the test asserting that on the *live* tool list is
untouched, and a decision on this path exists only because a person committed a line to a
repository. An agent cannot make such a commit by calling a tool, and if it could, the act would be
a commit under its own identity rather than a tool call wearing a human's.

**The channel is now load-bearing rather than a label, and the gradient runs the other way from
what one might assume.**

| `channel` | `attribution` | `verification` | What backs the decider's name |
| --- | --- | --- | --- |
| `cli` | `stated` | `asserted` | a `--by` string nothing checks (D-061) |
| `cli` | `inferred` | `asserted` | git config on the machine that ran the command |
| `git_pages` | `commit` | `git_commit` | a commit author, attested by the repository's history |
| `git_pages` | `commit` | `signed_unverified` | the above, and a signature nobody here could check |
| `git_pages` | `commit` | `signed_commit` | git checked the signature and was satisfied |

So an approval made by someone who never opens a terminal is **better evidenced** than one made at
the command line, which is the arrangement product rule 8 needs: the business audience that owns the
decision can take it where they work. `attribution` gains `commit` and keeps meaning what it meant —
how `decided_by` was obtained — rather than becoming a second trust level beside `verification`.

**Idempotence is a constraint, not a convention.** `(rule_proposal_id, source_commit)` is unique, so
reading a target twice records once because the database refuses the second write, not because this
code remembered to look first. SQLite treats nulls as distinct, which leaves the CLI path exactly as
it was — a second CLI decision on one proposal is still allowed, because changing one's mind is
history rather than a mistake.

**A verdict rewritten in a new commit is reported, never applied.** It is a new decision by the
dedupe key, and the recording path refuses it because the proposal is already decided: a recorded
decision is append-only, and `rule retire` is how a rule stops describing the product. Quietly
writing the second verdict would rewrite the record a reviewer was shown.

**Five refusals, each reported per line.** A rule citation (`R-7` names a rule, not the proposal
that becomes a version of it), an unknown proposal id, a proposal belonging to another ticket, one
proposal decided twice in the same file, and a line git cannot attribute. A file with one bad line
and four good ones records the four — stopping at the first refusal would let a typo swallow
decisions that were perfectly readable. **Exit 8** when anything a human decided is not recorded,
including a line that could not be read at all: a decision Constat does not hold must never look
like success (D-041).

**Context.** D-089 recorded the author's intent on 2026-11-19 and deliberately changed nothing in
the code, so that CON-58 would be designed for off-CLI approval rather than around it. D-105 built
the reading half and recorded nothing. This is the half that amends the invariant, and it is
separated from the reading on purpose: `--read-decisions` still reports and records nothing, so a
reviewer can see what Constat read before anything acts on it.

**Consequences.**

- **Product rule 8's business audience can now decide.** Previously every decision required the
  command line, which meant the audience the documentation is *for* could not take one. The page
  itself now says where to write and that a tick records nothing, because a tick is attributable to
  nobody.
- **`--by` does not exist on this path and must not be added.** The name comes from the commit. A
  typed name here would attribute a reviewer's decision to whoever ran the command.
- **A tick on the page is still inert**, and that is not a gap left for later: a checkbox in a
  rendered page carries no author, so reading ticks back would record decisions nobody can be shown
  to have made.
- **Exit 8 joins the exit vocabulary** (`USAGE.md` § 8) and is a partial-failure code in the shape
  of D-062's exit 7: the work that could be done is done and durable, and what did not happen is
  named.
- **`signed_commit` is unreachable in practice from a clone**, as D-105 found, and is stored anyway
  because the day a verifying configuration exists on the reading machine, rounding it down would
  discard a real check. It is in the `CHECK` constraint rather than waiting for a schema change.

**Status.** accepted

---

## D-105 · 2026-11-21 · Decisions are read back with plain git, and a forge API is the *less* generic choice

**Refs CON-58**, the reading half. Recording what is read is the other half and is not built.

**Decision.** `GitPages.read_decisions` is implemented with nothing but `git`: clone the target,
read one file, `git blame` it for the author, and ask the commit object whether it was signed. No
forge API, no token, no per-platform backend. `constat publish <REF> --read-decisions` reports what
it found.

**This reverses how the options were first put to the author, and the correction is the entry's
point.** Three channels were offered, with "a tracker or forge comment" presented as the strongest
because a platform supplies a real identity. The author's answer — *"I do not want a solution for
me but something generic"* — exposed the error: a forge channel needs a backend and a credential per
platform, where plain git needs neither. Product rule 7's "no stored credentials" survives because
Constat is never the thing holding one, and the implementation works on github.com, a self-hosted
GitLab, a bare repository over SSH, or a directory on disk, because nothing in the path knows what a
host is. **Every test runs against a bare repository**, which is the proof.

**Identity comes from the commit, never from the text.** The template says *"do not write your
name"*: a typed name is no better than the CLI's `--by` string, which nothing checks (D-061), where
a commit author is attested by the repository's own history. `git blame` attributes each line
separately, because one file can carry decisions from several people and crediting them all to the
last committer would name the wrong reviewer.

**Three verification states, and the middle one is a finding.** A signature verifies on the
signer's machine and reads as *absent* through a clone Constat made, because `git` needs
`gpg.ssh.allowedSignersFile` or a keyring to check one — configuration that lives with the signer
and will never be on the machine reading decisions back. Presence is therefore read from the commit
object, where `gpgsig` sits regardless of trust:

| `verification` | What backs it |
| --- | --- |
| `signed_commit` | git checked the signature and was satisfied (`G`, `U`) |
| `signed_unverified` | signed, and this machine cannot check it |
| `git_commit` | unsigned; the author is attested by history alone |

Rounding the middle state to `git_commit` would discard a real signature; rounding it to
`signed_commit` would claim a check nobody performed. The raw `%G?` code is kept beside the derived
value so nothing is lost in the mapping.

**Constat seeds the decision file once and never writes it again.** Decisions live in
`decisions/<page>.md`, not on the page, because the page is a living view regenerated on every run
(D-029) — a decision written there would be destroyed. That is CON-39's problem, avoided rather than
solved: Constat owns the page, the reviewer owns the file. A test republishes a completely different
document and asserts the reviewer's decisions survive.

**One exact form, and the rest is reported.** `1: approved`, `R-7: rejected — a reason`. A
capitalised verdict is not a decision, so "Approved?" in a sentence cannot read as one. Anything
unreadable comes back with its line number and text: a reviewer who wrote `1: aproved` has made a
decision Constat does not have, and silence would leave them believing it was recorded (D-041).

**The `## Decisions` marker exists because of a bug found by running it.** A first version reported
all ten lines of the template's own instructions as unreadable, burying the two lines that mattered
under the explanation of how to write them. Prose above the marker is now never reported; anything
unreadable below it is. A reviewer who deletes the marker gets the whole file scanned — noisier, but
nothing is lost, and noisy beats silent here.

**Nothing is recorded.** D-089 intends an off-CLI approval to count as a human decision and says the
amendment to D-055 **lands with the mechanism that enforces it**. So this half reads and reports,
and the output says "Nothing here is recorded" and names `constat rule accept`. D-048 and D-055
stand unchanged, and no test of them was weakened.

**What is still unknown, and it is the important part.** `DISCOVERY.md` § 4 assumption 6 —
*"approval belongs at a command line, not where business works"* — is called there the most
load-bearing and least tested assumption in the product, and D-088 records that zero discovery
conversations have been held. A browser-editable wiki page is *plausible* for a business reviewer and
produces a real commit; whether the people who sign off would ever go there is unverified. The hedge
is that `verification` and the channel are per-decision, so if the venue turns out to be Confluence
or a tracker, one backend is wasted and the model survives.

**Consequences.**

- `NotYetReadable` stays for the CON-59 backends, which will each publish before they can read. Its
  docstring and the port's no longer say that nothing implements `read_decisions`.
- `LIMITS.md` § 6 is narrowed rather than cleared: a business reader can now *respond*, and the
  response is still not a decision until somebody records it.
- Applying a read decision is the next piece of work, and it is the one that amends D-055.

Ten mutations were run and each was killed by one intended test. Full suite 1536 tests, no
failures.

**Status.** accepted

---

## D-104 · 2026-11-21 · A requirement is supplied, never fetched — and `requirement_ref` has a producer

**Closes CON-18**, and closes one of the three gaps D-094 named: `requirement_ref` has been in the
provenance taxonomy since the beginning and written by nothing.

**Decision.** A ticket can carry the requirements a person says it answers. Schema 22: a
`requirement` table, append-only, with a label stored verbatim and an optional URI. Supplied by
`constat ticket requirement <REF> <LABEL> [--uri]`.

**Three boundaries, and they are the whole design.**

**Supplied, never fetched.** Constat does not open the artefact at the other end — no network call,
no parsing, no check that the URI resolves or that what it points at has anything to do with the
ticket. `requirement_ref` has always meant "supplied by a human or integration" (PRODUCT_SPEC
§ 7.1) and has never meant verified. Every view says which it is: the command prints *"supplied, not
verified — Constat did not open it and does not know what it says"*, and the document's section
repeats it. A reference that read as checked would be a stronger claim than anything here can
support, and it would be exactly the unsupported certainty product rule 1 prohibits.

**A person supplies it, never a model.** There is no path from a reading to this table and there
must not be. A requirement reference written by a provider would be `ai_interpretation` wearing the
label of external evidence, which would make the taxonomy itself dishonest — the same boundary D-048
draws around acceptance, applied to evidence rather than to decisions. A test asserts no MCP tool
can write one.

**It does not leave the machine.** A supplied requirement is deliberately absent from the provider
payload. A label or URI is internal by nature — a tracker host, a project code, sometimes a
customer's name — and the payload is the egress boundary D-040 and D-047 guard. Feeding requirements
to a model would plainly make a reading better; it is a separate question with a disclosure
dimension, and it is not smuggled in under a traceability ticket. A mutation that injects the labels
into the payload is killed by its own test.

**Where a reviewer sees them.** `ticket show`, and — the one that matters — the rule proposal queue,
because that is the moment "what was this supposed to do?" is actually being asked. The answer
existing on another command is not the same as a reviewer seeing it while deciding.

**The document had to change in both directions.** Moving `requirement_ref` into
`PRODUCED_PROVENANCE` means the legend now advertises it, so a document must be able to show one: a
label explained in the key and never appearing would be the same defect as the gap, reversed. It
renders in its own section, away from the observed facts, because product rule 3 asks that
requirements stay distinguishable from implementation evidence — a pointer sitting among observed
facts would read as something Constat had checked.

**Append-only, including the duplicate refusal.** A reviewer who navigated from a rule proposal to a
requirement needs it to still say what it said, and traceability that can be quietly removed is
traceability only until it is inconvenient. A wrong pointer is corrected by supplying the right one
beside it. The same label twice on one ticket refuses; the same label on two tickets is fine,
because work split across changes is the normal shape.

**Two findings from running it rather than from a test.**

1. **The duplicate refusal arrived as a traceback.** `_run_ticket` caught no `InvalidInput`, so a
   refusal that was written as a sentence reached the user as a crash report. Now caught, with a
   test.
2. **A hard-coded triple in `test_provenance.py` had become wrong in meaning.** It asserted that
   `test_evidence`, `requirement_ref` and `assumption` all appear in the legend — which stayed true
   after `requirement_ref` gained a producer, because it now appears in the *other* half. It is
   asserted against `UNPRODUCED_PROVENANCE` instead, so the next type to gain or lose a producer
   cannot leave it passing while meaning something else.

**Consequences.**

- **Two unproduced types remain**, and `LIMITS.md` § 5 is updated rather than quietly shortened:
  `test_evidence` (nothing runs tests, no ticket owns it) and `assumption` (no distinct producer).
- **Nothing is ingested, and the spec says so differently now.** § 7.1's row changes from "nothing
  is ingested" to produced-but-supplied, which is a narrower and truer claim than either extreme.
- **Sending requirements to a provider is unbuilt and deliberately unticketed.** It needs a
  disclosure decision first, and inventing a ticket for it here would pre-commit that decision.

Eight mutations were run and each was killed by one intended test, including one that leaks the
labels into the payload. Full suite 1504 tests, no failures.

**Status.** accepted

---

## D-103 · 2026-11-21 · The catalogue is read as it *stood*, at a moment derived from what was agreed

**Closes CON-87**, and declines two of the words it was written with.

**Decision.** `constat release show <NAME>` reports two things, kept apart because they are known
differently: what was **agreed** for a release — a fact — and how the catalogue **stood** — a
reconstruction, read back from the frozen versions with its basis stated alongside it.

**"In effect" is not deliverable, so it is not claimed.** The ticket asked for "the rules in effect
at a named past release". Nothing records that a release shipped: closing one is CON-86, and the
ship it would record is *asserted* rather than verified, because Constat cannot detect a partial
ship across a plural registered set. A view headed "in effect" would therefore be presenting an
agreement as a fact about the running product, which is the breach of product rule 1 this whole
design exists to avoid. `constat state` remains the only view that answers what the product does,
and it verifies against mainline (D-087). A test asserts the output never says the release shipped.

**"At a release" has no ordering to lean on, so a moment is derived instead.** D-102 stores a
release name verbatim and parses nothing, so there is no sense in which one release precedes
another — and `release.id` is declaration order, which is not release order either: a hotfix
declared last may cover work agreed first. What *is* a fact is when the versions agreed for a
release were accepted. So a release becomes **the latest acceptance among its own versions**, and
the catalogue is reconstructed at that point in time.

This is an inference, and it is reported as one. Every reconstruction prints that nothing was
snapshotted at the time, that the moment comes from when work was agreed rather than from an
ordering of names, and that it does not say the release shipped. A reader who believed they were
seeing a stored release boundary would be wrong twice over.

**A release with nothing agreed yields no moment and no reconstruction.** Falling back to "now"
would answer a different question with the confidence of this one — a release declared last week
would render every rule agreed since as though it had contained them. The output says this is the
ordinary first state of a release rather than a statement that the release contained nothing.

**Three things the reconstruction gets right**, each with a test, because a plausible query gets
each one wrong:

1. **The newest version at or before the moment**, not the newest version. Reading the live `rule`
   table would show today's substance under a past heading — the mistake CON-61 exists to prevent,
   and it would look right.
2. **A rule accepted after the moment is absent**, rather than present at version 1. A rule that did
   not exist cannot have stood.
3. **A rule retired after the moment is present, and one retired before it is absent.** Retirement
   is a dated decision (D-084), so it belongs in a point-in-time read like any other. A rule retired
   today was part of the product last month.

Each reconstructed version also names **the release it was itself agreed for**, so a rule untouched
since an earlier release is not read as part of this one. Without that, "agreed" and "stood" would
be indistinguishable in the output.

**A mutation found a hole in the test, not the code.** The first version of the empty-release test
ran against an empty catalogue, where a fallback to "now" returns nothing anyway and so is
invisible. It now declares a release with nothing agreed *while other rules exist*, which is the
case that actually matters.

**Consequences.**

- No schema change. CON-85's `release_id` and the frozen version tables from CON-61 are the data;
  this is a read.
- `CatalogueHistory` is a separate class rather than methods on `Catalogue`, which answers "what
  does the catalogue hold now". A method there answering "what did it hold then" would make every
  caller's question ambiguous at the call site.
- **CON-86 is still the gap, and this narrows what it has to do.** Closing a release now only needs
  to record an asserted ship; reading the past no longer waits on it.

Seven mutations were run; six were killed immediately and the seventh after the test gap above was
closed. Full suite 1475 tests, no failures.

**Status.** accepted

---

## D-102 · 2026-11-21 · A release is declared, names a group of versions, and decides nothing

**Closes CON-85, and discharges a debt.** The four parts below were decided on 2026-11-18 and
deliberately left unwritten until the session that implemented them, so the record and the mechanism
would arrive together. This entry is both.

**Decision, as taken on 2026-11-18.**

1. **Declared, never derived.** Constat does not read tags to find releases.
2. **Optional and nullable.** A workspace that declares none behaves exactly as it did before.
3. **The name is a free string, stored verbatim.**
4. **Several may be open at once**, spanning the registered set.

**Why not tags.** D-009 found 777 machine-generated build tags in one subject repository. A tag is
not evidence that anything was released, and a release that appeared because somebody's CI pushed
one would be a claim nobody made — in a product whose discipline is separating what is supported
from what is asserted.

**Verbatim is what survives of D-032.** That entry removed a ticket title because unverified free
text had no provenance category. A release name is different in the way that matters: a name a
person chose and Constat only repeats is a human decision, where a field Constat *parses* becomes a
claim it cannot support. So nothing is parsed — no semver, no ordering, no "latest", and
`release list` is ordered by when each was declared because sorting names would mean interpreting
them. Case-sensitivity is the accepted cost: folding `V4.2` onto `v4.2` would be a guess about
somebody else's convention, the kind D-020 refuses for an ambiguous revision.

**What this does not do, which is most of it.** Agreeing a rule version for a release does **not**
decide what the product currently does. D-087 answers that by verifying a rule's evidence commits
against mainline, which is a stronger claim than a declared release's asserted ship (D-085). If
`constat state` had been made to read releases, asserted behaviour would have replaced verified
behaviour — the opposite of the point. A test accepts two rules, one with a release and one without,
and asserts `state` treats them identically.

**Schema 21.** A `release` table with append-only triggers, and a nullable `rule_version.release_id`.
Nothing is back-filled: giving existing versions a release would assert they shipped in one nobody
declared. A release is recorded **at acceptance or never** — the version is frozen, so there is no
path that gives an accepted version a release afterwards, and back-filling one later would be the
same invention by another route.

**An undeclared name refuses the acceptance**, resolved before anything is written. A release coined
as a side effect of accepting a rule would be precisely the derived release part 1 rules out.

**Three things the implementation settled.**

- **A mutation found a real integrity hole.** Resolving the release *after* `_target_rule` left a
  rule in the catalogue with no accepted version when the name was a typo — a rule that entered
  without a decision, which is what D-048 exists to prevent. The test that was supposed to catch it
  checked the proposal's state, which is unchanged either way; it now asserts the catalogue is
  empty.
- **A column a migration adds must go last in the fresh DDL too.** `ALTER TABLE` can only append, so
  `release_id` sits after `created_at` in `schema.py` even though it reads better beside the other
  foreign keys. Otherwise a migrated workspace and a fresh one disagree on column order.
- **The "migrated matches fresh" claim is now tested.** The schema comments have asserted it since
  CON-81 and nothing checked it. `test_a_migrated_workspace_matches_a_fresh_one` compares every
  table's `PRAGMA table_info` and every index and trigger. Deliberately not the tables' SQL text:
  the fresh DDL carries its `--` comments inside `sqlite_master` and a migration's does not, so text
  could never match however it was normalised — and the text is not the structure anyway.

**Consequences.**

- **Product rule 6 is still unmet.** D-076 says this in terms: declared releases spanning the
  registered set, several open at once, are several staging sets ahead of *one* trunk. Coherent
  trunk-based development, and still not parallel production lines. Anyone reading this work as
  satisfying rule 6 would be wrong; CON-99 remains the ticket.
- **CON-86 is unbuilt and the table has no `closed_at`.** Closing a release records an *asserted*
  ship — Constat cannot detect a partial ship across a plural registered set — which needs its own
  decision rather than a column added in advance.
- CON-87 (reading the catalogue as it stood at a past release) now has the data it needs.

Nine mutations were run; seven were killed immediately and two survived until the two gaps above
were closed. Full suite 1453 tests, no failures.

**Status.** accepted

---

## D-101 · 2026-11-20 · Registration names the mainline and warns on a Git Flow shape

**Closes CON-97**, the one consequence D-076 wrote down for later.

**Decision.** `constat/git/branching.py` resolves what Constat will treat as the shipped product and
looks for the two shapes D-076 named. `repo add` prints the mainline ref for every repository, and a
warning for the ones that look like Git Flow.

**Exit 0, always.** The signal is a naming convention, and a naming convention is evidence about a
team's habits rather than a fact about their release process: a repository with a `production`
branch may be trunk-based with a deployment pointer, and one whose default is `develop` may ship
from it. So this reports what it saw, says what Constat will therefore treat as shipped, and names
the consequence — that `constat state` would otherwise present unreleased behaviour as current
behaviour — then leaves the conclusion to the person registering it.

**Silent when it looks trunk-based.** `describe_branching` returns nothing rather than a
reassurance, because a paragraph on every `repo add` is how a warning stops being read.

**Both sides of the comparison use remote-tracking refs**, which is the part that took two attempts.
Mainline is `origin/main` (D-028, D-068), so a `master` ahead of a *stale local* `main` is one fetch
behind rather than a second release line. The candidate side needed the same rule and did not have
it: a first implementation fell back to a local ref unconditionally, so a developer with an old
local `master` would have been told their project was not trunk-based — a statement about their
machine. The fallback now applies only when mainline itself is local, where local refs are all there
is and comparing them is the only honest option. A test pins each direction.

**`release` is not a signal, and nearly was.** A first draft of `RELEASE_NAMES` included `release`
and `stable`. **D-031 says in terms that work ahead of mainline may sit on `release/*`**, so that
draft warned about the supported case. The list stays at what D-076 named — `master`, `main`,
`production` — plus `prod` as the same word.

**One piece of dead code was removed rather than tested around.** The candidate loop had a
`name != default_branch` guard so a repository whose default is `main` would not warn about itself.
It can never fire: both sides resolve to the same ref and the count is zero. A mutation survived,
which is how it was found — the same shape as the `cat-file -e` branch D-087 removed. A guard that
cannot be reached reads as a protection that exists.

**Consequences.**

- `LIMITS.md` § 3 no longer says the limit is undetected. It still says the limit stands: a warning
  is disclosure, not support, and product rule 6 remains unmet until CON-99.
- `repo add` now prints a `mainline:` line for every repository, and marks it when it fell back to a
  local branch — a weaker claim than a shared ref, and one a reader should not have to infer.
- The signal is a separate read (`Registry.branching_of`) rather than a field on `add`'s return
  value, which would have changed a type every caller depends on for something only registration
  reads. `repo list` is the obvious second caller and is deliberately not one yet.
- **Repositories registered before this lands never see the warning.** Nothing re-inspects on read.
  That is accepted rather than fixed: re-warning on every command is noise, and `repo remove` then
  `repo add` is the way to see it.

Eleven mutations were run. Nine were killed by one intended test each; two survived and both were
findings rather than missing tests — the dead guard above, and a cache test that asserted
`looks_like_git_flow` where the integration signal already satisfied it, so it never read a
remote-tracking ref at all.

**Status.** accepted

---

## D-100 · 2026-11-20 · No glossary: a term's meaning lives in the rule that uses it

**Withdraws CON-84.**

**Decision.** The catalogue does not carry business term definitions, and no glossary is rendered.

**Context.** CON-84 was the smallest item of the cluster that came out of reviewing this design
against prior experience of the problem, and its own row already said to drop it if the rules read
clearly without one. Two tickets that landed first changed the question: CON-80 gave every rule
worked examples (D-077), and CON-82 gave it the exact user-visible message, stored verbatim
(D-082). A reader asking "what does *settlement window* mean here?" is served better by a rule that
states the behaviour, instantiates it twice and quotes what the user is told than by a one-line
definition elsewhere on the page.

**The argument against is structural, not economy of effort.** A glossary is a second home for a
definition, and a rule version is frozen at acceptance while a glossary entry would not be — so the
two can come to contradict each other with nothing to detect it. That is the same reasoning D-081
used to keep a citation flat and stored rather than derived, and D-082 used to store a message once
on its exact text: one fact, one home.

**Consequences.** A term genuinely used across areas with no rule defining it has nowhere to live.
That is the real cost, and it is accepted on the evidence available — which is no real catalogue
large enough to show the problem. Reopen as a new ticket, not by reviving CON-84, if one does.

**Status.** accepted

---

## D-099 · 2026-11-20 · CON-11 is satisfied by accumulation, with two Git cases named as untested

**Closes CON-11**, whose done-when was "the report remains safe and useful across realistic Git
cases."

**Decision.** Closed without a session of its own, because thirty-odd sessions of testing did the
work it described.

**What is actually covered.** 1399 tests. `tests/test_git_adapter.py` alone covers a missing path, a
path that is a file, a directory that is not a repository, a distinct message for each of those
failure modes, resolution from a subdirectory, detached HEAD, bare repositories, unborn HEAD in a
fresh repository, unknown revisions reported with the name, a revision shaped like a flag, an
ambiguous revision refused rather than guessed, and annotated versus lightweight tags. Around it:
diffs including merge commits and renames, binary files, the remote cache and its staleness, and the
integrity rules in ARCHITECTURE § 5 each with their own test. Mutation testing has been standard
throughout, which is the part that makes the count mean something.

**Two realistic cases are untested, and closing the ticket must not bury them:**

1. **Shallow clones.** Nothing creates one. `git log` and `merge-base --is-ancestor` against a
   truncated history is exactly the shape that produced the D-087 lesson — exit 128 is not an
   answer — so the behaviour is plausible rather than known.
2. **Submodules.** Never exercised. A registered repository containing one is read as whatever
   `git` reports for a gitlink, which has not been looked at.

Neither is a defect report; both are gaps in what has been run. They go in `LIMITS.md` § 8 rather
than into a new ticket, because inventing a ticket for each unexercised case is how a backlog stops
meaning anything — raise one if either turns up in real use.

**Consequences.** CON-11 cannot be reopened to mean "test more"; a specific untested case is a
specific new ticket.

**A correction to D-097, which is not rewritten.** That entry and `LIMITS.md` both said the document
assembled "fourteen" decision entries. It cited twenty-six at the time and twenty-eight now. The
living document is corrected; D-097 keeps its wording, because an entry that gets edited to stay
right is no longer a record of what was decided.

**Status.** accepted

---

## D-098 · 2026-11-20 · An area can be documented over MCP, and the prompt names the areas that exist

**Closes CON-101.** The tool D-080 left unbuilt, plus a gap that only became visible once it
existed.

**Decision.** `baseline_area_tool(area, reply, reference=None)` is the fifth MCP tool, and the
`baseline` prompt is the third prompt.

**The tool is a wrapper and nothing more.** The scope refusal, the mainline grounding, the revision
pointers and the append-only storage are all `operations.baseline_area`, unchanged — which is what
ARCHITECTURE § 2 requires of every tool here. The only thing added is a door.

D-080 chose the agent-driven shape for a baseline *because* an agent already has the repository and
can read it directly, and then left the only door at the command line. The reasoning and the surface
disagreed; this is the surface catching up, not a new capability.

`reference` defaults to `baseline-<area>`, so documenting an area in a fresh workspace needs nothing
from a person first, and the result reports `opened_reference` — because an invented reference turns
up in `ticket list`, and a reference appearing there unannounced reads as work somebody forgot
about.

**The prompt names the areas that already exist, and that is the part worth recording.**
`baseline_area` builds a payload carrying the whole catalogue, but uses it only to ground anchors and
spot duplicates — it never returns it. So an agent documenting an area could not see which areas
existed, and D-079's defence against "ads" arriving beside "advertising" depends on exactly that
sight. The ticket path gets it from `get_payload`; this path had nothing. The question that found it
was asked out loud: *will this baseline be incremental and depend on the areas in context?* Yes to
the first, no to the second, which is why the second is now fixed.

**Pending areas are named alongside declared ones**, because an area is declared by acceptance
(D-079). Listing only declared areas would tell two baselines run back to back that there are none,
and the second would coin the synonym the first had already avoided.

**What the tool does not do.** It does not declare the area. A proposal that coins one reports it in
`new_areas` and the catalogue still has no such area until somebody accepts a rule in it — otherwise
an agent could populate the structure coverage is measured against with no decision behind it. A
test asserts the catalogue is still empty after a baseline is stored.

**Consequences.** `EXPOSED_TOOLS` is five and `EXPOSED_PROMPTS` is three; both are asserted against
the live server, and `FORBIDDEN_TOOLS` is still absent from both. The count is not the policy — the
absence is. Each prompt takes exactly one argument, and `baseline` takes an *area* rather than a
reference, because a baseline has no ticket; the test that asserted "every prompt takes a reference"
was narrowed to "exactly one argument, and it is the one thing the user already knows".

Five mutations were run and each was killed by one intended test: dropping the declared-area
sentence, folding out-of-area readings into `discarded`, hard-coding `opened_reference` to true,
dropping pending areas, and failing to exclude a declared area from the pending list.

**Status.** accepted

---

## D-097 · 2026-11-20 · The demo is a script, the limits are a document, and the demo found two defects

**Closes CON-20**, the roadmap's last ticket: "a new person can run the demo and understand what
Constat does and does not do." Two halves, and D-088 raised both to near the point of the project —
a demonstration of practice that nobody else can run is a claim about rigour rather than a
demonstration of it.

**Decision.** `demo.sh` at the repository root, and `LIMITS.md` beside the README.

**The demo needs no API key and no network.** It builds a throwaway repository in a temporary
directory, points `CONSTAT_HOME` at it so a reader's own workspace is untouched, and runs the whole
loop: gather, export the payload, submit a reading by hand, decide, verify the message, show the
product before and after the work lands, take a checkpoint, revise, diff the versions, and then
**fail twice on purpose** — an ungrounded anchor and a statement that leaks code, each refused with
its reason named. A demo that needed a key would be a demo of somebody's billing relationship, and
the evidence pipeline runs with no provider by design (D-003).

**Verified from a built wheel into a clean virtual environment**, not from the development install.
CON-46 already asserts a wheel imports; this is the first time the whole loop has run from one.

**The demo found two defects in its first two runs**, which is the argument for it:

1. **Coverage conflated two situations.** An area whose only rules were agreed-but-unshipped read as
   *"Declared and undocumented: payments. An area with no rule is an intention, not
   documentation"* — said about an area that had a rule. Fixed: a third sentence names "declared,
   with every rule agreed and not yet shipped", because the work existing and not having landed is
   neither documented nor undocumented.
2. A smaller wording slip in the same section, found reading the output end to end.

Neither was reachable from a unit test, because neither is wrong in isolation — they are wrong in
sequence, which only a document read from top to bottom shows. That is now the third time in four
days that running the product found what the suite did not (D-091, D-096).

**`LIMITS.md` assembles what fourteen decision entries each say once.** Nine sections: it will not
decide, it will not write to your code, it assumes trunk-based development, what it cannot check,
what is declared and unused, what a business reader cannot do, what is deferred, **what has not been
verified**, and what the project is. Every row cites the decision that made it, so a reader who
disagrees has something to argue with rather than a tone to object to.

The section that matters most is § 8. It states in one place that the name is legally unverified
(D-086), that **zero discovery conversations have been held** while every judgement about what a
business reader needs was made without one (D-088), that the provider transport has never been
billed (D-057), and that an authenticated push has never been tried (D-062).

**Consequences.**

- **`README.md` indexes both** and offers `./demo.sh` beside the tests, describing the refusals as
  the product working rather than failing.
- **`USAGE.md` § 10 points at `LIMITS.md`** rather than duplicating it, so the short version and the
  full account cannot drift.
- **The MVP's definition of done is now met in full.** All seven acceptance criteria in
  `PRODUCT_SPEC` § 6.3 are satisfied, the last of them — provenance — at D-094 this morning.

**Status.** accepted

---

## D-096 · 2026-11-20 · The review queue is readable across the workspace, and found a forgotten decision

**Closes CON-98.** Every other query in `RuleProposals` was scoped to a ticket, so *"what is
waiting?"* required already knowing which tickets to name — which is how a review queue stops being
a queue.

**Decision.** `constat rule proposals` with no reference lists every reading in the workspace,
grouped by state and then by ticket, one line each. With a reference it keeps the detailed per-ticket
view unchanged. `--state` narrows to one of `awaiting`, `accepted`, `rejected`.

**No schema change.** The states have been stored since CON-51 and rendered per ticket since CON-52.
The data was there; the question could not be asked. Worth recording because the gap was not a
missing feature so much as a missing *read* — and three sessions of building sat on top of it.

**It found a forgotten decision on the first run.** Against the live workspace:

```
awaiting (5):
  628
    [6] a-first-launch-works — (unplaced)
  baseline-app-install
    [9] … [10] … [11] … [12] …
```

Proposal **6 has been awaiting a decision since 2026-11-15** and had been lost track of entirely —
`PROJECT_STATUS` last mentioned it on the day it was made. Nothing in the product could have
surfaced it, because asking required naming ticket 628, and nothing pointed at 628 any more. That is
the ticket earning itself in one command.

**Compact on purpose.** One line per reading, with the area and whether it came from a baseline
(CON-89) — enough to choose what to look at, and no more. The per-ticket view answers *what does
this say* with statements, examples and messages; this one answers *what is waiting*, and a page of
detail per proposal would bury the only number a reader came for.

**Awaiting is listed first and named as the only actionable state**, with `rule accept` and
`rule reject` as the only door to either (D-048). A queue that presented all three states as
equivalent would invite a reader to think a rejection needed action.

**A mistyped filter shows nothing, not everything.** Mutation-checked: falling back to the full set
when a state matches nothing fails the test written for it. Silently widening reads as an answer,
which is the failure product rule 1 exists to prevent at every scale.

**Consequences.**

- **`StoredRuleProposal.reference` is populated by every query**, not just the new one, so a caller
  never has to know which query filled it in. Three queries gained a ticket join.
- **The per-ticket view is untouched**, and a test asserts the detailed output still appears for a
  reference. The two views answer different questions and neither replaces the other.
- **Five proposals in the live workspace are awaiting a decision**, four of them from the 2026-11-19
  baseline and one from 2026-11-15.

**Status.** accepted

---

## D-095 · 2026-11-20 · Publication refuses disclosure, on that door only, and not commercial data

**Closes CON-95**, the last hole in egress. D-044 and D-047 gate credentials on every path out and
D-040 keeps identity from crossing at all — but a published page could still carry an internal
hostname, a connection string, or a sentence describing how to defeat a check.

**Decision.** `guard_publication` now refuses four classes beyond a credential: an **internal
hostname**, an **IP address**, a **connection string**, and **wording that describes a weakness**.
Same posture as the credential gate — refuse by default, override recorded as an operation, nothing
published on a refusal.

**On publication only, and this asymmetry is the decision.** The credential gate fires on every
egress because a credential is a credential wherever it goes. These are not: a provider payload is
**evidence read from the code**, and code legitimately contains hostnames, connection strings and
the word "bypass". Refusing to export a diff because the code mentions a hostname would make the
product unusable. A page is the one egress that cannot be recalled (D-058) and the one a whole
organisation reads. Mutation-checked: applying the gate to export fails two tests written for
exactly that.

**Commercial data is not covered, and that is a decision rather than an oversight.** CON-95 asked
for it. There is no generic detector, and the proof is cheap: a plausible currency-figure pattern was
written as a mutation and immediately refused

> "A transfer above 500 euros is refused."

— this project's own canonical example of a business rule, from `ai/statements.py`. A commercial
detector would refuse the sentences the catalogue exists to hold. Named customers are equally
undetectable without a customer list Constat does not have. So the gate does not cover it, and
**says so in its own output on both paths**: in the refusal message, and in the clean-pass line
after a successful publish. A silent pass would be read as proof, which is the posture D-044 set for
the credential scan's own blind spots.

**`1.2.3.4` is reported and the ambiguity is honest.** It is a valid address and a plausible version,
and nothing in the text decides which. This gate reports rather than decides, and the override
exists for exactly this case. `1.2.3` and `1.2.3.4.5` are not addresses and do not fire.

**A false negative found by a test on first writing.** The guard against version numbers was
`(?![\d.])`, which rejected `10.0.0.14.` — an address at the end of a sentence, the most likely form
in prose. It is now "not followed by another number", which keeps `1.2.3.4.5` out and lets the full
stop through.

**Consequences.**

- **`DISCLOSURE` is separate from `DETECTORS`**, because the two have different reaches and keeping
  them in one list would make the publication-only scope a comment rather than a structure.
- **`DocumentFinding` is shared** with the credential scan: the reader's question is the same —
  which line, what kind of thing — and two shapes for one answer is how two reports come to
  disagree.
- **The clean pass now says what was scanned and what was not.** Previously it said nothing at all,
  which is worse than a stated limit.
- **Product rule 7 is unchanged.** This adds a refusal; it opens nothing.

**Status.** accepted

---

## D-094 · 2026-11-20 · Provenance is labelled per part, and the three types nothing writes are named

**Closes CON-10**, the last MVP acceptance criterion with a real gap (§ 6.3 #3), and the useful half
of it turned out to be the opposite of what the ticket implied.

**Decision.** Three things:

1. **Every document carries a provenance legend**, generated from the taxonomy so it cannot drift
   from it, and placed last because it is reference rather than content.
2. **A rule's parts are labelled separately.** The statement, behaviours and examples are a reading;
   the anchors are `observed_fact` — paths somebody can look at; a message is a **quotation whose
   truth is checkable and has not been checked here** (CON-91 does that, on demand).
3. **`unknown` gets its first producer.** An unreadable repository is tagged, because "could not be
   read" and "contributed nothing" are different claims and only the second is a finding.

**Three of the seven types have no producer, and saying so is the ticket's real content.**
`ProvenanceType`'s docstring promised the opposite — "the rest exist so CON-10 extends the taxonomy
rather than inventing it" — which read as a commitment to populate all seven. It should not be kept:

| Type | Why nothing writes it |
| --- | --- |
| `test_evidence` | Nothing runs tests and no test result is read. No ticket owns this. |
| `requirement_ref` | Nothing is ingested; supplied traceability is CON-18. |
| `assumption` | Every inference is either a reading or an admission. Nothing between them has needed a third word. |

`assumption` is the interesting one. "Stated inference not backed by evidence" sounds like a real
category until you look for an instance: a rule proposal is `ai_interpretation`, an anchor resting
on mainline is still observed, a decider's name taken from git config is recorded as `inferred`
within its own field (D-061), and everything Constat cannot determine is `unknown`. The gap is not
an oversight to fill but a distinction the design does not make.

**They are kept rather than removed.** The taxonomy is the product's stated vocabulary, and a reader
should find the gap rather than a tidied enum that hides it. `PRODUCT_SPEC` § 7.1 gains a *Produced?*
column saying the same thing, and the document's legend lists all seven with the reason for each
absence — so the absence cannot be mistaken for having been checked.

**Consequences.**

- **The legend is generated, and a test asserts it covers every member** of `ProvenanceType`. A type
  added with no entry in either dictionary fails that test, which is the only thing keeping the
  legend true. Mutation-checked by deleting an entry: three tests fail.
- **The legend is unconditional**, including on an evidence-only document — the one most likely to
  be read as plain fact, and therefore the one that needs it most.
- **A message is never presented as verified by a document.** Its provenance line says what would
  check it. That is the difference between a quotation and a verified quotation, and conflating them
  would be the failure D-082 took care to avoid.
- **Acceptance criterion 3 is marked met** in `PRODUCT_SPEC` § 6.3, with what met it.
- **No schema change.** Provenance on stored records is unchanged; what changed is what the document
  says about which kind of claim each line is.

**Status.** accepted

---

## D-093 · 2026-11-20 · Cache age is stated everywhere and judged nowhere

**Closes CON-38.** D-027 put this beside bounded excerpts deliberately: **unstated staleness is the
same class of failure as unstated truncation.** It was impossible until CON-35, because there was no
cache to be stale.

**Decision.** Every repository in a document, and in `constat state`, says how current Constat's
copy of it is. A cached remote names the fetch time and its age in words; a local path says it is
read in place. **No threshold is applied and no verdict is given.**

**Why no threshold.** "Older than a week is stale" is a judgement about somebody's release cadence,
not a fact about their repository. CON-76 set the posture for mainline drift — report the count,
leave the conclusion to a person — and this is the same question one layer out. A test asserts that
a cache fetched **400 days ago** is reported as "400 days ago" and that the words *stale*, *out of
date*, *too old* and *warning* appear nowhere in the sentence. Mutation-checked by adding a verdict.

**Coarse on purpose.** "3 days ago", not a duration to the second. The reader's question is whether
it is old enough to matter, and false precision invites a confidence the number does not carry. A
future timestamp — two machines with skewed clocks — reads as "just now" rather than as a negative
age.

**Three states, not two.** Fetched at a known time; read in place with no cache; and **fetched at a
time nobody recorded**, which is reported as "how old this is cannot be said" rather than defaulting
to current. An unknown age is not a recent one, which is D-031's posture for exactly this ambiguity.
That third case cannot arise today — no path writes a cache without a fetch time — and is handled
because the column is nullable and a future path might.

**A local path says so too**, which costs one clause and stops the absence of a fetch time reading
as a missing field. In `constat state` the opposite choice was made: a local repository gets no line
at all there, because a per-repository list of "nothing to disclose" is noise rather than honesty.

**Consequences.**

- **The sentence sits beside "Measured against …"**, because both answer the same question — how far
  to trust this — one by naming the ref and the other by saying how old the copy of it is.
- **`RepositoryState.fetched_at`** carries it into the product state, which needs it most: that
  view's entire claim is to be of the revisions it names, and a picture assembled from a week-old
  cache is a picture of last week.
- **Nothing is auto-refreshed**, and the sentence says so with the command that would. Fetching on
  render would make a read command write, and make two runs of the same command describe two
  different products.
- **The payload is unchanged.** Cache age is context for a human deciding how much to trust a
  document, not for a model reading evidence.

**Status.** accepted

---

## D-092 · 2026-11-20 · A remote is cloned into the workspace, with no checkout and no credentials

**Closes CON-35**, which `PRODUCT_SPEC` § 6 has promised since 2026-11-08: "a remote is registered
by URL and cloned into a local cache; everything is then read with the same read-only Git layer."
The schema has carried `source_kind`, `cache_path` and `last_fetched_at` since CON-32 and never
populated one of them.

**Decision.** `repo add` accepts a remote URL and clones it into
`<workspace>/cache/<alias>`. `source` stays the URL — the record of where the repository came
from — and `cache_path` is where it lives. Everything downstream opens
`RegisteredRepository.local_path`, never `source`. `repo fetch` refreshes a cache and records when;
`repo remove` deletes it.

**Inside the workspace, not beside it.** One `rm -r ~/.constat` then removes everything Constat owns
and nothing it does not. A cache in a separate location would outlive the workspace that knows about
it, leaving clones nobody can account for.

**`--no-checkout`, and not `--mirror`, which was the first attempt and broke fourteen tests.** A
mirror looks obviously right: every ref, no working tree, smallest cache. But a mirror puts the
remote's branches straight into `refs/heads/*` and has **no remote-tracking namespace at all**, so
`refs/remotes/origin/HEAD` does not exist — and D-028 resolves the default branch from exactly that
ref, while D-068 resolves mainline from `origin/<branch>`. Constat's entire read-only layer is built
on that namespace. `--no-checkout` keeps it and still materialises no files, so the cache behaves
*exactly* like a local clone, which is what § 6 promised.

**This does not widen the subject-repository guarantee.** ARCHITECTURE § 6 says Constat is read-only
against every repository it reads, with one opt-in exception for publishing (D-058) and one for
`merge_on_accept` (D-062). A cache clone writes **nothing to the remote**: it is a read whose result
was kept. `constat/git/cache.py` is a third writer in `git/` and its reach is Constat's own
directory — three writers, three reaches, one file each, so the reach is legible from the layout.

**A remote is recognised by form, never by elimination.** `https://`, `git://`, `ssh://`, `file://`
and the scp-like `git@host:path`. Anything else is treated as a path, so **a mistyped path fails as
a missing path** rather than being cloned from. Mutation-checked: "anything that is not a directory
is a remote" fails three tests.

**Identity is only knowable after the clone**, because it is the root commit (D-025) — two different
URLs can be one repository, and the same URL can be typed two ways. So a duplicate is detected late
and **the clone is then discarded**. A refusal that left a directory behind would make the next
attempt fail on `clone`'s own exists-check for a reason the user never caused. Also
mutation-checked.

**No credentials, ever.** The clone uses git's own helpers, as `merge.py` does for its push. A URL
needing authentication Constat cannot supply fails as a clone failure with git's own message, and
nothing is remembered.

**Consequences.**

- **`RegisteredRepository.local_path` exists and must be used.** Six call sites in `operations.py`
  read `source` directly before this; one property is why that cannot drift back.
- **CON-38 is unblocked** — "every document states when each repository's cache was last fetched"
  was impossible with no cache. `last_fetched_at` is now populated and rendered by `repo list`,
  though not yet in the document.
- **A fetch moves the remote-tracking refs and not the cache's local branches**, which is correct:
  mainline is `origin/<branch>` (D-068), so the local branch is not the picture. The first test
  asserted the wrong ref and was corrected.
- **No automatic refresh.** Nothing fetches on its own, so a cache is as old as its last `repo
  fetch` — stated in the command's own output and the reason CON-38 matters.

**Status.** accepted

---

## D-091 · 2026-11-19 · A semicolon is punctuation; the leakage gate had come to refuse a live rule

**Narrows D-066**, found on the **first real use** of the baseline path against a real repository.

**Decision.** The semicolon is removed from `code_leakage`'s inline-code character class. Everything
else in that class — a backtick, a brace, an angle bracket, `::` — stays.

**How it was found, and why the evidence is decisive.** Documenting the install and landing pages of
a real product, a rule was discarded because one example read *"They are not there; the note under
the download buttons says they are in the app"*. The gate called a semicolon inline code. Checking
the live catalogue then produced the finding that settles it: **the accepted rule R-2 contains a
semicolon** —

> Losing an analytics beacon is acceptable; failing a request a user is waiting on is not.

— so the gate had come to refuse a rule a human had already agreed to. A gate that would reject what
the catalogue already holds is not protecting the catalogue.

**This is the failure the module's own docstring warned about.** `ai/statements.py` says it is
"deliberately forgiving in one direction... a false refusal is worse than a miss: it discards a
reading a person might have accepted, and the reader is given no way to argue". The semicolon was
the counter-example to its own stated posture, and it survived CON-74's twenty-nine tests because
every one of them was written by the same person who wrote the pattern.

**What this says about the method, which matters more than the fix.** Twenty-nine tests, a mutation
check, and a docstring stating the exact risk did not catch it; **one use against a real repository
did, in under a minute.** That is the argument for D-088's mitigation in its strongest form: a
demonstration of practice is kept honest by running on something real, not by more tests of the same
shape.

**Consequences.**

- **Raised and closed as CON-100**, with the rule it discarded re-submitted successfully afterwards.
- **Tests added both ways**: three real sentences with semicolons pass, and four other inline-code
  signals still fire — removing one character from a class must not empty it.
- **D-066 is not superseded.** Its decision — that leakage is refused mechanically and business-ness
  is the guidance's job — stands exactly as written. One pattern was wrong.
- **The other characters are left alone deliberately.** A brace or an angle bracket in business prose
  is rare, and messages are already exempt from the gate entirely (D-082), which is where
  placeholders legitimately live.

**Status.** accepted

---

## D-090 · 2026-11-19 · Parallel release lines are intended, so product rule 6 is staged not abandoned

**Amends D-076's framing, not its content.** D-076 named trunk-based development as the assumption
and recorded product rule 6 — "release streams are distinct" — as an invariant the product intends
and the code does not hold, adding that parallel production lines "wait for a pilot that asks for
it". Asked directly on 2026-11-19, the author's answer is that an environment with long-lived
release lines **is** one Constat must eventually serve.

**Decision.** Supporting parallel release lines is **intended work**, not a deferred maybe. D-076's
limit stands as today's truth and is still what `README.md` states; what changes is that it is
staged rather than permanent, and the shape of the store must stop being built further in the
direction that forecloses it.

**What it costs, named now so it is not discovered later.** A rule version would have to be in
effect on one line and not another, which the single `rule` / `rule_version` shape cannot express —
`rule` holds one current state per rule, and every renderer assumes it. Three things already lean on
one trunk per repository:

- **D-028 / D-068** — mainline is *the* default branch's remote-tracking ref, singular.
- **D-087** — shipping is verified by asking whether a commit is an ancestor of *that* ref. On two
  supported lines the honest answer becomes "in effect on 1.x, not on 2.x", which the current
  three-way answer cannot carry.
- **D-085** — a checkpoint records one version per rule, so "the agreed state" is implicitly the
  agreed state of one line.

**Consequences.** Raised as **CON-99** rather than started: it is a schema and rendering change
across the governance store, and it should follow the real use D-088 makes the next step, not
precede it. Product rule 6's note in `PRODUCT_SPEC.md` is corrected from "waits for a pilot that
asks for it" to intended. D-076 is **not** superseded — its description of what the code does today
remains accurate, and the README's stated limit stays until CON-99 lands.

**Status.** accepted

---

## D-089 · 2026-11-19 · Approval outside the command line is intended; D-055 will be amended by CON-58

**Records an intent that reverses a standing invariant**, so that CON-58 is designed for it rather
than around it.

**Decision.** An approval taken **outside the CLI** — on a published page, in a tracker — is
intended to count as a human decision. Asked directly on 2026-11-19, the author's answer is that
off-CLI approval should be possible.

**What this does and does not change now.** It changes nothing in the code today: D-048 and D-055
stand, there is still no `accept` tool on any MCP surface, and a test still asserts the live tool
list. What it changes is CON-58's design target. The amendment to D-055 **lands with the
implementation**, not here — writing an invariant out of force before the mechanism exists would
leave a window in which the record permits something nothing enforces.

**The distinction D-055 was protecting, which survives.** The objection was never the *channel*; it
was that **a model must not be able to accept**. An approval ticked by a person on a page is a human
decision that happened somewhere else; a tool call by an agent is not, whatever it is named. CON-58's
`channel` and `verification` exist to keep those apart — and a page approval is arguably *more*
verified than a CLI `--by` string, which nothing checks (D-061).

**Consequences.** CON-58 stays open and widened, now with a stated target rather than an open
question. `DISCOVERY.md` § 4 assumption 6 is answered by intent rather than by evidence, and is
worth asking about anyway: knowing where approval *should* live does not tell us where the people
who would do it actually work.

**Status.** accepted

---

## D-088 · 2026-11-19 · Constat is a demonstration of practice; the validation track is not the plan

**The most consequential decision in the log, and it reframes a week of work.** Asked directly on
2026-11-19 what Constat is for, the answer is **a demonstration of how its author works**: the
decision log, the test discipline, the mutation checks and the written reasoning are the artefact,
and the software is the medium.

**Decision.** Constat is built as a demonstration of practice, not as a product being taken to
market. `PRODUCT_SPEC.md` § 10's validation track — discovery conversations, a design partner, two
pilot commitments — is **no longer the governing plan**, and § 8's success signals (willingness to
pay, cross-repo value proven with a real feature) are not the measure.

**What I got wrong all week, stated plainly.** Every status report since 2026-11-17 ended by naming
CON-26 as the critical path and the only thing that mattered. That was the spec's framing applied
without checking whether it was still the author's, and the evidence was visible the whole time:
eighteen tickets closed and zero conversations held is not a team failing to validate, it is a
project whose purpose was something else. The right move was to ask on day one. `DISCOVERY.md`
(2026-11-19) was written in the same mistaken frame — it stands as a usable artefact and is no
longer an overdue task.

**What the measure becomes.** Whether a reader of this repository can follow *why* each thing is the
way it is, and whether what is claimed is true. That makes several things first-class that were
treated as overhead: the decision log's completeness, a refusal that explains itself, a test that
pins a property rather than asserting the code, and the honesty of what is recorded as unverified
(D-076's unmet invariant, D-086's unverified name, D-087's uncheckable rules).

**The failure mode this creates, and the mitigation.** A demonstration can drift into unfalsifiable
self-regard — prose about rigour, with nothing checking the rigour. The mitigation is the second
answer given on the same day: **Constat must actually run on a real repository.** A worked area of
a real product, documented with the machinery as it stands, is what keeps the demonstration
honest, and it is the next step rather than another feature.

**Consequences.**

- **CON-26, CON-27 and CON-28 are deferred, not withdrawn.** They are the validation track of a
  product being sold. They stay in the register, reframed, because the purpose could change again
  and because `DISCOVERY.md` is already written.
- **CON-20 rises.** "A new person can run the demo and understand what Constat does and does not do"
  is now close to the point of the whole thing, rather than a packaging chore.
- **Features are worth less than they were; legibility is worth more.** A ticket that adds a
  capability nobody will exercise is weaker than one that makes an existing claim checkable.
- **D-086 reads better in hindsight.** Dropping the trademark work was already right; under a
  demonstration it is not even a risk being accepted so much as a cost that was never owed.
- **This does not relax any product rule.** A demonstration of practice that quietly lowered its own
  standards would demonstrate the opposite of what is intended.

**Status.** accepted

---

## D-087 · 2026-11-19 · Unshipped work is a state in the view, verified against mainline

**Closes CON-96**, and closes it **without the release concept CON-85 and CON-86 were to supply.**

**Decision.** `constat state` renders a rule as current behaviour only when the commits it was
accepted on are **ancestors of the repository's mainline**. A rule whose evidence is present and not
an ancestor renders in its own section, *Agreed, not yet shipped*. A rule whose shipping cannot be
checked stays in the picture and is flagged.

**The fix is a state in the view, not a gate on the decision.** `rule accept` still has no
pending/landed guard and deliberately gets none: refusing the acceptance would stop a reviewer
deciding about work they can see, which is the normal case and the one the product is for. What was
wrong was *presenting* the result as shipped.

**Verified, not asserted — which is why this did not need releases.** CON-96 was written as
depending on CON-85/86's two-state model, where closing a declared release would put versions into
effect. D-085 already recorded the weakness of that: the ship is **asserted** by a human and
Constat cannot detect a partial ship across a plural registered set. Checking whether the evidence
commits are ancestors of mainline is a *stronger* claim, needs no schema, and needs no human to
remember to close anything. The release concept remains worth having for naming and grouping; it is
no longer what makes the current picture honest.

**Three answers, not two.** `contains_commit` returns `yes`, `no`, or `unknown`, and the third is
load-bearing: a squash-merge or force-push destroys the commit a rule points at — D-073 keeps the
subject beside the SHA for exactly this reason — and a missing object must not be read as "not
shipped". The rule may well have shipped; what is lost is the ability to check. Only exit codes 0
and 1 from `merge-base --is-ancestor` are answers, and the 128 band maps to `unknown`.

**Uncheckable rules stay in the picture and are flagged**, never moved out of it. Moving them would
assert they are *not* current behaviour, which is exactly as unsupported as the claim being fixed.
There are three causes and none of them is "not shipped": no evidence pointer at all, a pointer to a
vanished commit, or no readable repository for the alias.

**A limit this exposed, and it follows from D-031.** A rule accepted **after** its ticket landed can
never be verified: a landed ticket contributes no evidence, so no pointer is recorded and there is
nothing to check. Such a rule is reported as *shipping not checked* rather than silently trusted,
and a test asserts it. The lifecycle that verifies cleanly is the real one — accept while the work
is pending, let it land.

**Consequences.**

- **No schema change.** `git/adapter.py` gains `contains_commit`, read-only like everything else
  there; `operations.py` gains `_partition_by_shipping` and two fields on `ProductState`.
- **An all-unshipped catalogue is not an empty one**, and the view distinguishes them — the third
  such distinction after D-084's all-retired case. The sentence now counts retired and agreed
  together and says it is not an empty catalogue.
- **A dead safeguard was removed.** An explicit `cat-file -e` existence check stood in
  `contains_commit` and failed no mutation, because 128 already fell into the `unknown` band. It
  read as a safeguard and did nothing, so it went — the same treatment `area_is_declared` got under
  D-079.
- **CON-85, CON-86 and CON-87 stay open and are no longer urgent.** What they add is a *name* for a
  release and the ability to read the catalogue as it stood at one, not the correctness of the
  present picture.

**Status.** accepted

---

## D-086 · 2026-11-19 · The trademark work is dropped, and the name risk is accepted unverified

**Withdraws CON-22 and CON-23.** Both are struck from the register rather than deleted: an ID is
never reused here, including for an abandoned ticket, so a reader five months from now finds the
decision instead of a gap.

**Decision.** No trademark clearance is sought. **Constat** is used as the name with no register
search and no attorney opinion, and the risk that follows is accepted rather than mitigated.

**What is being accepted, stated plainly** so that nobody later reads this as "cleared":

- **The name may be unregistrable.** The open question was whether `CONSTAT` is *descriptive* in
  FR/EU for classes 9 and 42 — software that produces findings — and a descriptive mark cannot be
  registered. That question is now unanswered rather than answered favourably.
- **The word is already in commercial software use in French.** `e-constat auto` is the French
  insurance industry's official application (`BRAND_NAME_REVIEW.md` § 10). That was the strongest
  negative signal found, and nothing has been done about it.
- **The repository has been public throughout**, so first use is visible and dated. That cuts both
  ways and is not a defence.
- **A rename later costs more than a rename now**, and more again after a pilot: the name is in the
  package, the CLI, the schema's own prose, the published pages and the domain plan (D-075).

**Why accept it anyway.** `PRODUCT_SPEC.md` § 10 puts the attorney review before the first pilot
conversation, and the first pilot conversation is itself behind CON-26, which stands at **zero
conversations**. Paying for an opinion on a name for a product nobody outside this repository has
confirmed they want is spending in the wrong order. If discovery kills the premise, the trademark
question never needed answering; if discovery validates it, the question returns with a reason to
pay for the answer.

**Consequences.**

- **D-013 is unchanged** — the name is still Constat — and `BRAND_NAME_REVIEW.md` stays as the
  record of what was checked and what was not. It is a review, not a clearance, and now says so by
  the absence of a follow-up ticket.
- **The register keeps both IDs struck through**, with this entry named, so the withdrawal is
  traceable rather than silent.
- **Reopening is a new ticket**, not a reinstatement of these two — the same posture D-084 takes for
  a retired rule. If the name is ever to be defended, the descriptiveness question is the one to ask
  first and the cheapest to ask.
- **The validation tickets are untouched.** CON-26, CON-27 and CON-28 are commercial, not legal, and
  remain the critical path.

**Status.** accepted

---

## D-085 · 2026-11-19 · The agreed state is a checkpoint, taken explicitly and compared by version

**Closes CON-15**, the oldest open ticket in the register. It was waiting on something `constat
state` deliberately is not.

**Decision.** A **checkpoint** is a frozen record of which rules stood, at which versions, when a
person took it. `constat checkpoint take --label …` freezes it; `constat checkpoint changes` reports
what the catalogue has done since, as one of four outcomes per rule: **added**, **retired**,
**revised**, **unchanged**.

**Why a new object rather than reusing `constat state`.** D-070 made that view computed and stored
nowhere, which is exactly what keeps it always true of the revisions it names — and also what left
nothing to compare against. The two are complementary: `state` says what the product does now, a
checkpoint says what it did when a person last looked, and the difference is what a reviewer wants.

**Taken explicitly, not derived.** "The last approved state" needs a point somebody chose. Derived
from the newest acceptance it would move every time a rule was accepted, so "what is new since"
would quietly come to mean "since the previous rule" — a moving reference point, which is no
reference point at all.

**Compared by rule id and version number, never by statement text.** A rule a later version
rephrased has changed; one nobody touched has not; and only the stored version numbers tell those
apart. That is why a checkpoint records the *version* rather than the rule. Mutation-checked.

**The word.** `PRODUCT_SPEC` § 6 calls this a *baseline*, CON-14 did too, the CLI says "version 1
baselined" when freezing a rule version, and CON-89 took `constat baseline <AREA>` for documenting
an area — three senses of one word, the third of which I introduced on 2026-11-18. This object is
therefore a **checkpoint**, and "baseline" keeps its other two uses. Recorded rather than left for
somebody to trip over; renaming CON-89's command stays available if the overload proves worse than
the new noun.

**Four outcomes, kept apart**, because a reviewer's next move differs for each — and one subtlety:
a rule **added and retired since** the checkpoint is reported as *nothing*. It was never in the
state being compared against, so calling it retired would describe the product losing something it
never had in that state.

**Consequences.**

- **Schema 20:** `checkpoint` and `checkpoint_rule`, both append-only by trigger. A checkpoint that
  could be edited would make "what changed since" unanswerable, which is the whole reason to have
  one. Nothing is checkpointed by the migration: a checkpoint records that a person looked and
  agreed, and inventing one would put a decision in the record nobody made.
- **Retired rules are excluded when taking one.** A checkpoint records the product as it stood, and
  a rule a person had taken out of the picture was not part of it (D-084). A rule retired *after* a
  checkpoint is therefore a reported change, which is the behaviour wanted.
- **An empty catalogue can be checkpointed.** "We agreed it was empty" is a real starting point, and
  refusing it would make the first comparison impossible.
- **A missing checkpoint refuses rather than answering.** "Nothing has changed since a checkpoint
  that does not exist" is the confidently-wrong answer this product exists to avoid.
- **A revision reports *that* the rule changed, not *what* changed in it.** The per-detail diff is
  CON-67's, reached through `rule history`, and the output says so rather than implying it covers
  both.
- **CON-14 is now fully met.** Its criterion — "a later approval creates a new version; previous
  content remains recoverable" — held for versions since D-053; what was missing was a stored state
  to compare against, which this supplies.

**Status.** accepted

---

## D-084 · 2026-11-18 · Retirement is a human decision, final, and deletes nothing

**Closes CON-83, and answers the question D-071 left open.**

**Decision.** A rule can be **retired**: a person records that it no longer describes the product,
with a mandatory reason. The rule leaves `constat state`'s current picture and stays in the record —
its versions, citation and evidence all readable. Retirement is append-only and **final**: there is
no reinstatement, and a retired rule cannot be revised.

**A human decision, in the same sense acceptance is.** D-070 already said a rule whose anchors have
vanished is a *retirement candidate, never a retirement*; this is the other half of that sentence.
Nothing automatic retires anything — not vanished anchors, not an unreadable repository, not a
migration. A test asserts that deleting a registered repository retires nothing.

**A decision, not a deletion.** `rule` cannot be deleted at all — the trigger aborts it (D-048) —
so retirement is a state recorded *about* a rule, in its own append-only table, the shape
`rule_proposal_decision` uses for acceptance. Product rule 5 requires this: a catalogue that forgets
what it used to claim cannot be audited.

**Final, and that is a choice.** No reinstatement row exists by design. Bringing behaviour back
means accepting a new reading as a **new rule with its own citation**, which is a decision somebody
makes rather than a flag somebody clears — and it leaves both the retirement and the return in the
record. A reading that claims to revise a retired rule is therefore refused at acceptance, with the
route back named in the message.

**This is where a lapsed condition goes.** D-071 allowed a rule conditional on a business state —
"while the site is not approved by the ad network" — and left open what happens when that state
changes. The rule becomes false, nothing in the statement can say so, and editing the statement
would rewrite what a person accepted. **Retiring it with that reason is the answer**, and it is why
a reason is required rather than optional: the reason is the only record of why the product stopped
behaving this way.

**Consequences.**

- **Schema 19:** `rule_retirement`, with both append-only triggers. Nothing is retired by the
  migration — inventing a human decision is precisely what D-048 prevents.
- **`rules_matching` excludes retired rules.** A retired rule is not current behaviour, so reporting
  a change as touching it would send a reviewer back to something they had taken out of the picture.
  A path claimed only by a retired rule is therefore claimed by nothing, which `unmatched_paths`
  correctly says.
- **An all-retired catalogue is not an empty one**, and the state view distinguishes them. The first
  implementation printed "the catalogue holds no rules" after every rule had been retired, which is
  a different claim about the product and a false one.
- **The reason is rendered.** The picture says how many rules left and why, because "the product
  used to do this and deliberately stopped" is a fact a reader of business documentation needs, and
  silence would read as the rule never having existed.

**Status.** accepted

---

## D-083 · 2026-11-18 · A message is verified by its longest literal fragment, and absence is reported

**Closes CON-91.** A stored message was a *claim*: Constat held `Failed to start upload` because a
reading said so, and nothing checked it. This is the strongest verification available without
running anything — the wording is either in the code or it is not.

**Decision.** `constat message verify` searches every registered repository at its mainline for each
stored message, literally. A message found nowhere is **reported, never refused**, and a message
with no searchable text is reported as *not checkable* rather than as absent.

**Searched by its longest literal fragment, because the whole text is normally unsearchable.** Two
reasons, both ordinary rather than exceptional:

- **Placeholders.** `The following files have already been uploaded: <file names>` exists in the
  code as a format string, so the full text appears nowhere. Verified on a real repository where the
  catalogue says `<file names>` and the code says `{names}` — the fragment matched anyway, which is
  the point of cutting at the placeholder rather than demanding the whole string.
- **Line breaks.** `git grep` is line-oriented, so a needle spanning a newline matches nothing.

So the message is cut at both, and the longest remaining run is the needle. **The fragment is
reported with the result**, because a reader has to know what was checked: a match on a fragment is
evidence the wording exists, not proof the whole string does.

**A floor of twelve characters, below which nothing is checked.** `Refused` appears in every
codebase; finding it proves nothing, and reporting that as a verified message would be exactly the
confident-wrong answer this product exists to avoid. A message that is almost all placeholder is
therefore *not checkable*, and says so — a third state, kept apart from found and not-found because
collapsing it into either would assert something untrue.

**The search is `--fixed-strings`.** User-facing text is full of regular-expression syntax; a message
containing `(` must not become a search for a group, and one containing `.` must not match any
character. Mutation-checked.

**Absence is reported rather than refused** (D-064's posture). A message can be assembled from
fragments, translated, held in a resource file, or built by a formatter this cannot see. Refusing a
true message because the search was naive is the worse error, and the output says so in as many
words rather than leaving a bare NOT FOUND to read as a verdict.

**Consequences.**

- **No schema change.** `git/adapter.py` gains `search_text` — read-only, as everything else there
  is — and `operations.py` gains `literal_fragment` and `verify_messages`.
- **An unreadable repository is named in the result.** Silence about it would make a message living
  there read as absent from the product (D-070's posture).
- **`constat message list` arrives with it.** D-082 added messages and no way to see them, which
  made the catalogue's most checkable content invisible.
- **Verification is on demand, not at submission.** A message is not in the catalogue until a rule
  carrying it is accepted, so there is nothing to verify at submit time; and a check that ran on
  every submission would make the gate's cost proportional to how often a reading is re-run.
- **This does not verify statements, examples or behaviours.** Only the field whose entire value is
  being verbatim. Everything else remains a reading a human has to judge, which is the division of
  labour D-066 set.

**Status.** accepted

---

## D-082 · 2026-11-18 · A message is a verbatim quotation, stored once, exempt from the leakage gate

**Closes CON-82.** A rule could describe what the product does and never show what the product
*says*. The text a user reads was either absent or paraphrased inside a statement.

**Decision.** A message a user can see is a catalogue entry of its own: stored once, keyed on its
exact text, cited as `M-7` in D-081's scheme, and referred to by every rule that shows it. A reading
proposes the text; the entry is minted at acceptance.

**Verbatim, and therefore exempt from D-066.** This is the load-bearing decision. The code-leakage
gate refuses an identifier, a file path, an HTTP verb or a snake_case name — and real user-facing
text contains all four:

> `No ExcelMappingType was found in the workbook`
> `Could not read render.ts`
> `HTTP 503: the service is unavailable`

Applying the gate here would refuse the true text and leave a reviewer with a tidied approximation,
**which is worse than nothing because it still looks like evidence**. D-066 protects sentences
Constat writes *about* the product; a message is a sentence the product writes itself. The gate still
applies to the statement, the behaviours, the examples and the area — a test asserts a statement
naming a file is refused while a message naming one is kept, so the exemption cannot be read as the
gate weakening.

**Stored once, matched on exact text.** One message routinely belongs to several rules — the same
refusal covers a size limit and a duplicate name — and a second copy is how two wordings come to
disagree. Correcting a message therefore corrects it everywhere, which is the point and the one
piece of a version's substance that is *not* frozen against later change: `rule_version_message`
links to the entry rather than copying the text. Stated because it differs from behaviours and
examples, which are frozen per version.

A **near-match is a different message.** Treating one as the same is a judgement no gate here is
entitled to make, and it would silently rewrite what a user sees.

**Minted at acceptance, never at submission.** A reading carries text and no citation, like an
example carrying no number (D-078): minting an entry for an unaccepted reading would put something
in the catalogue no human had agreed to (D-048).

**Consequences.**

- **Schema 18:** `message`, `rule_message`, `rule_proposal_message`, `rule_version_message`. No
  back-fill, and nothing to back-fill from — mining quoted strings out of existing statements would
  be Constat inventing the evidence a reviewer is meant to check.
- **The guidance block is shared by all three reading paths** — provider, MCP and baseline — and a
  test asserts the same object reaches each. It asks for the text copied from the code, and says an
  approximation is worse than nothing.
- **CON-91 gets simpler.** "A quoted message is verified against the code" now has an obvious
  implementation: check `message.text`, rather than scraping quotations out of statements.
- **A mutation survived first, again.** Applying `code_leakage` to messages failed only one of four
  parametrised cases, because three of my example texts did not actually trip the gate. The test now
  asserts `code_leakage(text) is not None` before asserting the exemption, so a text that stops
  tripping the gate fails loudly rather than quietly weakening what it was written to pin. Two
  tickets in a row where the first mutation attempt was uninformative; the lesson is that a mutation
  which survives tells you about the test, not about the code.

**Status.** accepted

---

## D-081 · 2026-11-18 · A rule's citable identifier is flat, stored, and never reused

**Closes CON-81.** A rule could be identified two ways and neither was citable: the row id is an
implementation detail that means nothing to a business reader, and `name` is a label that may change
between versions (D-050). There was nothing to write in a comment, an email or a pull request.

**Decision.** Every rule carries `ref` — `R-14` — assigned at acceptance, stored, unique, and never
reused. It is shown wherever a rule is rendered and resolves as a lookup argument
(`constat rule show R-1`).

**Flat rather than area-prefixed.** `BR-PAY-001` reads better and encodes the area, which is
*mutable by design*: D-079 deliberately left an area as free text, and a rule may be re-grouped. An
identifier encoding a mutable fact becomes a false claim the moment that fact changes — what D-078
established about positions, applied to areas. A flat citation cannot go wrong, and the area is one
field away in every rendering.

**Stored rather than derived from the row id.** `R-{id}` would be free and is a trap: a public
citation would then depend on rowids surviving every future table rebuild, and `rule` has already
been rebuilt once (migration 4 → 5). A citation that can shift is not a citation.

**Back-filled, unlike every migration before it, and the difference is the point.** D-070, D-072,
D-077 and D-078 all refused to back-fill because they would have been inventing a claim nobody
made — an area, a ground, an example, a number standing for an identity. A citation invents nothing:
the rules exist, and naming them asserts nothing about them. Refusing here would leave a catalogue
whose rules nobody can cite, which is the defect this closes.

**Never reused holds without qualification here**, unlike D-078's details: a rule can never be
deleted (the trigger aborts it), so `rule` *is* the whole history and the greatest citation in it is
the high-water mark.

**Two mutations survived before the property was pinned.** Replacing the high-water mark with a
count of rules passed every test, including a first attempt at catching it that inserted an
*uncited* rule — which does not distinguish the two, since a NULL ref is counted by neither. The
case that does distinguish them is a **gap** in the citations, which the back-fill can produce
because it derives from row ids and row ids can have gaps. Recorded because the first two attempts
being wrong is the useful part: a mutation that survives means the test did not pin the property,
not that the property holds.

**Consequences.**

- **Schema 17**, with uniqueness as an explicit index rather than an inline constraint, so a freshly
  created workspace is structurally identical to a migrated one — `ALTER TABLE` cannot add an inline
  `UNIQUE`, and two shapes of one table is a difference waiting to surprise somebody.
- **No column on `rule_version`.** A citation names the rule, not a version of it, and never
  changes; storing it per version would duplicate an immutable fact.
- **The payload is unchanged.** `revises` still names the integer id, which is checked against the
  ids a reading was shown (D-050). The citation is a human-facing name, and a reading has no use for
  one — a statement must not contain identifiers at all (D-066).
- **`Catalogue.find` resolves a name or a citation**, name first. A citation nobody can look up is
  decoration.
- **CON-82 is unblocked:** messages as catalogue entries need the same scheme, and now have one.

**Status.** accepted

---

## D-080 · 2026-11-18 · A baseline documents an area with no evidence from Constat, under a reference

**Closes CON-89.** A new workspace had an empty catalogue and no route into it but one ticket at a
time. This is the way in.

**Decision.** `constat baseline <AREA>` stores a reading that describes an area **as it already
behaves**. Three parts:

1. **Constat supplies no evidence.** There is no delta to read, so there is no payload worth
   building — the reader has the repository and reads it directly. What Constat does is what only it
   can: ground every anchor, record which revision was described, and store the result as proposals
   nobody has accepted.
2. **It is recorded under a reference** — the ticket that occasioned it, or one supplied and opened
   for a cold start.
3. **Scope is the argument.** A reading naming another area is refused rather than re-filed.

**The agent-driven shape was chosen over three alternatives**, and the decisive trade is stated
plainly: it means a **baseline cannot be produced on the provider path**, because a provider has no
repository access. The rejected options were a human-supplied path glob (bounded and symmetric, but
requires knowing the layout and a wrong glob documents the wrong part of the product), a fifth MCP
tool serving excerpts on demand (probably the right long-run answer, and the most work), and
inferring an area's home from directory names (refused outright: that is organising by where the
code lives, the axis D-070 rejects, and a wrong guess produces a confidently wrong baseline).

**A correction to how this was first argued.** The asymmetry was initially described as violating
D-045. It does not. D-045's invariant is that a rule proposed over MCP and the same rule proposed by
a provider must **mean** the same thing, which the shared guidance enforces — `for_baseline` reuses
`WHAT_A_RULE_IS`, `EXAMPLES` and `ANCHORS` unchanged. A command being unavailable on one path is a
**capability** asymmetry, not a meaning one. The provider path refuses clearly rather than producing
nothing, which is D-059's posture.

**Why it hangs off a reference rather than an area.** The chain
`ticket -> document -> run -> rule_proposal` is `NOT NULL` at every link, and a proposal must point
at a run. Letting a run belong to an area instead would mean rebuilding nine tables — SQLite cannot
drop `NOT NULL` without a table rebuild, `run`'s children cascade on delete, and
`PRAGMA foreign_keys=OFF` is a no-op inside the transaction migrations run in. That is the riskiest
migration in the project for one nullable column. **So there is no schema change here at all.** The
cost is stated rather than hidden: a cold-start reference appears in `ticket list` without being a
unit of work, and the command says so when it opens one.

**Grounding needed nothing new** — D-072 already allows an anchor to rest on mainline — with one
exception found by a test: a baseline's payload carries no repositories, so a repository-scoped
anchor was refused as naming an alias nobody had shown the reader. The mainline map's keys *are* the
registered aliases, so that is now the second source for the alias check. It loosens only toward
repositories Constat actually has.

**Consequences.**

- **The revision is recorded as the run's evidence pointer** (D-073), in the same `run_commit` table
  a ticket's commits go in. A claim about the present that cannot name the revision it described is
  not inspectable (product rule 2), and a baseline has no commit set to point at.
- **A baseline's anchors are the weaker ground by construction**, and correctly so: nothing here is
  evidence that anything changed. The queue says *"anchored in mainline"* without the clause about a
  ticket's changes, which on a baseline would imply a deficiency.
- **The queue says a reading came from a baseline.** A reviewer's question differs — "this change
  established a rule" versus "this is how it already behaves" — even though accepting them has the
  same effect.
- **An out-of-scope reading is reported as out of scope**, never as ungrounded or malformed. The
  first implementation folded the two together and reported it twice, the second time under a label
  that was false.
- **Nothing is accepted.** A baseline documents existing behaviour, which makes it tempting to treat
  as uncontroversial; a rule still enters the catalogue only by a human decision (D-048), and a test
  holds that.
- **The MCP tool is not built.** `constat baseline` is the CLI path; an MCP tool would be a thin
  wrapper over the same operation, which ARCHITECTURE § 2 requires.

**Status.** accepted

---

## D-079 · 2026-11-18 · An area is declared by accepting a rule, and coverage is counted in areas

**Closes CON-88 and CON-90. Amends D-070**, which made an area free text with no vocabulary and
recorded the drift into "advertising / ads / monetisation" as *expected and unsolved*. This is what
solves it, and the solution is deliberately not a vocabulary.

**Decision.** The declared set of business areas is **the areas on accepted rules**, because
acceptance freezes the area onto the version (D-070) — the catalogue already is the register. A
separate `area` table holds only areas named **ahead of their first rule**, which is what
documenting a new area needs (CON-89). `Catalogue.areas` unions the two and is the single answer to
"which areas exist".

A reading proposing an area the catalogue does not have is **reported, never refused** (D-064's
posture). Coverage in `constat state` is counted in **areas**; the file count stays as a stated
technical figure rather than the headline.

**Why the register is derived.** The alternative — a table a human fills before any rule can be
filed — forces a refusal path, and a refusal at acceptance would block a person mid-decision over a
heading. Worse, it creates two sources of truth for one fact: a rule carrying an area the register
has never heard of is a contradiction the store would have to adjudicate. Deriving the set means
there is nothing to reconcile. Mutation-checked: reading only the table fails eight tests.

**Why a coined area is reported rather than refused.** A new area is often correct — products grow —
and refusing one would make Constat the authority on how somebody's business is organised, which
nothing here is entitled to be. What it must not do is let "ads" in beside "advertising" unremarked:
nothing afterwards can tell a synonym from a distinction, and merging two areas is a rename across
frozen versions. So the report names the coined area *and the areas already declared*, and the
decision stays the reviewer's — accepting the rule declares the area with it.

**Why coverage moves to areas.** Files are the wrong denominator for business documentation. A
product can be wholly described by thirty rules over a thousand files, and "970 files are claimed by
no rule" reports that as a permanent failure — a number that cannot be improved by doing the work
well. Areas are the denominator a reader has an opinion about. **The honest caveat is printed with
it:** counting declared areas flatters a catalogue that has declared two of twenty, so the view says
that parts nobody has declared are not counted at all, and that this is the larger gap.

**Consequences.**

- **Schema 16:** one `area` table, nothing migrated into it. Every area already in use is on an
  accepted rule, and copying them in would create the second source of truth this avoids.
- **`constat area list` distinguishes documented from declared** — "payouts — declared, no rules
  yet". An area with no rule is an intention, and rendering it like a documented one would overstate
  the catalogue.
- **Declaring is a write, so it is not on `Catalogue`.** That class stays read-only (D-048) with a
  test asserting its exact surface; `store/areas.py` owns the write, as `acceptance.py` owns its own.
- **No vocabulary, no CHECK, no refusal of a name** beyond the 60-character bound the parse already
  applies. A test declares an area in French to hold that open.
- **Merging two areas is deliberately not built.** It is a rename across frozen versions, which is a
  different ticket and a harder one.
- **CON-89 is unblocked**, and this was its prerequisite: an area can now be opened before it has
  rules.

**Status.** accepted

---

## D-078 · 2026-11-18 · A detail's identity is its text, recorded as a number at acceptance

**Closes CON-67**, whose open question was what identifies a detail across versions.

**Decision.** Each of a rule's details — a behaviour, an example — carries a **number** that is
durable within its rule. The number is assigned **at acceptance** by matching the detail's text: a
behaviour's `description`, an example's `situation`. A detail whose text the rule has carried before
keeps its number; a new one takes the next number the rule has **never** used. Two versions are
compared by number, never by position.

**Position cannot be identity**, which is the whole reason this ticket existed. "The second example
changed" means something different the moment an earlier one is removed: under a positional
comparison, dropping example 1 makes example 2 slide up and read as changed — a wrong claim about a
case nobody touched. D-043 already required durable identities rather than positions in text for
comment anchors; this is the same requirement arriving for details, and CON-47 will use it.

**An example's outcome is compared but is not part of its identity.** That asymmetry is the
feature: a changed outcome under an unchanged situation is the case a reviewer most needs to see, and
it is visible only because identity excludes it. Mutation-checked — folding the outcome into the key
makes a changed outcome read as one example removed and another added, and four tests fail.

**The cost, stated and printed.** A *reworded* situation is a different example: one removed, one
added, not an edit. The alternative was to let a reading name the id it is amending, which would
have made identity a model claim — unverified, like `revises`, and attachable to anything. Text
identity is checkable by reading the two versions. So the limit is accepted, and `rule history`
**prints it** whenever a diff contains both a removal and an addition, rather than leaving it in a
decision entry nobody reads at the terminal.

**The high-water mark comes from the version tables, not the live ones.** `example` and `behaviour`
are deleted and rewritten on every acceptance, so their maximum forgets every detail a rule ever
dropped — and the next acceptance would hand a retired number to something unrelated, making the
diff claim a case had been *edited* when it had been replaced. The version tables are append-only,
so their maximum is the rule's whole history. Mutation-checked: reading the live table fails exactly
the test written for it.

**Consequences.**

- **Schema 15:** `behaviour_no`, `example_no`, on both the live and the frozen detail tables.
  Nullable, **nothing back-filled** — a detail accepted earlier was never numbered, and matching it
  today would let `rule history` present this code's guess as what a reviewer saw. Such details are
  reported as `unnumbered` and are **not compared**.
- **A number is spent at acceptance, never at submission.** A reading carries no numbers: numbering
  a proposal would commit an identity to something that may be rejected.
- **Behaviours and examples number independently.** Sharing a counter would make a behaviour's
  number depend on how many examples happened to be accepted first.
- **A restored situation gets its old number back**, which is not a contradiction of "never reused":
  identity is the text, so the same situation returning *is* the same example, and giving it a fresh
  number would claim a replacement where there was a reinstatement.
- **The first version prints no diff.** It has nothing to differ from, and "4 added" there would
  read as a change when it is the rule arriving.
- **CON-81 is still blocked and still separate.** This numbers details *within* a rule; a citable
  identifier for the rule itself needs the decision on form.

**Status.** accepted

---

## D-077 · 2026-11-18 · A rule carries worked examples, and nothing checks whether they are right

**Closes CON-80.** The catalogue held statements and nothing a reader could disagree with.

**Decision.** A rule and a rule proposal both carry **examples**: ordered pairs of a `situation` and
an `outcome`, stored on the reading, frozen on the accepted version, and rendered wherever a rule is
shown. Two columns, not a per-rule table of input columns. Examples are **optional**, and what is
checked at parse time is their *shape*, never their truth.

**Why two columns.** The richer form — each rule defining its own input columns — reads better when
a person writes it once. A reading gets re-run, twice on ticket 615 already, and a per-rule column
schema comes back different each time: one rule accumulates three shapes of table, and nothing can
diff them. Two columns compose, render in every surface, and survive re-reading.

**What is checked, and what is deliberately not.**

| Checked at parse time | Not checked, ever |
| --- | --- |
| Both halves present | Whether the outcome is what the code does |
| Each half within 200 characters | Whether the cases are the *interesting* ones |
| Neither half leaks code (D-066) | Whether the examples are complete |
| The example is not the statement restated | |
| No repeated situation in one reading | |

The second column is the point. Deciding whether "a transfer of 600 against a 500 limit is refused"
is *true* is the reviewer's entire job, and a gate that guessed at it would manufacture the
certainty product rule 1 forbids. A test asserts that a plausible-but-wrong example is stored, with
a docstring saying why, so the test file cannot later be mistaken for a correctness guarantee — the
posture CON-74 set for `code_leakage`.

**A bad example rejects the whole reading.** Not itself. Dropping one example from three would store
a reading that says something the reader did not, which is the failure `parsing.py` exists to
prevent, one level down. `_examples` therefore returns a reason rather than a filtered tuple.

**The restatement check errs toward allowing.** A real example shares most of the statement's
vocabulary by construction — it is a case *of* it — so the threshold is high (85% of non-filler
words) and a near-restatement with one added clause passes. A false refusal discards a case a person
might have wanted and the reader cannot argue back. Half the new tests assert that direction.

**A revision replaces a rule's examples, and the payload now shows them.** Acceptance rewrites the
live table from the reading, so a revision that omits examples *deletes* cases a human accepted.
`KnownRule` therefore carries the accepted examples, and `REVISION` in the guidance says so. This
hazard already existed for behaviours; examples make it expensive, because they are the part a
person actually checked.

**Consequences.**

- **Schema 14:** `rule_proposal_example`, `rule_version_example`, `example`. Nothing is back-filled,
  and here that is not even a choice of principle: no reading before this could propose an example,
  and deriving one from a stored statement would be Constat inventing the evidence a reviewer is
  meant to check.
- **Absence has two meanings and the renderers claim neither** — a rule accepted before schema 14,
  and a reading that proposed none. Neither is "this rule has no cases".
- **`constat state` says when a rule has no examples**, rather than printing nothing. A rule nobody
  can check is a gap in the documentation, and the view that exists to state coverage should state
  this too.
- **One renderer**, `operations.example_table`, used by the ticket document and the product state, so
  a reviewer comparing them never reads two formats. Pipes are escaped; an unescaped one would move
  half a sentence into a column that does not exist.
- **CON-67 is next and is now worth more**: tracking which *details* changed between versions has a
  shape worth tracking, and examples are where a diff between two versions will be read.
- **CON-81 is unaffected and still blocked.** An example is addressed by position within its rule;
  giving examples their own citable identifiers waits for the rule identifier decision.

**Status.** accepted

---

## D-076 · 2026-11-18 · Constat assumes trunk-based development, and says so

**Names an assumption that was already in the code.** D-028 made mainline the reference point,
D-068 made it the remote-tracking ref, and D-031 bounded the search to what is ahead of it. None of
the three said which *branching model* those choices commit to. This one does, so that a team can
tell before adopting Constat rather than after reading a wrong answer.

**Decision.** Constat supports **trunk-based development**: exactly one mainline per repository,
and that mainline is the product as shipped. Mainline is the default branch's remote-tracking ref
(D-028, D-068). Work ahead of mainline may sit anywhere — `develop`, `release/*`, an open ticket
branch — because D-031's window is `git log --all --not <mainline>` and names no integration
branch. Git Flow, long-lived parallel release lines, environment branches and fork-based workflows
are **not supported**, and the limit is documented in `README.md` rather than detected.

**Context.** The assumption is one line of configuration away from producing a confident wrong
answer. Under Git Flow, if `refs/remotes/origin/HEAD` points at `develop`, "already landed" means
*merged to develop* and `constat state` renders unreleased behaviour as the product's current
behaviour — a direct breach of product rule 1 in a command whose entire purpose is to state the
present. If it points at `master` instead, the whole `develop` tree reads as never landed. **The
same project yields either answer depending on a repository setting**, which is why this cannot be
left implicit.

What is *not* assumed is worth recording, because it was designed for deliberately: D-031 refused
to configure an integration branch, so the staging topology above mainline is free-form; and D-030
established that rebase- and squash-heavy histories are supported, having found 3 merge commits in
Subject A's last 200 and none in Subject B's.

**Product rule 6 is aspiration, not code.** "Release streams are distinct — do not assume every
branch or release follows one linear timeline" is a stated invariant, and the implementation
assumes exactly one linear timeline per repository. That contradiction is recorded here rather
than resolved. In particular, **the release concept decided alongside this does not discharge
rule 6**: declared releases spanning the registered set, several open at once, are several staging
sets ahead of one trunk. Coherent trunk-based development, and still not parallel production
lines. Anyone reading the release work as satisfying rule 6 would be wrong.

**Consequences.**

- **`README.md` states the limit** before the getting-started section, with the four models that
  break and how each breaks. `PRODUCT_SPEC.md` § 6 carries one line of it, since it bounds the MVP.
- **Partly detectable, so partly detected — later.** CON-97 names the resolved mainline back at
  `repo add` and warns on a Git Flow shape (a default branch called `develop`; a
  `master`/`main`/`production` branch ahead of the default). A warning, never a refusal: the signal
  is a naming convention, and refusing on a convention would reject a legitimate repository that
  happens to use the word.
- **Supporting parallel production lines is a schema question, not a flag.** A rule version would
  need to be in effect on one line and not another, which the single `rule`/`rule_version` shape
  cannot express. It is therefore out of scope until a pilot asks for it, and rule 6 stays unmet
  until then.
- **Nothing in the code changes.** This records what is already true; the only edits are
  documentation and CON-97's row.

**Status.** accepted

---

## D-075 · 2026-11-15 · The site starts at `constat.padjinou.com`, and no domain is bought yet

**Amends D-014**, which chose `tryconstat.com` and treated registering it as securing the name. That
choice is not withdrawn — it remains the domain to buy when there is something to put on it — but
the *timing* changes: nothing is registered now, and the web presence starts on a subdomain of a
domain already owned.

**Decision.** The project site is hosted at **`constat.padjinou.com`**. No new domain is purchased.

**Context.** D-014 reasoned that registering was "about securing the name, not launching", and
CON-21 has been marked 🔴 *not done* since, on the grounds that the name is public while the domain
is free. A subdomain of an owned domain answers the hosting need at zero cost and immediately, and
there is nothing to deploy yet: validation is at **zero discovery conversations** (CON-26), so a
landing page has no audience to fail in front of.

**What this accepts, rather than solves.**

- **The name is not protected by this.** `tryconstat.com` stays registerable by anyone, and
  `constat.ai` is still on an aftermarket listing that can be bought or withdrawn. D-014's note that
  a listed domain can disappear applies unchanged. The bet is that the risk of losing a `try…`
  prefix is small enough to carry — and it is a bet, not a mitigation.
- **A personal subdomain reads as a personal project.** That is accurate today and becomes a
  liability at precisely the moment it stops being: a pilot conversation with a business audience
  (roadmap weeks 3–8). D-014 already observed that `try<name>.com` "reads as a product landing
  page"; `constat.padjinou.com` does not.

**Consequences.**

- **CON-21 is deferred, not closed.** Reworded from "register `tryconstat.com`" to "the site has a
  home", which this satisfies. Buying a domain returns as its own item when it has a reason.
- **The trigger to revisit is the first pilot conversation**, not a date. Before showing the product
  to someone outside, the question is whether a subdomain is the address to show them.
- **Nothing in the product depends on either name.** Publishing targets are per-repository (D-058)
  and the catalogue has no notion of a website.

**Status.** accepted.

---

## D-074 · 2026-11-15 · The copyright holder is Emmanuel Padjinou personally

**Decision.** Copyright in Constat is held by **Emmanuel Padjinou** as a natural person, as `LICENSE`
and `NOTICE` already state. It is not assigned to a company, and no contributor licence agreement is
required beyond Apache-2.0's own § 5.

**Context.** CON-25 had stood open as "decide the copyright holder" while `LICENSE:189` and
`NOTICE:2` already named him — so the ticket's own done-when was satisfied and the question it
pointed at was a different one: person or entity. Left unrecorded, that gets rediscovered every time
someone reads the backlog.

**Why personal.** There is one contributor. Apache-2.0 means any future contributor licenses their
contribution *to the holder* under § 5, so nothing is lost by the holder being a person. And a
company to assign to does not exist: choosing an entity now would mean blocking the licence on
incorporation, which is a real cost for no present benefit.

**What would change it**, stated so the question is reopened deliberately rather than by accident:

- **Incorporation.** If a company is formed to commercialise Constat, the copyright should be
  assigned to it, and that assignment is a document, not an edit to `NOTICE`.
- **An outside contributor.** Apache-2.0 § 5 covers the inbound licence, but a project taking
  substantial outside contributions and intending to relicense later needs a CLA. Relicensing is
  the trigger, not contribution itself.
- **A pilot that demands it.** An enterprise pilot may ask who owns the software. A person is a
  complete answer; it is simply a different one from a company.

**Consequences.**

- **`LICENSE` and `NOTICE` are already correct** and need no change. CON-25 closes as recorded
  rather than as implemented.
- **Nothing here clears the *name*.** Copyright and trademark are separate: `BRAND_NAME_REVIEW.md`
  § 9 tasks 1–3 (USPTO/EUIPO knockout search, attorney review, INPI/RCS check) remain outstanding
  and are CON-22 and CON-23. Deciding the copyright holder does not touch them.

**Status.** accepted.

---

## D-073 · 2026-11-15 · A rule records the evidence it was accepted on, as a pointer

**Decision.** A run writes down the commits whose evidence it read: SHA, identity-scrubbed subject,
the repository's alias, and the repository's **identity** (its root commit, D-025). An accepted rule
version resolves to them through the reading it was baselined from. The evidence itself is **not**
copied into the workspace.

**Context.** CON-79, found by re-reading 615 after it landed. The chain
`rule_version -> rule_proposal -> run -> operation` ended at a summary line reading
`pending: 1 commit(s)`. No table in the workspace held a commit SHA — not the proposal, not the
version, not the operation — and once a ticket lands it contributes no evidence (D-031), so the
document regenerates with no diffs. Both rules in the live catalogue had been accepted on evidence
the workspace could no longer produce. Product rule 2 requires an important claim to point at a
source commit; it was failing for every rule as soon as its ticket shipped.

**A pointer rather than a copy.** Storing the redacted payload was the alternative and was rejected:
a copy in the governance store becomes a second source of truth that can disagree with git — the
failure D-002 avoids by shelling out to git rather than reimplementing it — and it grows without
bound, every gather on every ticket with diff excerpts, forever.

**The cost of that choice is a dangling SHA**, and it is accepted with its mitigation. A squash-merge
or a force-push destroys the commit a rule points at. The subject is therefore stored beside the
SHA, so a broken pointer still says *what* it pointed at and the gap is visible rather than blank.

**Consequences.**

- **Stored against the run, not copied onto each reading.** Every reading of one run read the same
  evidence, and `run_commit` is itself append-only history: a reference to an immutable row is as
  durable as a duplicate of it and does not create two places for one fact.
- **The subject is scrubbed even though it never leaves the machine.** Identity in a store is a
  disclosure waiting to happen (`ai/redaction.py`), a subject can carry an address, and over-masking
  a pointer costs nothing because the SHA is what resolves it.
- **Nothing is back-filled, and here that is not only principle.** The evidence those earlier runs
  read is *gone*. There is nothing to recover, and inventing a SHA would be the worst possible lie
  to tell in a governance record. Rules accepted before schema 13 report "evidence: not recorded".
- **A run that read nothing records nothing, and says so.** The review queue prints "read from no
  commits — this run gathered none", which is exactly the state D-072 made possible: a rule can now
  be proposed for a landed ticket, and a reviewer must be able to see that its run had no evidence
  behind it.
- **`operation.payload` is untouched.** It looked like dead weight and is not: the scan-override
  path writes it to keep a credential-scan override auditable. Dropping it was proposed and
  withdrawn after reading the code.

**Status.** accepted.

---

## D-072 · 2026-11-15 · An anchor may be grounded in mainline, and which ground is recorded

**Decision.** An anchor is grounded if it names a path in the ticket's evidence **or** a path that
exists in the product's mainline. Which of the two supports it is recorded on the anchor, on the
rule and on the frozen version (`grounded_in`: `evidence` | `mainline`). The evidence is tried
first, because it is the stronger claim. An anchor matching neither is still refused. Mainline's
file list is **not** part of the payload: it is grounding data for the parse, not context for the
model.

**Context.** CON-71, reopened by CON-78 rather than answered by it. Grounding looked only at a
ticket's delta, and that produced two failures, both found by running the loop:

- On 615 a real rule went unproposed. The evidence *described* it — the install pages deliberately
  carry no advertising — but their home, `src/pages/`, was not in that commit's diff, so the only
  groundable anchor would have been a false claim about where the rule lives.
- On 628, after the ticket landed, **no** rule could be proposed at all. A landed ticket contributes
  no evidence (D-031), so there were no paths to anchor to. The product could document a ticket only
  in the window between merge and release.

**D-049 is not relaxed.** The reason anchors are checked at all is that a model will otherwise
invent a path, and an invented path is invented against either ground. What widens is the set of
*verifiable* paths, not the willingness to accept an unverifiable one.

**Why the two grounds stay apart.** "The evidence shows this changed" and "this file exists in the
product" are different claims, and product rule 3 requires the provenance types to stay
distinguishable. An anchor grounded only in mainline means **this ticket is not the evidence that
the rule's home changed** — true and weaker, and a reviewer deciding has to see it. The review queue
says so in as many words.

**Consequences.**

- **Nothing extra is sent to a provider.** The live workspace holds 922 files across three
  repositories; shipping that on every gather would cost real money to say what one sentence of
  guidance says. The reader is told the rule and names such a path only when the evidence tells it
  the path exists.
- **`parse` defaults to the old behaviour.** With no mainline supplied it grounds exactly as before,
  so a caller that cannot supply it is not silently weakened.
- **The provider protocol gained an optional argument.** `interpret(payload, mainline=None)` —
  defaulted, so an implementation that does not parse anchors is unaffected.
- **Nullable, no back-fill.** An anchor recorded before this was grounded in the evidence by
  construction, that being the only ground, but writing `evidence` into it now would assert
  something nobody recorded. NULL reads as "not recorded".
- **A mainline-grounded anchor can go stale in a new way.** It names a file the ticket never touched,
  so nothing in that ticket's evidence will ever confirm it again. CON-78's retirement flagging is
  what catches it later.

**Status.** accepted.

---

## D-071 · 2026-11-15 · A rule may be conditional, and the condition is in the statement

**Decision.** A rule may be conditional on a business state that will change. The condition belongs
**in the statement**, where a business reader meets it, not in a field beside it. A rule may not be
conditional on a technical state: "while the site is not approved by the ad network" is a business
condition; "while the cache is cold" is not.

**Context.** CON-72, raised by the first real reading. Rule 1 in the catalogue reads "…while the
site is not approved by the ad network", and nothing told the reader whether that was allowed. It
was written in because the evidence supported it, and a reviewer then had to decide both the rule
and whether the rule was the right *shape* — a question that belongs in the guidance, answered once,
rather than in every reading.

**Why in the statement.** A contingent rule read as unconditional is a false statement about the
product. Holding the condition in a separate field means a business reader can be shown the rule
without the thing that limits it, which is the kind of confident under-report product rule 1 exists
to prevent. One sentence, complete on its own.

**Consequences.**

- **Rule 1 stands as accepted.** No superseding version is needed, and the catalogue is unchanged
  by this decision.
- **It constrains what a *statement* may contain, not what a rule may be.** D-066 still refuses a
  statement that leaks code, and a technical condition is refused for the same reason — it is not
  something a business reader can evaluate.
- **A lapsed condition is not yet expressible.** When the site *is* approved, rule 1 becomes false
  and the only mechanism is a superseding version, which says "the rule changed" rather than "the
  condition lapsed". Left open deliberately: the right answer probably lives with retirement
  (D-070's flagging), and inventing a second mechanism before that is understood would be guessing.

**Status.** accepted.

---

## D-070 · 2026-11-15 · The catalogue is the business documentation, read as a current picture

**Decision.** Four answers, taken together because they describe one thing.

1. **The accepted rules *are* the business documentation.** Constat renders them; there is no second
   editable artifact and nothing to approve twice. Approving a rule is approving the documentation.
2. **The picture is product-level.** One view across every registered repository, each pinned at its
   own mainline revision, with a per-repository filter rather than a per-repository primary form.
3. **A rule never leaves the picture automatically.** When its anchored paths no longer exist in
   mainline it is *flagged* as a retirement candidate. A person decides, as with everything else
   that changes the catalogue (D-048).
4. **A reading proposes the business area a rule belongs to.** The catalogue has structure rather
   than being a flat list, and the area is a claim a human accepts with the rule.

**Context.** Accepting a ticket's rules should expand the scope of the product's documentation, not
just record that one ticket. Nothing in the product did that. Three things were called "baseline"
and none was the state of the product: `rule accept` baselines a *rule version*, which has no
repository and no revision column; `document_version` is per ticket; and `constat snapshot` prints
a description of a revision and stores nothing — its own help says it is what a baseline is "made
from". So `rule list` returned every rule ever accepted with nothing tying it to `main`, and "what
applies now" was unanswerable. PRODUCT_SPEC § 6 has promised this since the first version.

**It also reframes CON-71.** That ticket asked what grounding means when a rule is attested by
evidence it is not anchored to — a real rule went unproposed on 615 because its home, `src/pages/`,
was not in the commit's diff. The cause is that evidence is only ever a *ticket delta*. Against the
state of mainline the rule is groundable, so the question may dissolve rather than need an answer.

**Consequences.**

- **Computed, not stored.** The picture is derived on demand, so nothing is frozen and nothing can
  drift from it. **CON-15** — compare against the last approved baseline — therefore stays open and
  still needs a stored baseline; drift cannot be measured against a view that is recomputed. Reading
  the rendered picture first is the cheaper way to learn what is worth freezing.
- **An area is a business statement.** D-066 applies to it unchanged: "advertising" is an area,
  `DeviceProvisioningService` is a package. Same gate, no new machinery.
- **The area is separately rejectable.** A sound rule in the wrong area must be answerable without
  rejecting the rule, because it is a distinct claim.
- **Taxonomy drift is expected and unsolved.** Successive readings will offer "advertising", then
  "ads", then "monetisation". The payload already shows the catalogue, so the guidance requires
  reusing an existing area where one fits, but nothing enforces it and a human will have to correct
  it for a while. Stated now rather than discovered later.
- **No retire decision yet.** Flagging only. If the flag proves to be ignored noise, that is the
  evidence for adding one — not an assumption to build on first.

**Status.** accepted.

---

## D-069 · 2026-11-15 · Constat's own commits are not evidence, and the exclusion is stated

**Decision.** A commit Constat made is left out of a ticket's evidence. It is identified by a
`Constat-Landed: <reference>` trailer Constat writes and git parses — never by its subject. The
excluded SHAs are kept and the document names them. A reference known *only* to a commit Constat
wrote does not make a ticket `pending`: the tool is not its own witness.

**Context.** Re-reading 628 after `merge_on_accept` landed its branch returned two commits — the
team's fix and Constat's merge — so 14 changed files were reported for 7 real ones, and a commit
Constat authored was presented as implementation evidence. Product rule 3 requires the provenance
types to stay distinguishable, and "a commit Constat wrote" is not the team's work by any reading.

**Why a trailer rather than the subject.** `MERGE_SUBJECT` is text anyone could write, so matching
it would silently drop a human merge worded the same way. Under-reporting evidence is the worse
failure of the two — an over-reported commit is visible and arguable, a dropped one is not — and a
trailer is a token Constat controls, with a defined syntax that git parses through
`%(trailers:key=…)`. A commit that merely mentions the word in prose is not marked by it, which a
grep could not promise.

**Why the exclusion is stated.** Every other omission in this product says so: a truncated diff
names what it dropped, a repository that contributed nothing is still listed, a reference matching
nothing is distinguished from a ticket with no rules. Evidence that quietly disagrees with
`git log` would be the one place Constat asked to be trusted rather than checked.

**Consequences.**

- **Not retroactive, and that is the cost of refusing the heuristic.** Merges Constat made before
  this landed carry no trailer and stay in their ticket's evidence — `9eda7b44` in `237feed` is one,
  and ticket 628 will over-count it permanently. Excluding it would mean matching its subject, which
  is the thing this decision rejects. One historical commit in one ticket is the price.
- **The same filter applies to the landed lookup**, not only the pending one. 628's over-count was
  in the landed path, which is where a merge naturally sits.
- **Left open:** whether a merge commit should contribute evidence *at all*. A human merging the
  same branch through a forge double-counts identically and carries no trailer to filter on. The
  narrow fix is deliberate; the general question needs evidence from a real human merge before it is
  answered.

**Status.** accepted.

---

## D-068 · 2026-11-15 · Mainline is the shared ref, and drift from it is disclosed

**Decision.** A ticket's work is measured against `<remote>/<default-branch>` — the ref everyone
pulls — not against the local branch of whichever clone is registered. Where no remote-tracking ref
exists the local branch is used and the document says the picture is only as current as that clone.
Drift is counted in both directions and disclosed: commits the shared ref has that the clone lacks,
and commits the clone has that were never pushed. After Constat's own push it refreshes that one
remote-tracking ref in the registered repository. It never runs `git pull` anywhere.

**Context.** CON-69 let `rule accept` land a ticket's branch, and CON-76 is the half that was
missing. The merge is made in a throwaway clone and pushed, so the repository someone actually works
in never learns of it: `237feed`'s local `main` sat two commits behind `origin/main` immediately
after landing 628. Measured against the local branch, a ticket that had shipped kept reading
`pending` — D-031's status misreporting the one thing it exists to say. The drift is cumulative and
self-inflicted: one merge per landed ticket, and nothing in Constat fetched.

**Why not a pull.** Pulling writes to a working tree that may hold uncommitted work, sit on another
branch, or be mid-rebase. That is the reason CON-69 merges in a clone, and it does not stop being
the reason here. The refresh updates one ref under `.git` and touches nothing else.

**What this changes in meaning.** "Landed" now means *in the mainline the team shares*, not *in this
clone's branch*. Work committed to a local `main` and never pushed therefore reads as not yet
landed, which is true and surprising — two existing tests asserted the old reading and were
corrected. The surprise is answered by disclosure rather than by softening the rule: the document
states how many local commits are not on the shared ref and that work in them reads as unlanded.

**Consequences.**

- **`resolve_mainline` resolves, never assumes.** It verifies the remote-tracking ref exists and
  falls back explicitly, in the posture `resolve_default_branch` set for D-028. A local-only
  repository is valid and is reported as such, not presented as mainline.
- **The ref is carried on the finding, not re-derived at render time.** A document must report the
  ref the comparison actually used, including the status line: "already in `origin/main`" rather
  than "already in `main`", so a reader checking the claim looks at the right ref.
- **Disclosure is a signal, not boilerplate.** A clone in step with its remote says nothing beyond
  naming the ref. Only real drift prints.
- **A failed refresh is not a failed landing.** The merge is on the remote either way;
  `MergeResult.refreshed` is False and the detail says the ticket will read as unlanded here until
  something fetches. `None` means nothing landed, so there was nothing to catch up with — "not
  applicable" and "tried and failed" are different states.
- **Staleness no write can fix stays CON-38's job.** A repository someone else pushed to is stale
  the moment they push, and only saying how old the picture is addresses that.

**Status.** accepted.

---

## D-067 · 2026-11-14 · A repair states its rule rather than naming one

**Decision.** A reading whose `relation` is `repairs` must not carry `revises`. It states the rule
it repairs, in full, and is refused if it names a catalogue id instead. `revises` keeps its one
meaning: the rule's statement is changing.

**Context.** CON-73 implemented D-065 and ran into a question D-065 did not settle. A repair of a
rule *already in the catalogue* has nowhere sensible to land: accepting it would baseline a second
version with an identical statement, which makes `rule history` a log of conformance events wearing
the shape of rule versions. Those are different things, and D-029's split exists so that a version
means "the rule said this".

**Why narrow rather than solve.** The valuable case D-065 names is the rule nobody wrote down —
"your catalogue is missing this, and production was breaking it" — and that case needs no id,
because there is nothing to point at. Supporting the other case properly means a conformance record
of its own, against the rule, which is a bigger design than this ticket. Refusing it keeps the
mechanism honest and the question open, rather than answering it by accident with a duplicate
version.

**Consequences.**

- **A repair of a known rule is still reportable, through the existing path.** The reading states
  the rule; CON-70's anchor overlap then warns that it matches rule N, and the reviewer collapses
  the two. Less direct than an id, and it loses nothing a person cannot see.
- **The refusal is explicit, not a silent drop.** A reading that sends both halves is told which to
  remove. Discarding one half would store a claim the reader did not make.
- **What is deferred is named.** A conformance record against an accepted rule — "the code was
  found violating this on date D, and repaired" — is the thing to build if the narrow form proves
  too narrow.

**Status.** accepted.

---

## D-066 · 2026-11-14 · A rule statement is purely business, always

**Decision.** A rule's statement and its behaviours contain nothing technical: no class, method or
field name, no file, no endpoint or status code, no table, index or column, no framework, database
or library, and no condition only a developer could evaluate. The test is one question — *would
someone in the business have an opinion on this sentence, read aloud?* — and it is stated that way
in `WHAT_A_RULE_IS` rather than as a list of prohibitions.

**Context.** Ticket 628 was read through the MCP loop and produced three proposals. Two should not
have existed: one was an allocation-set leak described as a rule, and one carried the cause of a
concurrency bug inside its sentence. The catalogue is meant to be readable by the business audience
product rule 8 names, and a catalogue of repaired mechanisms is not that.

**What is enforced, and what is not.** Leakage is refused **mechanically** — `constat/ai/statements.py`
matches an identifier, a qualified name, a path, a snake_case token, an annotation, a call, an HTTP
verb, inline code — and the refusal names the offending token so the reading knows what to remove.
Whether a sentence is *business-oriented* is a judgement, and guessing at judgements is what this
product refuses to do everywhere else. The sentence that caused this decision contains no code
token and passes every check; the guidance and the reviewer are what stop it. That division is
stated out loud, in the module and in its tests, so nobody later mistakes the check for a quality
guarantee.

**Consequences.**

- **The detector errs toward allowing.** A false refusal discards a reading a person might have
  accepted, and the reader cannot argue. So every pattern needs two signals or an unambiguous one:
  `AdSense`, `GitHub` and `iPhone` carry one internal capital and pass; `findOrCreateDevice` and
  `PostgreSQL` carry two and do not. A status code is matched only through the word HTTP, because a
  bare three-digit number is money far more often — "a transfer above 500 euros is refused" is the
  canonical business rule, not a leak.
- **Behaviours are tested too.** A clean statement with behaviours naming classes is still a
  technical record of a rule.
- **A bug fix usually establishes no rule.** The guidance now says so: a fix restores conformance
  to a rule that was already true, and often never written down. Until D-065 is built, the correct
  output for a pure repair is no rules at all.
- **An existing rule is unaffected.** The catalogue is append-only (D-048) and this gate runs at
  parse time, so nothing already accepted is re-judged. Rule 1 passes the check anyway.

**Status.** accepted.

---

## D-065 · 2026-11-14 · Evidence can repair a rule, and the repair reaches the review queue

**Decision.** A reading may report that evidence **repairs a violation** of a rule that was already
true, rather than establishing a new one. It reaches the review queue as the rule it repairs —
including a rule nobody had written down — marked as repaired. Acceptance stays the only way a rule
enters the catalogue (D-048). The repair claim is provenance *about the code* and is carried
alongside the rule, never inside its statement, because product rule 3 requires implementation
evidence to stay distinguishable from the rule it supports.

**Context.** A proposal could stand in only two relations to the catalogue: it establishes a rule,
or it revises one. A bug fix is neither. Ticket 628 fixed a first-launch failure affecting ~3% of
new installs; the product always intended a first launch to work, so there was no new business
knowledge in the commit — only new knowledge about whether the code honoured knowledge already
held. With no way to say that, the reading invented rules out of the repair.

**Why the queue rather than a document note.** A repair that proposed nothing would be an assertion
Constat made with no human decision behind it, which is what D-048 exists to prevent. Routing it
through the queue keeps one mechanism and one door. The cost is that a rule version carries a claim
about code fidelity, which is why the claim sits beside the statement rather than in it.

**Consequences.**

- **The valuable case is the unwritten rule.** "Your catalogue is missing a rule, and production was
  breaking it" is a stronger claim than any new-rule proposal, and today the violation half is
  discarded.
- **Not yet built.** CON-73 carries it: a relation on the proposal, a schema 10 migration, guidance
  naming the three relations, and a document rendering that distinguishes a repair from a new rule.
- **Until then, a repair returns no rules.** D-066's guidance says so explicitly, and that interim
  answer is correct rather than a stopgap: no rules is better than a manufactured one.

**Status.** accepted.

---

## D-064 · 2026-11-14 · A duplicate rule proposal is reported, never refused

**Decision.** When a submitted reading overlaps a rule proposal nobody has decided yet, both are
stored and the overlap is **reported** — to the reviewer as a warning, and to the next reader as the
ticket's queue inside the payload. Nothing is discarded, merged or deduplicated. `revises` stays
what it was: a claim about a *catalogue rule*, never about a pending proposal, because a proposal is
not yet a rule and has no version to append to.

**Context.** CON-70, found by running ticket 615 through the MCP loop on 2026-11-14. Two
independent readings of one commit produced near-identical proposals and `submit_rules` reported
`possible_duplicates: {}`, because `candidates_for` queries the `anchor` table — accepted rules
only — and the payload showed `catalogue` but never the queue. Every re-run of a ticket cost the
reviewer another decision for a rule they had already read.

**Why reporting rather than refusing.** Convergence is evidence. Those two proposals agreeing is
what validated `guidance.py` in the first place: two readings reaching the same business sentence
from the same commit is the strongest signal available that the guidance constrains the output
rather than the model's instincts carrying it. A product that discarded the second would have
destroyed its own validation. Deduplication is also a judgement about meaning — the thing this
product never makes on a person's behalf (D-050 for anchors, product rule 4 for acceptance).

**Consequences.**

- **Two separate reports, never merged.** `candidates` holds catalogue rule ids, `pending_candidates`
  holds rule proposal ids, and both are plain integers. A reviewer told "overlaps 1" cannot act
  without knowing which table indexes it: one invites a revision, the other asks for two proposals
  to be collapsed. The MCP tool keeps them as `possible_duplicates` and
  `possible_duplicate_proposals` for the same reason.
- **The queue reaches the reader as `pending`, beside `catalogue`.** Scoped to the ticket: a
  duplicate only matters against the evidence being read now, and the whole workspace's queue would
  bury the one entry that matters. `PendingProposal.proposal_id` is deliberately not named
  `rule_id`, so a reading cannot mistake it for something to put in `revises`.
- **Decided proposals are not reported.** An accepted one became a rule and `candidates_for` finds
  it there; a rejected one was found inconclusive, and another reading of the same evidence is
  exactly what D-036 expects to follow.
- **Collapsing a duplicate is `rule reject`.** Which is correct under D-036 rather than a
  workaround: a duplicate reading is inconclusive, not wrong.

**Status.** accepted.

---

## D-063 · 2026-11-14 · Opening a ticket is not a governance act, and `gather_evidence` may do it

**Decision.** `gather_evidence` opens a ticket for a reference the workspace does not know, **when
the registered repositories recognise that reference**. A reference matching no commits anywhere is
refused with `ReferenceMatchedNothing` and no ticket is created. The MCP tool passes
`open_if_absent=True`; the library default is `False`, so the CLI keeps its refusal.

**Context.** The agent's own workflow failed at its first step. `gather_evidence` raised
`no ticket '622'` unless a person had already run `constat ticket add 622` at the command line — a
prerequisite nothing in the MCP interface mentioned, on the path the product recommends (D-045,
D-060). CON-64 was found by trying to use it, not by reading the code.

**Why this is compatible with D-055.** The load-bearing argument is not that a ticket carries no
authority, though it does not: it is that **the tool list does not grow**. `EXPOSED_TOOLS` is the
same four it was, acceptance is as absent as ever, and what changed is that an existing tool no
longer has an unstated precondition. D-055's list is deliberately short and every addition to it
has to be argued; this is not an addition. `ticket add` already gathered immediately, so no
capability exists here that the agent did not already have one command later.

**Consequences.**

- **The search has to run before the ticket is opened**, which is why the guard moved out of
  `collect` behind `require_ticket`. The search was always read-only; the guard was about who may
  act on the result, not about safety.
- **`LANDED` counts as recognition.** It contributes no evidence and is still a match (D-031) —
  work found in mainline is work, and a ticket for it is about something real.
- **A repository that could not be read is not evidence of absence.** It reports `NOT_FOUND` with an
  `error` set, indistinguishable by status from a genuine miss. A reference seen by nothing and
  unreadable somewhere is therefore refused with the unreadable repositories *named*, and the
  message says explicitly that this is not a claim the reference is absent from them. Product rule 1
  applied to a refusal rather than to a report.
- **The refusal it replaces had to survive, in a narrower form.** Opening a ticket for a typo would
  be worse than failing: `ticket add` refuses a duplicate, so the empty ticket could never be
  opened again. `ReferenceMatchedNothing` subclasses `NotRegistered` so the exit code and every
  existing handler are unchanged.
- **Only the gathering step may do this.** `get_payload` and `list_rule_proposals` still refuse an
  unknown ticket, and `constat document <REF>` still refuses at the CLI. A person who mistypes a
  reference should be told, not handed a new ticket.
- **Who opened a ticket is deliberately not recorded.** That would need a column on `ticket` and a
  schema 10 migration, and by the argument above a ticket's origin is not a governance fact. If a
  later ticket wants it, it is a migration and not a redesign.

**Status.** accepted

---

## D-062 · 2026-11-14 · Accepting a rule proposal may land the ticket's branch

**Decision.** A workspace setting, `merge_on_accept`, decides whether `rule accept` also merges the
ticket's branch into each registered repository's default branch and pushes it. Default `off`. When
on, the merge is made in a **temporary clone of the remote** and lands by pushing; the registered
repository is never written to. Every ambiguity refuses: a conflict, two branches naming the
ticket, a branch absent from the remote, no remote, no git identity. A refused merge exits 7 and
**never unwinds the acceptance**.

**Context.** Until now acceptance wrote to the workspace and nothing else, and `publish` was the
only command that wrote outside it (D-058). This is the second such command and the more
consequential one: a push to mainline is seen immediately by everyone who pulls, and no later
Constat command can take it back. It was asked for directly, after the alternatives — accept then
publish, or opening a merge request instead — were put and declined.

**On the number.** This entry takes `D-062`, which CON-64 reserved when it renumbered itself to
`D-063` rather than claim a number another session was already citing. The log is now contiguous
again.

**What this amends.** Product rule 7 (security by design: read-only, least privilege) held for
every path into a subject repository. It no longer holds for this one, and the amendment is stated
here rather than left for a reader to infer from the code. Rules 1–6 and 8 are untouched, and
product rule 4 is the reason the setting exists at all: generated content is a proposal, so the act
that promotes it must be one a person chose, including its side effects.

**Consequences.**

- **Off by default, and an existing workspace is inert.** Silence is not consent to a push. A
  workspace that never answered the question behaves exactly as it did before.
- **The branch is evidence, not an argument.** It comes from `branches_naming` — the same
  branch-name attribution D-030 uses to decide which commits belong to a ticket — so nothing is
  merged on the strength of a name typed into this command. Two candidate branches refuse rather
  than one being chosen.
- **The write lives in one module.** `constat/git/merge.py` is the only writer in `constat/git/`;
  `adapter.py` keeps its read-only guarantee intact, which is what makes the boundary auditable.
- **A failed merge leaves a recorded acceptance and an unmerged branch.** That asymmetry is
  deliberate. The acceptance is a human decision and a git conflict is not grounds to discard it;
  the reverse — unwinding a decision because a merge failed — would let the state of a repository
  overrule a person.
- **No credentials are stored.** The push uses git's own credential helper or SSH agent, with
  `GIT_TERMINAL_PROMPT=0` so a missing credential fails rather than hanging.

**Status.** accepted.

---

## D-061 · 2026-11-13 · The decider's name may be inferred, and the record says that it was

**Decision.** `--by` is optional on `rule accept` and `rule reject`. Omitted, the decider is taken
from git's configured identity and `rule_proposal_decision.attribution` records `inferred`;
supplied, it records `stated` (schema 9). Every view that shows who decided shows which.

**Context.** `--by` was mandatory with no default, on the reasoning that a decision with no decider
is not a decision. That reasoning survives. What did not survive examination is the idea that
typing a name made it *stronger*: `--by` is a free string nobody checks, so a typed name and a name
read from git config are **equally unverified**. The mandatory flag bought friction, not
assurance.

**What this is not.** It is not a trust level, and `inferred` is not weaker than `stated`. Nothing
here proves who ran the command — an agent with shell access can run either form. The distinction
recorded is narrower and more honest: whether a person asserted this name or a machine supplied it.
A reviewer reading a decision a year later is entitled to know which, and that is product rule 3
applied to the decision itself rather than to the claim it approves.

**Consequences.**

- **git config, not `$USER` or the OS login.** Those name an *account*: `padjis` is not who decided
  anything, while `user.name` is what this person already chose to be called in a record of who did
  what. With no git identity configured, Constat **refuses** rather than falling back — "who
  accepted this rule" is the last question to answer with a guess (D-028's posture).
- **Existing decisions migrate to `stated`.** They were typed, so that is what happened.
- **This is not CON-58's `channel` and `verification`, and must not be confused with them.**
  `channel` will say *where* a decision was made — CLI, a forge approval, a page edit — and
  `verification` whether anything attested to it. A forge approval is genuinely verified; nothing
  on the CLI is. `attribution` is finer than both and sits inside the CLI channel.
- **It does not make an MCP `accept` tool any more acceptable.** The objection there was never the
  name: it is that the agent which wrote the proposal would be accepting its own proposal, and
  inference does nothing about that. D-055 stands until a verified channel exists (CON-58).
- **A naming collision was found and fixed while building this.** `StoredRuleProposal.attribution`
  already meant who *read* the evidence (D-057). The decider's is `decided_attribution`. Two
  different people and two different questions: the reader of the evidence, and the authority over
  the result.

**Status.** accepted

---

## D-060 · 2026-11-13 · Who reads the evidence is a workspace setting, not a per-command flag

**Amends D-059 one day later, after using it.** The refusal stays; the way it is answered changes.

**Decision.** `setting.reader` is `mcp` or `provider`, stored in the workspace (schema 8). With
`mcp`, no rule-generating command asks for a provider. `constat init --reader mcp` sets it at
creation and `constat config reader mcp` changes it afterwards; `--no-provider` survives as a
per-run override.

**Context.** D-059 made `ticket add` and `document` refuse when nothing could read the evidence,
and the signal for "something else will read it" was `--no-provider` on every invocation. That
punished the **recommended** workflow: on MCP the host supplies the model (D-045), so having no
provider is correct rather than a fault, and a user on that path met a refusal on every ticket.
The first version of the message did not even list MCP among the ways forward.

**The modelling error, which is the real content of this entry.** How evidence gets read is a
property of a *setup*, not of an invocation. Nobody alternates between an agent and a provider from
one ticket to the next; they choose once and keep it for months. Asking per-command for an answer
that never changes is the defect — not the refusal, which still catches the case it was built for.
A flag that is passed every single time is a configuration value wearing a flag's clothes.

**Consequences.**

- **Settings are not append-only**, unlike everything else in this store. A setting says how the
  workspace is *operated* and never what anyone *decided*, so keeping a history of changes would
  imply an authority it does not have. The one table that may be updated in place is the one
  carrying no governance meaning.
- **The default is `provider`, the strict one.** A workspace that never said how it reads keeps
  D-059's refusal, and turning it off is deliberate. Defaults should lean towards the refusal.
- **Existing workspaces migrate to `provider`.** Setting them to `mcp` would silently switch off a
  refusal someone may be relying on — a migration must not change behaviour on a guess.
- **The refusal now teaches the cure.** It names `constat config reader mcp` first, so the one time
  an MCP user meets it, they fix it permanently rather than learning a flag to repeat.
- **`--no-provider` stays**, for the genuine one-off: gathering evidence on a provider workspace
  without spending anything. It is no longer the mechanism for an entire workflow.
- **Constat still cannot infer this.** `ticket add` on a machine with no provider looks identical
  whether an agent is about to read the evidence or the key was forgotten. The setting is the
  answer because there is no way to deduce one.

**Status.** accepted

---

## D-059 · 2026-11-12 · A rule-generating command refuses when nothing can read the evidence

**Amends D-003 and D-041 at the command boundary.** Neither is superseded: both remain true of the
library, and the MCP server depends on them.

**Decision.** `constat document <REF>` and `constat ticket add <REF>` **refuse with exit 5** when
`CONSTAT_AI_PROVIDER` is unset, naming the three ways to proceed. `--no-provider` gathers the
evidence and nothing else, explicitly. `ProviderRequired` is the new error type.

**Context.** D-041 established that a *misconfigured* provider must fail loudly rather than being
downgraded to the null provider, and that has held: an unimplemented name and a missing credential
both exit 5. The case it left succeeding was *nothing configured at all*, where the document said
"no rules were identified — no AI provider is configured". Accurate, and useless to someone who ran
the command in order to get rules. The complaint that produced this was exactly that: the step that
should generate rules did not fail when it could not.

**The tension, stated rather than glossed.** `CLAUDE.md` prohibits an AI dependency in the critical
path and requires the pipeline to work with no provider configured. That requirement is kept, and
is now something the user says out loud with `--no-provider` instead of something they discover
from a line in the output. The guarantee was never that the *command* succeeds silently; it was
that the evidence path does not need a provider, and it still does not.

**Consequences.**

- **The refusal is at the command boundary, not in `gather`.** `operations.gather` still runs with
  the null provider and 77 library tests still call it that way, because they are about evidence.
  Moving the refusal into `gather` would have made the library unusable without a key and broken
  the MCP server, where having no provider is *correct*.
- **MCP is deliberately exempt.** On that path the **host** supplies the model (D-045), so Constat
  having no provider is the design rather than a misconfiguration. `gather_evidence` does not
  refuse, and a test asserts it.
- **`ticket add` checks before it creates the ticket.** A refusal that left an opened ticket with
  no evidence would be worse than no ticket, because `ticket add` then refuses to open it again.
- **The default changed, so a scripted `document` in anyone's pipeline starts failing.** Accepted
  deliberately: a script that was quietly producing documents with no rules in them was not doing
  what its author believed. The fix is one flag.
- **`--no-provider` is not `--no-ai`.** It says "do not expect rules from this run", which is also
  the honest way to run the export path: `document <REF> --no-provider --payload`.

**Status.** accepted

---

## D-058 · 2026-11-12 · A document is published through a port, and publishing is egress

**Implements CON-57.** Amends `PRODUCT_SPEC.md` § 6.2 and `ARCHITECTURE.md` § 6, both of which
asserted that Constat never writes outside its workspace.

**Decision.** `constat publish <REF>` writes the stored document to a documentation target.

1. **A `Target` port, not a GitHub client.** `publish/port.py` declares `publish(reference, body)
   -> PublishedRef` and `read_decisions(ref)`. Confluence, GitBook and GitLab docs arrive behind
   the same protocol as optional extras (CON-59). Only `publish` is implemented here;
   `read_decisions` raises `DecisionsNotReadable` until CON-58, because a port whose second half
   silently returns nothing would read as "nobody has decided".
2. **The default target is derived from the repository's remote, and never guessed.**
   `remote_url()` joins `resolve_default_branch()` as the second read-only fact taken from a remote.
   A recognised host maps to its wiki; an unrecognised one **refuses** and asks for `--target`, the
   same posture D-028 took for the default branch. A wrong guess here publishes a team's business
   rules somewhere nobody expected.
3. **Publishing goes through the credential gate.** `guard_publication` is a second entry point to
   the scanner that already guards the provider and export paths (D-047), sharing `_scan_line`
   rather than re-deriving detection. A document carries commit subjects and diff excerpts, and a
   published page is the one egress that cannot be recalled: the model path at worst sends a
   credential to a provider under contract, while this one can put it on a wiki the whole company
   reads.
4. **Each publication is a `run` and an `operation`** of kind `publish_document`, so where a
   document went is attributable (D-029, D-049) — recorded *after* the write succeeds, because an
   operation row for a publication that failed is a false record of disclosure.

**Context.** Everything until now lived in a local SQLite file, and rules were accepted in a
terminal. Product rule 8 requires serving a business audience, and that audience is not in a
terminal. The gap was found by asking where acceptance was expected to happen and discovering the
answer was nowhere.

**Consequences.**

- **Constat stores no credential for this.** Git's own authentication applies — SSH agent, or a
  credential helper the user already configured — and `run_git` inherits the environment. Nothing
  is written to a file in this repository, and no new secret-bearing config exists.
- **The subject repository is still read-only.** Publishing writes to a documentation target, never
  to the repository the evidence came from. `gather` cannot reach this code at all.
- **Publishing is explicit.** There is no `--publish` flag on `gather` and no automatic publication
  on acceptance. A document leaves the machine when someone runs one command that does nothing
  else, because "it published when I didn't expect it to" is unrecoverable.
- **A published page is a proposal, not an approval** (product rule 4). The page carries the review
  queue as an inert task list and says so, exactly as the pull-request body does (D-056). Reading
  ticks back is CON-58, and when it lands it is the *unverified* channel.
- **Overwriting a page is the normal case**, and it is the right one: a document is a living view
  of one ticket. The durable record is the workspace, where `document_version` is append-only. The
  page is a view, which is D-004 applied one layer out.
- **`run_git` now runs write commands.** It did not before. Writes are confined to a clone Constat
  made itself in a temporary directory, so a failure cannot leave a user's working tree dirty.

**Status.** accepted

---

## D-057 · 2026-11-12 · The first real provider, and a model id Constat resolved itself

**Implements CON-60.** `CONSTAT_AI_PROVIDER=anthropic` makes `constat ticket add 622` read its own
evidence and fill the review queue, with no `rule submit` step.

**Decision.** Three parts.

1. **`constat/ai/providers/anthropic.py` implements the `Provider` protocol** and is registered in
   `PROVIDERS` and `CREDENTIAL_ENV`. It is reached only through `resolve()`, so the null provider
   stays the default and the pipeline still runs end to end with nothing configured (D-003).
2. **The model is configuration, not an argument.** `CONSTAT_AI_MODEL` overrides a default of
   `claude-opus-5`. No `--model` flag is added to `gather`; a reading's model is not something the
   person running a command should be able to misstate.
3. **Schema 7 adds `rule_proposal.model_attested`.** On the provider path Constat made the call, so
   it records the model id **the API response returned** and marks it attested. On the
   `rule submit` path the value is whatever the caller claimed, and stays unattested.

**Context.** D-045 made every recorded model id self-reported, because every reading arrived from
outside: `--provider claude --model opus-5` is a string a caller types, and Constat had no way to
check it. The queue says so — `read by claude (opus-5) (self-reported)`. Once Constat issues the
request itself that caveat becomes false in one direction and still true in the other, and a single
undifferentiated label would understate the provider path and overstate the submit path at the same
time. Product rule 3 is about keeping provenance distinguishable; this is the same distinction one
level down, inside the provenance itself.

**Consequences.**

- **The requested model and the resolved model are not the same fact.** `claude-opus-5` is an
  alias; what is stored is `response.model`. A proposal recorded six months ago must still name the
  model that read the evidence, and an alias would quietly re-point (product rule 5).
- **A provider failure raises; it never returns an empty `Interpretation`.** `ProviderFailed`
  joins `MalformedResponse` under `ProviderError`. An empty result would reach the document as "no
  rules were identified" — D-041 and D-046 refused exactly this, and a network timeout is not a
  finding about the code.
- **`anthropic` is an optional extra, not a dependency.** `pip install constat` installs no HTTP
  client, and the SDK is imported inside the factory rather than at module scope, so registering
  the provider does not import it. `CLAUDE.md`'s prohibition is on an AI dependency in the critical
  path, and the critical path is the evidence path.
- **The credential is read from the environment and never written anywhere**, per `settings.py`.
  Nothing about the key reaches the workspace; the provider name and model do, because a reviewer
  needs them.
- **This costs money per ticket**, which is why it was deferred rather than missing. It is opt-in
  through an environment variable that defaults to off, so no existing workflow starts billing.
- **Pre-migration rows have `model_attested = 0`.** Not backfilled: nothing can retroactively
  establish who read evidence a year ago. Same honest gap as `operation.run_id` (D-049).
- **The reply contract is JSON, parsed by the existing `parse`.** Structured outputs would make
  `MalformedResponse` unreachable on this path, which is worth doing later; it is not done here
  because `parse` also performs the grounding check and that has to run either way.

**Status.** accepted

---

## D-056 · 2026-11-12 · The document renders from stored state, and works as a pull-request body

**Closes CON-09's core.**

**Decision.** `render()` takes a `CatalogueView` — impacted rules, unclaimed paths, the review
queue, the catalogue size — read from the workspace. The document leads with a **business** section
and puts the evidence under its own `## Evidence` heading. The current run's own result is labelled
**"This run:"**. The whole document is plain Markdown and usable as a pull-request body; the review
queue renders as a GitHub task list.

**Context.** The body rendered from the current run's `Interpretation`, so `constat document 622
--show` printed *"no rules were identified"* while the catalogue held a rule at version 3 and that
ticket had rule proposals waiting. A statement about configuration, presented as a statement about
the code — product rule 1's failure mode, in the product's own output.

**Consequences.**

- **Rendering stays a pure function of stored structure** (ARCHITECTURE.md § 2). The view is passed
  *in*; `render` takes no workspace and so cannot discover a fact the store does not hold. A test
  asserts the signature.
- **Rule proposals are now stored before the body is rendered.** They were stored after, which left
  the queue a run behind: a reader saw "1 rule proposed" and an empty queue in the same document.
- **The business half is never trimmed.** `bound_for_pr` drops the evidence section when the
  document exceeds GitHub's 65,536-character body limit and *states* the omission with the command
  that shows it in full — because GitHub truncates silently, which is the failure D-023 refuses for
  diff excerpts one level up. A real 30-commit document measures ~21 KB, so this bites only on
  large tickets.
- **Plain Markdown, no raw HTML.** No `<details>` however useful, because the same document has to
  render in Confluence and GitBook later (CON-59). Asserted in a test so it is not reintroduced.
- **A tick on the task list is inert and says so.** A checkbox that looks actionable and does
  nothing is worse than no checkbox. Reading ticks back is CON-58, and it is the *unverified*
  channel when it lands.
- **Unclaimed paths are listed one per line and never abbreviated.** A real ticket produced 29;
  "and N more" would hide the coverage gap that D-038 and D-039 require to stay prominent.
- A test that asserted the opposite was rewritten rather than deleted: it checked that a rule
  proposal *disappeared* from a regenerated body, which was the honest description of the old
  behaviour. It now asserts the stronger property — a later run with no provider still shows the
  reading, because it reads it back rather than remembering it.

**Status.** accepted

---

## D-055 · 2026-11-12 · The MCP server exposes four tools, and acceptance is not one of them

> **Channel amended by D-106.** Acceptance is no longer at the command line only: a decision
> committed in the documentation target is recorded. The absence this entry is really about is
> unchanged — there is still no `accept` or `reject` tool, and the test on the live tool list still
> asserts it.

**Implements D-045.** `constat mcp` runs an MCP server on **stdio**.

**Decision.** Four tools: `gather_evidence`, `get_payload`, `submit_rules`,
`list_rule_proposals`. **There is no `accept` or `reject` tool**, and the tool list is asserted in
a test so the absence cannot be lost quietly.

The `mcp` SDK is an **optional extra** (`pip install constat[mcp]`), not a runtime dependency.

**Context.** `CLAUDE.md` prohibits marking a proposal approved without a recorded human decision,
and product rule 4 makes generated content a proposal rather than knowledge. A model that could
call `accept` would make both unenforceable — not by malice, but because the tool would be there.
Acceptance therefore stays a human act at the CLI, outside the agent's reach.

**Consequences.**

- **An absence is the easiest property to lose**, so it is tested on the *live* tool list rather
  than by reading the source. A tool added by a decorator anywhere shows up there.
- **Stdio, not HTTP.** The client spawns Constat as a subprocess and nothing listens on a port,
  which is what keeps this a local tool rather than the hosted service `PRODUCT_SPEC.md` § 6.2
  defers — and means no authentication layer, which § 6.2 also defers.
- **No tool reimplements an operation.** Every one calls the same function the CLI does, so the
  gates hold by construction: identity never crosses (D-040), the credential gate fires on
  `get_payload` because that *is* `export_payload` (D-047), and a submitted reading is grounded
  against re-gathered evidence (D-052). Tested through a real client, not only in process.
- **Constat's errors become `ToolError`, deliberately.** That is the SDK's "a failure you
  anticipated", and it keeps the message. Letting a `ConstatError` escape gets it wrapped as an
  unexpected crash and the client sees only "Error executing tool get_payload" — losing "remove
  the credential and rotate it", which is the only part worth sending.
- **The optional extra keeps the promise in D-003**: the evidence pipeline runs with nothing but
  pydantic installed, and a CLI user carries no protocol library they never run.
- **The server tells the model its output is provisional.** The instructions say nothing submitted
  is accepted and that no tool here can accept — a model that believes otherwise will present a
  reading as settled.
- The workspace is opened per call rather than held for the session: a session outlives any one
  operation, and a long-lived connection to a governance store is a lock waiting to be contended.

**Status.** accepted

---

## D-054 · 2026-11-12 · A reading may claim to revise a rule it was shown

**Closes the finding half of CON-43.**

**Decision.** The payload carries the catalogue — each rule's id, name, statement and anchors. A
reply may name `revises: <rule_id>`, and that claim is validated the way an anchor is: the rule
must have been in the payload. For readings that claim to be new, anchor overlap is computed and
**reported as a candidate**, never applied.

**Context.** A reading had never been shown what exists, so every reading claimed to be new and the
second reading of a rule created a duplicate — CON-43's failure arriving by a different route. The
missing piece was an input, not logic.

**Consequences.**

- **An invented `revises` is rejected like an invented anchor.** A reading cannot have read a rule
  it was never shown, so claiming a relationship to one is inventing it rather than observing it.
  The symmetry is deliberate: both are the model asserting something the evidence does not support.
- **A booleans check is not pedantry.** `True` is an `int` in Python and would otherwise pass as
  rule id 1.
- **Overlap warns and never decides** (D-050). A reading that claims to be new is stored as new,
  and the reviewer is told what it overlaps. Rewriting the claim would be exactly the structural
  key D-050 refused — and accepting a second rule on the same file is often correct, since one file
  routinely implements several rules.
- **A claimed revision is not flagged.** It already decided; warning about it would be noise.
- **An honest limit, asserted in a test.** Overlap is *identical glob string*, not glob
  intersection. A rule anchored to `rules.py` and a reading anchored to `**/*.py` overlap in
  reality and are not flagged. Widening it means comparing globs for intersection, which has no
  exact answer in general, and a warning that fired on every broad glob would be noise.
- The catalogue in the payload carries no identity, so D-040 is unaffected — it is the user's own
  rules, not evidence about people.

**Status.** accepted

---

## D-053 · 2026-11-11 · Accepting a rule proposal baselines a version; rejecting changes nothing

**Closes CON-44, and most of CON-43.** Schema 6.

**Decision.** `rule_version` is a frozen snapshot of a rule at the moment a human accepted a
reading of it, append-only by trigger. `rule` remains the current state — the same split
`document`/`document_version` already uses (D-029). Accepting a reading that claims to revise a
rule appends the next version; accepting one that claims to be new creates the rule at version 1.

**Rejecting changes nothing in the catalogue.** Under D-036 it means *inconclusive*, so there is
nothing to unwind, and a rejected reading can still be accepted later.

**Context.** Rule proposals could be stored but never acted on. D-037 required acceptance to be
per-rule and human; this is that act, and it is the only way a rule enters or changes (D-048).

**Consequences.**

- **Every rule version names the reading it came from** (`from_rule_proposal_id`), and that
  reading names the run whose evidence it read (D-049). A rule is therefore traceable to a diff
  without storing the diff.
- **A revision is a version, not a duplicate** — CON-43's done-when. It works because
  `revises_rule_id` is the reading's claim and a human accepting the reading accepts the claim
  (D-050). Acceptance is the only place the claim takes effect.
- **A name may change between versions** and the rule stays one rule, which is what D-050's
  surrogate identity was for.
- **`rule` is mutable and that is deliberate**, for the same reason `document.body` is: it is the
  working view, and the durable record is the frozen version beside it. Behaviours and anchors are
  replaced on acceptance; their history lives in `rule_version_behaviour` / `_anchor`.
- **Accepting twice is refused** — it would baseline a second identical version.
- **A claim to revise a rule that does not exist cannot even be recorded**: the foreign key refuses
  it. `Review._target_rule` refuses it again at acceptance, unreachable while the key holds and
  kept because the alternative — silently creating a *new* rule when the reviewer accepted a
  revision — is exactly the duplicate CON-43 exists to prevent.
- **`--by` has no default.** There is no way to accept without naming who decided, which is the
  no-automatic-approvals prohibition expressed in the argument parser.
- Rules that predate acceptance keep no version. They were never accepted, and inventing one would
  fabricate an approval.

**Status.** accepted

---

## D-052 · 2026-11-11 · A submitted reply is grounded against re-gathered evidence

**Decision.** `constat rule submit <REF>` takes a reply produced outside Constat and stores the
rule proposals that survive grounding. Three rules shape it:

1. **The evidence is re-gathered, never taken from the caller.** Grounding is checked against what
   Constat can see now.
2. **No credential gate.** The payload is rebuilt locally and never transmitted, so there is
   nothing to refuse. The gate belongs on egress (D-047).
3. **Nothing is accepted.** Submitting fills the review queue; the catalogue is untouched.

**Context.** D-045 made the host supply the model, so Constat needs an inbound path. `parse` takes
`(text, payload)` and does not care where the text came from (D-046), so everything after the reply
is the provider path's machinery unchanged.

**Consequences.**

- **A caller cannot widen its own grounding set.** If the payload came from the caller, a reply
  could ship a payload that makes any anchor look grounded — the check would verify the reply
  against itself.
- **Parsing happens before the run is opened**, so an unusable reply leaves no empty event behind.
- `provider` and `model` are self-reported and recorded as such (D-045). Nothing verifies them.
- **Discards are printed before the kept count.** A reader shown only what was stored has been told
  a shorter truth than what happened (D-046).
- **One matcher, shared.** Grounding and catalogue matching now both use `constat/globs.py`. Two
  matchers that disagreed would accept a rule proposal at submit time and then never match it to a
  change, or the reverse.
- **`**/x.py` also matches at the root.** Plain `fnmatch` requires a directory after `**/`, so a
  model writing the most natural "this file anywhere" glob would have been rejected as ungrounded.
  A false rejection here is the same failure as a false credential positive: it teaches people to
  stop reading the rejections.
- The document body still reflects the run that wrote it, so a submitted reading is stored but not
  rendered there. `rule proposals <REF>` shows the queue; rendering from stored readings belongs
  with the display work.

**Status.** accepted

---

## D-051 · 2026-11-11 · A rule proposal is stored append-only; its decision is a separate record

**Implements D-048 and D-050.** Schema 5.

**Decision.** `rule_proposal` stores each reading with its run, its self-reported reader
(`provider`, `model`) and its claim about which rule it revises. `rule_proposal_decision` stores a
human's answer separately. Both abort `UPDATE` and `DELETE` by trigger; so does `rule`.

**Context.** A rule proposal previously lived for one `gather()` call and was rendered into a
document body that the next run regenerates — so a reading could not survive long enough for
anyone to accept it. D-037 makes acceptance per-rule and human, which requires durable
pre-acceptance state.

**Consequences.**

- **A decision does not mutate the reading**, the shape `document_version` uses (CON-31).
  Accepting leaves the reading exactly as the reviewer saw it.
- **Changing one's mind appends.** Both decisions stay visible; the latest is what displays.
  History rather than a correction to be hidden (product rule 5).
- **`revises_rule_id` is nullable and is a claim, not a key** (D-050). Null means the reading
  claims to be new.
- **An anchor naming an unregistered repository keeps its glob and loses its scope.** Losing the
  reading would be worse than losing the scope.
- **`rule.name` lost `UNIQUE`,** which needed rebuilding `rule` plus its two cascading children —
  dropping the parent alone would have taken the catalogue with it. Verified: a real v4 workspace
  migrated with its rows intact.
- **One half has not moved.** `Catalogue` is still name-keyed: `add_rule` keeps an
  application-level duplicate guard and `find` looks up by name, so two rules cannot yet share a
  name through the API even though the schema allows it. That guard is a leftover of the pre-D-050
  model and goes when the catalogue becomes id-keyed and versioned (CON-43). Recorded rather than
  quietly left.
- Acceptance does not yet write into the catalogue — that needs the versioned rule table, and
  lands with the acceptance flow (CON-44).

**Status.** accepted

---

## D-050 · 2026-11-11 · Anchors match a rule; they do not identify it

**Decision.** A rule has a **stable surrogate identity** that survives renames, restatements and
anchor drift. Anchors are the **candidate matcher**: overlapping anchors mean "this rule proposal
may revise that rule". Whether it actually does is an **AI judgment carried as
`ai_interpretation`**, accepted or rejected by a human like any other interpretation — not a
database key.

`rule.name` loses its `UNIQUE` constraint. A name is a label that may change between versions, not
an identity.

**Context.** Identity had to come from somewhere, and the name is the wrong place: AI-generated
names drift between runs, so a `UNIQUE` name would fork one rule into two whenever the wording
changed. Anchors are the better signal — a rule is identified by where it lives rather than what it
is called.

But anchors cannot be the key. **One file routinely implements several business rules** — a
`limits.py` can hold both a daily transfer limit and a per-merchant cap — so an anchor-set key
would collapse distinct rules into one, failing in the opposite direction from duplicates. Path
globs are too coarse to be unique per rule, and making anchors finer (symbol or line level) would
be a change to the evidence layer for a benefit a judgment call already provides.

**Consequences.**

- **CON-43 becomes a proposal, not a lookup.** "Evidence contradicting a baselined rule proposes an
  update rather than a duplicate" is now: find candidates by anchor overlap, let the interpretation
  pass say which rule is revised, and let a human accept that. The hardest part of D-039 stays hard,
  but it stays *reviewable*, which a key would not have been.
- **A wrong match is recoverable.** It is a rejectable interpretation rather than a corrupted
  identity, so the failure mode is a bad suggestion instead of a merged pair of unrelated rules.
- **The match itself must be reported.** "This was treated as a revision of rule X" is a claim a
  reviewer has to see, for the same reason discarded rule proposals are listed (D-046). A silent
  match would hide the one judgment most likely to be wrong.
- A rule proposal records which rule it claims to revise; null means it claims to be new.
- The versioned rule table (CON-51, merged with CON-43 per D-048) hangs off the surrogate id, so
  supersession is independent of both the name and the anchor set.
- Several rules sharing an anchor is normal and expected, not a conflict to resolve.

**Status.** accepted

---

## D-049 · 2026-11-11 · A run has an identity; operations belong to one

**Decision.** Schema 4 adds a `run` table — one row per invocation that touched a document, with
its kind and start time — and `operation.run_id`. A gather opens one run regardless of how many
repositories it reads.

**Context.** A gather writes one `operation` row *per repository*, so no operation row can answer
"which run produced this". A rule proposal is a reading of the evidence one run gathered (D-046),
so it needs a single thing to reference. Nothing existed to reference.

**Consequences.**

- **Rows written before schema 4 keep `run_id` NULL.** Back-filling a run for them would
  fabricate provenance — they were written when runs did not exist, and saying so is the honest
  record. Verified on a real workspace: 7 pre-migration rows stayed NULL across the migration.
- **An export opens a run only when it accepted scan findings.** An export that found nothing made
  no decision, and recording it would put an empty event in the audit trail.
- A scan override joins the run whose evidence it let through — the override and the payload are
  one event, not two.
- `run_id` is on the result objects, so a caller does not have to re-query and guess which row is
  its own.
- This unblocks CON-51: a rule proposal can now say which run it read.

**Status.** accepted

---

## D-048 · 2026-11-11 · Rules are only AI-generated, and the catalogue is append-only

**Supersedes D-039's manual-command carve-out**, which kept `rule add` / `behaviour` / `anchor` as
a bootstrap and test path.

**Decision.** Two halves of one simplification:

1. **A rule enters the catalogue only as an accepted rule proposal.** There is no human-authored
   path. The `rule add`, `rule behaviour` and `rule anchor` commands go.
2. **A rule cannot be removed.** `rule remove` goes, `Catalogue.remove_rule` goes, and a
   `BEFORE DELETE ON rule` trigger aborts the operation — enforced by the database, not by the
   absence of a command.

`rule list` and `rule show` stay; they are read-only. `Catalogue.add_rule` and friends stay as the
*storage* API the interpretation path writes accepted rule proposals through — what is removed is
the human-facing surface, not the ability to store.

**Context.** D-039 already made AI the author and kept the manual commands only as scaffolding.
Keeping them meant two authorship paths, two provenance stories, and a question — "who wrote this
rule?" — that the taxonomy had to answer twice. Removing them deletes the question.

Removal went for a different reason. The project's own pattern is that integrity lives where it
cannot be bypassed: `document_version` aborts `UPDATE` and `DELETE` by trigger precisely so a
future bug cannot rewrite an approval by forgetting to call the right helper (CON-31). A catalogue
that can be emptied by a `DELETE` is protected by convention only.

**Consequences.**

- **Supersession replaces removal, and this is the load-bearing consequence.** CON-43 already
  requires that evidence contradicting a baselined rule *propose an update rather than a
  duplicate*. With no deletes, that update is a **new version**, not a mutation. A wrongly
  accepted rule is therefore permanent as *history* and replaceable as *current* — which is
  product rule 5 working as intended rather than a trap.
- **The rule catalogue needs the versioned shape `document_version` already has.** That makes
  CON-43 and CON-51 the same schema change: append-only versioned rules, written only by accepted
  rule proposals. Schema v4, with a migration.
- **A bootstrap gap, stated rather than discovered.** With the provider registry still empty
  (CON-41), nothing can put a rule in the catalogue, so `unmatched_paths` coverage is unreachable
  from the CLI until the interpretation path completes. Tests exercise it through the storage API
  directly. This is a real loss of a manual smoke path, accepted deliberately.
- 8 CLI tests covering the removed commands go with them; the 24 catalogue tests call the storage
  API and are unaffected.
- **"Rule proposal", never bare "proposal."** A rule proposal is a rule in a pre-acceptance state,
  not a separate kind of object — and after this decision it is the *only* way a rule comes into
  being, which makes the naming load-bearing rather than stylistic.

**Status.** accepted

---

## D-047 · 2026-11-11 · Every path where the payload leaves goes through one gate

**Decision.** `guard_release(payload, accepted=…)` is the single chokepoint for any path where the
payload leaves the process. It scans and raises `PayloadRefused` unless a human accepted the
findings for that run. `constat document <ref> --payload` is the first caller besides `gather`.

**An export refuses unconditionally**, where `gather` with no provider scans, reports and
continues. That asymmetry is the decision: a local run that transmits nothing can tolerate a false
positive, and an export cannot, because by the time it has printed it has left.

**Context.** D-044 gated the provider path, keyed on `provider.name != NULL_PROVIDER_NAME`. D-045
then created a second front door — the host supplies the model, so the payload has to be handed
out — and that door bypassed both D-040 and D-044 entirely. A gate covering one of two doors is
decoration.

**Consequences.**

- **It raises rather than returning a flag.** A caller that forgets to check a boolean still sends
  the payload; a caller that forgets to catch an exception does not.
- **Export writes nothing** except an override record. A reader that mutated the governance record
  would make the document depend on who looked at it.
- **An export override is recorded under its own kind** (`scan_override_export`), distinct from a
  send override. Two different disclosures; collapsing them loses which one a reviewer is seeing.
- **`collect()` is shared** by both paths, so a reviewer and a model cannot be looking at different
  evidence for the same ticket. A test asserts the two payloads are identical.
- **Any future egress path inherits this obligation** — a submit command that echoes the payload,
  an MCP resource, a debug dump. The gate exists so the answer is "call `guard_release`" rather
  than "remember D-040 and D-044".
- Verified on real data: Subject B exports cleanly with no identity field present; Subject A is
  **refused with zero bytes on stdout**, having real credentials in the window. Without this the
  export would have handed them to a third-party model.

**Status.** accepted

---

## D-046 · 2026-11-11 · A provider reply is parsed, grounded and refused — never silently emptied

**Decision.** `constat/ai/parsing.py` converts a provider reply into `RuleProposal`s under three
rules:

1. **A reply that cannot be parsed raises `MalformedResponse`** (exit 5), never returns zero
   proposals. Empty, prose, broken JSON, JSON with no `rules` key, and `rules` that is not a list
   are all errors.
2. **Every anchor must match a path actually present in the payload**, and any
   `repository_alias` must name a repository that was searched. An ungrounded proposal is
   rejected whole, with a reason.
3. **Rejections are reported** — in the `ParseResult`, on the `Interpretation`, in the document,
   and in the CLI summary.

**Context.** Rule 1 is D-041's principle applied one layer in: a parse failure that returns
nothing makes the document read "no rules were identified", which is a provider failure wearing
the costume of a finding.

Rule 2 is the one with teeth. A model will propose a rule anchored to a plausible-sounding path
whether or not that path was in the payload; storing it would mean the tool had **invented its own
evidence**, which is the exact inverse of product rule 2. Grounding is checkable for free, so it
is checked.

**Consequences.**

- **A rejected proposal keeps only its name and the reason.** The rest is unvalidated model
  output, and storing its text would put unattributable prose into a governance record.
- **One ungrounded anchor rejects the whole proposal**, rather than keeping the grounded half.
  Silently narrowing a rule the model meant more broadly is a different claim, not a smaller one.
- **An unanchored proposal is rejected**, because a rule with no anchors can never be matched to a
  future change (CON-40) — inert rather than merely incomplete.
- Code fences are unwrapped and bare-string anchors accepted. Pragmatism about how models
  actually reply; the content inside still has to parse and still has to ground.
- `name` and `statement` are length-bounded. An unbounded statement lets a model write a page of
  prose into a field a reviewer reads in a list.
- **This module is provider-agnostic on purpose.** It takes `(text, payload)` and does not care
  whether the text came from an HTTP response or from an agent in the same terminal — which is
  what makes D-045 cheap.
- Verified on both real subjects (30 and 72 grounding paths): a grounded reply is kept, an
  invented anchor is rejected, a prose reply is refused.

**Status.** accepted

---

## D-045 · 2026-11-11 · The agent-facing surface is an MCP server, not a skill

**Decision.** Constat's agent-facing surface will be an **MCP server**. A Claude skill is not the
target. The interpretation pass may therefore be driven by a *host-supplied* model rather than by
a provider Constat calls itself, and the `Provider` protocol (D-003, CON-41) is not the seam that
gets used in that mode.

**Context.** Two separate forces, and the second corrected an earlier recommendation of mine.

**Cost.** `CLAUDE.md` postpones the finished product's API calls until the workflow is validated,
and validation stands at zero discovery conversations (CON-26). If the host supplies the model,
the subscription is the inference and CON-42's HTTP client may never need to exist.

**Portability.** A skill is an *instruction-packaging format*, portable only to runtimes that
implement it — several surfaces, one vendor. **MCP is a protocol**, and is the mechanism that
actually crosses implementations. "Works across AI implementations" is an MCP question; a skill
was the wrong answer to it.

**Consequences.**

- **The prerequisite work is identical either way**, so the surface choice costs nothing to defer:
  a submit command that runs D-046's parser, a payload-export command, and provenance handling.
  The server is a thin shell over those.
- **A hole this opens, and a prerequisite.** Redaction (D-040) and credential refusal (D-044)
  currently gate on `provider.name != NULL_PROVIDER_NAME`. An export or submit front door would
  bypass both — the same gate must apply there, or D-040 and D-044 are decorative.
- **Provenance degrades, and must be recorded as degraded.** With a host-supplied model, the
  model's identity is *self-reported* by the client. That is nearer `assumption` than
  `observed_fact` and must never be stored as the latter.
- **Control inverts.** Constat stops orchestrating and becomes a service: it cannot guarantee an
  interpretation pass happened, only validate what it is handed. Acceptable, because it never
  trusted that output — grounding is checked (D-046) and acceptance is still human (D-036).
- **Approval is never exposed as a tool.** A model that can call `approve` would make the
  no-automatic-approvals prohibition unenforceable. Acceptance stays a human act outside the
  agent's reach.
- MCP over stdio is a local process, so this is not the hosted service `PRODUCT_SPEC.md` § 6.2
  defers — but it is new infrastructure, and the ticket needs agreeing before it is built.
- The portability *floor* remains the CLI: any agent can be told to run a command. A skill would
  only ever have been a convenience wrapper.

**Status.** accepted

---

## D-044 · 2026-11-11 · Credentials are detected by format; a refusal is overridable on the record

**Completes D-040**, which stopped identity crossing the provider boundary and stated plainly that
credentials in messages and diffs were not solved.

**Decision.** The payload is scanned for credentials before it is sent. Detection is by **known
format only** — issuer-specified prefixes and lengths, PEM headers, JWT structure, passwords in
connection strings, and credential-named assignments whose value survives a placeholder, code and
character-variety test. Entropy scoring is not used.

A payload with findings is **refused** (`PayloadRefused`, exit 5). The refusal is overridable with
`--accept-scan-findings`, which applies to one run only and is recorded in the document as a
`human_decision` and as a `scan_override` operation.

**Scanning runs on every run; refusal applies only when a provider would actually receive the
payload.** Those are deliberately separate.

**Context.** Entropy scoring catches more and is the wrong trade here. It fires on minified
JavaScript, lockfile integrity hashes and base64 assets, all abundant in the subjects. In a
governance tool a false refusal blocks real work until someone overrides it, and the second time
that happens the override stops being read. A detector that is nearly always right is worth more
than one that catches more.

**Consequences.**

- **The scanner must not become the leak.** A finding records repository, commit, path, line and
  detector — never the matched text. Anything else would copy the credential into the workspace and
  from there into every frozen version of the document, outliving the repository it came from. Four
  tests assert the secret is absent from the finding, the error message, the document body and the
  stored override record.
- **Separating scan from refusal keeps two things true.** A false positive cannot block a local run
  that sends nothing, and the scanner is not dead code until a provider exists — the mistake D-040
  avoided by running redaction on the default path.
- **An override with no record is the same as no scan**, so it is written to the document and to
  the operation log. It is per-run by construction: there is no stored state to make it sticky.
- **Refusal happens before `interpret` and before the document is written.** A partially written
  document would record evidence as if the run had succeeded.
- **Stated misses, in exchange for believable refusals.** A passphrase of one character class is
  not detected; nor is a base64 credential beginning with `+`; nor any credential with no
  recognisable shape. `scan` returning nothing is **not** a statement that the payload is clean,
  and the document says so rather than implying a clean bill of health.
- **Validated on real evidence, which changed the implementation.** A first pass over real commits
  produced a false positive — a `token`-named variable assigned an expression — and a second over a
  wider sample produced true positives. The code-expression rule exists because of the first; the
  second is why the feature exists. Per the repository owner's instruction, nothing identifying
  what was found is recorded in this repository: findings belong in a workspace, not in a public
  decision log.
- A "bare identifier" rejection rule was tried and removed: a real credential and a variable name
  are the same shape. Character-class variety does that work instead, with a stricter threshold for
  unquoted values, since quoting is the only available signal that a value is a literal — and it
  cannot be required, because a `.env` file has none.

**Status.** accepted

---

## D-043 · 2026-11-10 · The document is written only by AI; humans comment, validate or reject

**Amends D-029's authorship of the draft**, which had humans editing the document body directly.

**Decision.** The document body is machine-written, always. A human never edits it. Human input
takes exactly three forms:

| Action | Effect |
| --- | --- |
| **Comment** | Free text attached to the document or to one of its parts. Never becomes document content; it is input to the next regeneration. |
| **Validate a business rule** | Per-rule acceptance (D-037). The rule migrates into the baseline. |
| **Reject an implementation** | Inconclusive, not wrong (D-036). Another PR is expected. |

Amendments are requested by commenting, not by typing into the body. The AI rewrites; the human
directs and decides.

**Context.** Two problems dissolve at once.

The first is **CON-39**, raised as a hazard at CON-34 and recorded as blocking CON-12: the body is
regenerated on every run, which destroys anything a reviewer wrote into it. If nobody writes into
it, there is nothing to destroy. The hazard was a consequence of mixed authorship, not a flaw in
regeneration.

The second is **provenance**. A document that is part machine-derived and part hand-edited has no
way to say which sentence is which, and product rule 3 requires exactly that. Single authorship
makes every sentence in the body attributable by construction, and human intent stays in comments
and decisions where it carries its own category.

**Consequences.**

- **CON-39 is not withdrawn; it is transformed.** The residual problem is real and is the same
  class: a comment is anchored to something, and regeneration rewrites the thing it is anchored to.
  A comment attached to a rule survives if it is anchored to the rule's identity; a comment
  attached to a line of rendered prose does not survive the next run. **Comment anchors must be
  durable identities, not positions in text.** This is now CON-39's actual content, and it still
  gates CON-12 and CON-44.
- **Free text gets a home without contradicting D-032.** D-032 dropped the ticket title because
  unverified human free text had no category in the taxonomy. A comment is not a counter-example:
  it is never a claim *in* the document, so it asserts nothing. It can only influence what the AI
  writes next, and whatever the AI then writes is still `ai_interpretation` requiring acceptance.
  A comment carries no authority and makes no assertion about the product.
- **The "no automatic approvals" prohibition gets easier to hold.** The body cannot contain an
  approval, because the body is machine-written and machine output is a proposal by definition
  (product rule 4). Authority lives only in validated rules and frozen versions.
- **Rejection does not edit anything either.** It records that the implementation is inconclusive
  and expects another PR (D-036). It does not mark the write-up wrong.
- The `Document` docstring in `models.py` said "humans edit it". Corrected.
- New scope: comments must be stored, attributed and durable — **CON-47** — and must reach the
  interpretation pass so that commenting actually changes the next draft — **CON-48**. Without
  CON-48 commenting is a suggestion box.

**Status.** accepted

---

## D-042 · 2026-11-10 · Packages are discovered, never listed

**Decision.** `pyproject.toml` configures `[tool.setuptools.packages.find]` with
`include = ["constat*"]` and `namespaces = false`. An explicit `packages = [...]` list is not used.
A test asserts the configuration is a `find` directive, that every package directory on disk
matches an include pattern, and that a wheel built from a staged copy of the source contains every
module and imports on its own.

**Context.** The explicit list said `packages = ["constat"]`, which setuptools took literally: from
CON-04 onwards every subpackage — `git`, `store`, `evidence`, `ai` — was dropped from the wheel. No
test noticed for five tickets, because the development install is editable and imports from the
working tree. A built wheel would have failed at the first `from .store import …`. Found while
verifying an unrelated claim about dependencies (CON-46).

The deeper point is the failure *shape*: forgetting to extend a list produces a silently broken
artefact rather than an error. Discovery cannot forget.

**Consequences.**

- A new subpackage is shipped without anyone remembering anything.
- `namespaces = false` stays, or any directory — including `__pycache__` — becomes a package.
- **Two testing traps are recorded here because both produced a false pass**, and both would
  silently return if the test were rewritten:
  - setuptools stages into `build/` and never cleans it, so an in-tree build includes modules left
    by earlier builds. With the defect restored, building in place still produced a complete wheel.
    The test builds from a staged copy.
  - The editable install registers a meta path finder through a `.pth` file that claims `constat.*`
    from the working tree, ahead of `sys.path`. The import probe loaded `cli` from the wheel and
    `store` from the repository, passing against a wheel containing no `store`. The probe runs with
    `-S` so `.pth` files are skipped.
- CON-20 ("package the MVP") rests on this. It was not going to be discoverable at that point
  without it, since nothing before CON-20 builds an artefact.

**Status.** accepted

---

## D-041 · 2026-11-10 · A provider misconfiguration is refused, never reported as a finding

**Decision.** If `CONSTAT_AI_PROVIDER` names a provider that is not implemented, or an implemented
provider's credential is absent from the environment, Constat **fails** — exit code **5**, distinct
from 2 (input), 3 (repository) and 4 (workspace). It never falls back to the null provider.

Credentials are read from the environment only. The workspace may record *which* provider and model
produced a proposal, because a reviewer needs that provenance; it never records the key.

**Context.** The tempting behaviour is to degrade gracefully: if anything about the provider is
wrong, use the null provider, and nothing ever breaks. What that actually produces is a document
reading "no rules were identified" for a user who believed they had configured a provider — a
configuration fault wearing the costume of a finding. That is product rule 1's failure mode exactly,
and it is worse here than a crash, because the output looks like an answer.

**Consequences.**

- The provider registry ships **empty** in CON-41. No provider is implemented until CON-42, and an
  empty registry is the honest way to say so — unlike an entry that exists and fails when used. The
  error names what is available, which is currently `none`.
- A fifth exit code is a cost. It is paid because the alternative is telling a user to check their
  repository or their workspace when both are fine.
- **The provider is resolved before any repository is read.** Resolving it last would mean reading
  every repository and collecting all the evidence before refusing. A test watches the collector
  rather than the document, because the document is written at the end either way and would not
  catch the regression.
- `ticket add` gathers too, so it carries the same exit code. A provider fault there leaves the
  ticket open with an empty document, which is recoverable by re-running `constat document` once the
  environment is fixed — a living document (D-029), not a lost one.

**Status.** accepted

---

## D-040 · 2026-11-10 · Identity does not cross the provider boundary

**Settles the question deferred by D-023** and required by it to be settled *before* a provider is
wired up, not after.

**Decision.** Nothing that identifies a person is sent to an AI provider. No author name, no
committer name, no email address, no authored or committed timestamp. The payload carries the
ticket reference, repository aliases, default branches, per-repository status, commit SHAs, commit
subjects and bodies, changed paths and diff text — and has **no field** in which identity could be
placed.

Two further rules follow, because stripping declared fields is the easy half:

- **Identity trailers are removed from commit messages.** `Signed-off-by`, `Co-Authored-By`,
  `Reviewed-by` and the rest are entirely a person, so the line goes. Any remaining address-shaped
  string in the prose is masked.
- **Addresses in diff text are masked, but no diff line is ever dropped.** A changed `AUTHORS`,
  mailmap or contributor list puts addresses in the evidence itself. Masking the address is correct;
  removing the line would misstate the change, and this boundary must not trade one dishonesty for
  another.

**Context.** Product rule 7 (least privilege) decides it once the question is put properly: rule
generation needs to know *what* changed and never *who* changed it. Identity therefore has no
purpose on the far side of the boundary, and sending it would be a personal-data disclosure with
nothing bought for it. Pseudonymisation was considered and rejected as the worst of both — still
personal data in the regulatory sense, for a grouping capability nothing asks for.

**Consequences.**

- **Redaction is not a flag.** An option to disable it would be disabled in the run that matters.
  The payload types are constructible only by going through `redact`.
- **Redaction runs on the default path**, with no provider configured, so the boundary is exercised
  by the ordinary workflow rather than first tested against a live API.
- **SHAs stay.** A sha identifies a commit, not a person, and without it a proposal could not be
  checked against the evidence that produced it (product rule 2).
- The guarantee is partly structural rather than behavioural, which is the stronger form: a future
  field-copying change cannot reintroduce an author without first adding the attribute to the type.
- **An honest limit on the real-data evidence.** Verified against 8 real commits in Subject B: zero
  address-shaped strings survive into the payload. But that range needed **no masking at all** —
  identity was absent structurally, and the trailer and diff-masking paths were exercised only by
  fixtures. Those paths rest on anticipating the case, not on having observed it here.
- **Commit messages and diffs still leave the machine.** That is the product, not an oversight, and
  it is what a prospective user must be told before a provider is enabled. Secret-scanning the
  payload is *not* solved by this decision and is not claimed to be.

**Status.** accepted

---

## D-039 · 2026-11-10 · Rules are generated and maintained by AI, stored in the catalogue

**Supersedes D-038's authorship.** The catalogue stays; people do not write it.

**Decision.** Business rules, their behaviours and their anchors are **generated and maintained by
an AI interpretation pass** over collected evidence. The catalogue is where they are stored and
versioned. Humans do not author rules; they **accept or reject** them (D-036), and accepted rules
migrate into the baseline (D-037).

**Context.** D-038 chose a human-declared catalogue to avoid recurring API cost before validation.
That is reversed deliberately: a catalogue only ever contains the rules someone remembered to
declare, and the drift between a hand-maintained catalogue and the code is the disease this
product exists to treat. Having Constat suffer from it would be self-defeating.

**Consequences.**

- **Provenance is corrected.** D-038 reasoned that a human-written statement is `requirement_ref`.
  Generated rules are **`ai_interpretation`** — proposals, visibly uncertain, carrying no
  authority until accepted. The governance model already enforces this; the taxonomy entry simply
  changes.
- **AI stops being optional for the core output.** D-003 keeps the provider interface and keeps
  the *evidence* path provider-free, so Constat still runs without a key — but with no provider
  there are no rules, only evidence, and it must say so rather than imply none exist.
- **This is now the roadmap's top risk made concrete.** The plan says to postpone AI API calls
  until the workflow is validated, and validation stands at zero discovery conversations
  (CON-26). The cost is real: evidence is already 2000–4000 diff lines per range per repository.
  Proceeding is a deliberate choice, not an oversight.
- **"Maintained" means rules change as the code does.** A later ticket whose evidence contradicts
  a baselined rule must propose an update to that rule, not silently create a second one. That is
  harder than generation and is the part most likely to go wrong.
- The catalogue's coverage reporting matters more, not less. An AI pass will miss rules too, so
  changed files claimed by no rule must stay prominent.
- Manual `rule` commands are kept as a bootstrap and test path, not as the model. They are how the
  catalogue is exercised without a provider configured.

  > **Withdrawn by D-048** on 2026-11-11. There is no human-authored path into the catalogue, and
  > no removal either. Two authorship paths meant answering "who wrote this rule?" twice; the
  > bootstrap convenience was not worth it.

**Status.** accepted

---

## D-038 · 2026-11-10 · Rules come from a catalogue, not from code signals

**Supersedes the "deterministic spine" of D-010.** Feature flags went at D-034; SQL migrations go
now; nothing replaces them.

**Decision.** Business rules live in a **catalogue** held in the workspace. Each rule carries its
behaviours and a set of **anchors** — the paths in registered repositories whose code is
understood to implement it. Rules are never inferred from code *signals* such as migrations or
annotations.

> **Authorship superseded by D-039.** This entry originally had people declaring the rules. They
> are generated and maintained by AI; the catalogue structure below is unchanged.

**Context.** D-035 settled that a rule is a business statement and a behaviour is a way the
application handles a business case. Neither can be read out of a migration or an annotation, so
the spine was never going to produce rules — only evidence. Migrations are irrelevant for the same
reason flags were: a schema change is a technical artefact that may accompany a rule change, or
may not, and treating it as one would report on the machinery again.

The alternative was an AI pass, deferred here on cost grounds and **chosen the same day in
D-039**. The cost concern stands and is recorded there rather than dismissed.

**Consequences.**

- **It works in any language.** Subject B is TypeScript with no migrations and no bean validation;
  under the catalogue it is served exactly as well as Subject A, which no code-derived signal
  could have managed.
- ~~Rule statements become authoritative rather than proposed.~~ **Corrected by D-039:** generated
  rules are `ai_interpretation` — proposals carrying no authority until accepted.
- **Status is computed at the level of evidence, never meaning.** Constat can say "the code
  anchored to this behaviour changed in this ticket"; it cannot say what the behaviour now *is*.
  The reviewer supplies that. This is D-012's drift reasoning applied to rules: a signal, never a
  verdict.
- **Changes covered by no rule must be reported prominently.** This is the catalogue's failure
  mode: it only knows the rules someone declared, so a ticket touching ten files where only two
  are anchored must say so loudly. A document listing two impacted rules while silently ignoring
  eight unanchored files would be exactly the confident under-report this product exists to
  prevent.
- The catalogue drifts from the code — the disease Constat treats. This is the specific weakness
  that D-039 reverses authorship to address: a hand-maintained catalogue would have drifted by
  construction.
- `NEW` and `REMOVED` behaviours come from review, not detection: the reviewer adds a behaviour
  the implementation introduced, or marks one whose anchor has gone.

**Status.** accepted

---

## D-037 · 2026-11-10 · Accepted rules migrate into the baseline

**Decision.** When a reviewer accepts a rule change, that rule is **migrated into the main
baseline** — the approved description of how mainline behaves. A later gather compares the
ticket's rules against the baseline, not against a fresh reading of mainline.

**Context.** Answers the question CON-39 raised: what happens to accepted rules when a document is
re-gathered. Nothing is re-litigated, because an accepted rule is no longer part of the proposal —
it has become approved product knowledge.

**Consequences.**

- This unifies three things that were separate tickets. The baseline (CON-14) *is* the accepted
  rule set; comparing against the last approved baseline (CON-15) *is* how NEW / CHANGED /
  UNCHANGED / REMOVED are computed; and drift (D-012) is a baseline rule whose supporting evidence
  has since moved.
- **`NEW` and `CHANGED` are relative to the baseline, not to mainline.** A rule absent from the
  baseline is new even if it has existed in code for years but was never documented. That is the
  correct meaning for a governance record: it tracks what has been *approved*, not what exists.
- Baseline versions stay immutable and append-only (D-029, enforced by trigger). Migrating a rule
  creates a new baseline version; it never edits the previous one.
- A rule accepted on one ticket and then changed by another will show as `CHANGED` against the
  baseline, which is exactly right.

**Status.** accepted

---

## D-036 · 2026-11-10 · Rejection means inconclusive, not wrong

**Decision.** Rejecting a document marks the attempt **inconclusive**: the implementation is
missing something and another pull request is expected. It is not a statement that Constat
described the change badly, and it is not a permanent verdict on the work.

A rejection carries **commentary** explaining what is missing. Comments are first-class, not a
single free-text rationale field.

**Context.** The schema's `decision` column allows `approved` and `rejected`, but "rejected" was
ambiguous between two very different signals: *the write-up is wrong* and *the change should not
ship*. The intended meaning is neither — it is "not done yet, iterate".

**Consequences.**

- The stored decision must say which it is, or a later reader cannot tell why work stopped. The
  vocabulary needs to carry "inconclusive — another PR expected" distinctly.
- Comments need their own storage, not a single `rationale` column: there may be several, attached
  to specific rules rather than only to the document as a whole.
- **Multi-person commenting is out of MVP scope.** Reviewer identity is asserted rather than
  authenticated (D-007), so "people commented" is a claim Constat cannot verify. One reviewer's
  comments are recorded as asserted; a real multi-user flow needs identity first.
- A rejected document is not closed. The ticket stays open, the next gather picks up the follow-up
  commits, and the rejection and its comments remain in history.

**Status.** accepted

---

## D-035 · 2026-11-10 · A rule is business-oriented; a behaviour is a way the app handles it

**Decision.**

- A **rule** is purely business-oriented and determines how the application behaves. Not a
  migration, not an annotation — those are *evidence for* a rule, never the rule itself.
- A **behaviour** is any distinct way the application handles a business case under that rule.

So "a transfer over the daily limit is refused" is a behaviour of the rule "daily transfer limit".
`@Size(max=250)` is evidence that such a rule exists, but is not itself either.

**Context.** This is the definition that makes the product its stated promise rather than a diff
viewer, and it settles what D-010's spine was for: migrations and validation constraints are
**evidence**, not rules.

**Consequences — one of them forces a decision deferred since D-003.**

- **Rules cannot be derived deterministically.** No amount of reading migrations or annotations
  produces "a transfer over the daily limit is refused". That sentence requires either
  interpretation or a human. The deterministic spine supports rules; it cannot generate them.
- Behaviours are branches of business logic, which are semantic rather than syntactic. Same
  conclusion.
- Combined with the requirement that the MVP work across more than one repository — Subject B is
  TypeScript, with no migrations and no bean validation — a deterministic-only extractor is ruled
  out on both counts.
- This is the roadmap's own "interpretation layer" arriving: *AI proposes impact and plain-language
  explanations, always tied to evidence and uncertainty*. It is consistent with the plan, provided
  output stays a proposal, carries `ai_interpretation` provenance, and is human-approved — all of
  which the governance model already enforces.
- What it does change is **D-003's "optional"**. Without a provider there can be no rules, only
  evidence. The honest shape is that Constat still runs and still reports evidence, but states
  plainly that no rules were identified — rather than implying none exist.

**Status.** accepted

---

## D-034 · 2026-11-10 · Feature flags are not a business rule source

**Amends D-010**, which listed feature flags as one of three deterministic rule-bearing signals.

**Decision.** Feature flags are removed from the rule model entirely. Constat will not derive
rules, behaviours or statuses from flag declarations, defaults or descriptions.

**Context.** A flag is a *control over* behaviour, not a statement of it. "This behaviour can be
switched off" is a delivery and rollout mechanism that any change might use; it says nothing about
what the rule is. Including it would have made Constat report on the machinery of shipping rather
than on the rules themselves — a generic property of software change, which is precisely what the
product is meant to rise above.

Two further reasons, both visible in Subject A:

- Many registered flags are plainly not rules. `padjis.app.version` with default `2.3.0` is
  configuration; so is an AI prompt template. A rule extractor that emitted those as "business
  rules" would bury real findings in noise.
- **The live value is not in the repository.** Flags are seeded into Redis via `setIfAbsent` and
  edited by operators at runtime (ADR-0001), so a changed default need not change behaviour at
  all. Constat could only ever have reported "the declared default moved", and reporting that as a
  behaviour change would have been unsupported certainty on the product's most sensitive surface.

The second point alone would have forced heavy caveating; the first makes the signal low-value;
the principle makes it wrong in kind. Removing it is cheaper than qualifying it.

**Consequences.**

- **The deterministic spine narrows to two signals**: schema/data migrations, and declarative
  validation constraints. That is thinner and should be stated plainly rather than implied away.
- **Coverage in a non-Java repository is now close to zero.** Subject B is TypeScript with no
  Liquibase migrations and no bean validation, so a rule extractor built on this spine will find
  nothing there. The document must say "no rule-bearing signals found" rather than "no rules
  changed" — the two are different claims.
- Nothing is removed from the code: CON-08 had not been built, so this changes a plan rather than
  an implementation. Caught before it cost anything.

**Status.** accepted

---

## D-033 · 2026-11-10 · Evidence is collected per commit, and `ticket add` fills the document

**Decision.** Two things, both about CON-34.

**Evidence is collected per commit, not as one cumulative diff.** For each commit attributable to
a ticket, Constat diffs it against its first parent and collects bounded evidence for that commit
alone.

**`ticket add` runs the gathering operation immediately.** Opening a ticket writes its document in
the same invocation; there is no intermediate state where a ticket exists with an empty document
that says nothing.

**Context — per commit.** A ticket's commits need not be contiguous. Diffing the first commit's
parent against the last would sweep in whatever else landed between them, attributing other
people's work to the ticket. There is no single revision range that means "this ticket's effect",
so there should not be a single diff pretending to be one.

The cost is duplication: a file touched by three commits produces three excerpts. That is accepted
because each hunk stays attributable to the commit that made it, which is the point of provenance
(product rule 3). A test builds exactly the trap — ticket work, an unrelated commit, more ticket
work — and asserts the unrelated file never appears.

First parent rather than merge base, for a merge commit: that yields what the merge brought in,
which is what the merge contributed.

**Context — filling on add.** The earlier shape ran the same search at `ticket add`, printed it,
and discarded it: `operation` stayed empty and the document stayed blank. Two implementations of
one idea, one of which persisted nothing. The ephemeral version is deleted.

**Consequences.**

- `constat document <ref>` remains, for re-gathering after new commits and for `--show`. It is a
  refresh, not a required first step.
- **`ticket show` reports stored state only** and no longer re-searches. A `show` that searched
  afresh could disagree with the document it was describing.
- The document body is **regenerated** on each run rather than appended to, so re-running does not
  duplicate findings. That is safe only while the body is entirely machine-derived. Once human
  editing exists (CON-12), regeneration would destroy edits — recorded as **CON-39**, and it must
  be solved before review ships.
- Excerpt limits apply per commit, so a ticket with many commits can capture more in total than a
  single range would. Every bundle states its own completeness, so nothing is hidden, but a
  document-wide budget may be wanted later.
- A commit with no parent (a root commit) has nothing to diff against. The reason is recorded on
  the commit rather than dropping it, since dropping would under-report silently.

**Status.** accepted

---

## D-032 · 2026-11-10 · A ticket has no title

**Decision.** A ticket is a reference and a creation time. There is no title field, and no
`--title` option. Schema bumped to version 2 with a migration dropping the column.

**Context.** The title was added for readability — `ticket list` showing bare `622`, `ADR-0019`,
`plans/0015` is hard to scan. But it is **unverified free text**, and the provenance taxonomy
(PRODUCT_SPEC.md section 7.1) has no category for one. The nearest, `human_decision`, is wrong: a
decision is an approval, not a note. A title appearing in a document could be read as established
when nobody checked it against anything — in a product whose entire discipline is separating what
is supported from what is asserted.

Two alternatives were considered and rejected: marking it as an unverified label (which keeps the
hazard and adds ceremony), and deriving it from evidence such as a branch name or the first
attributed commit subject (defensible, but it adds a field nothing needs yet; a derived label can
be rendered on demand without being stored).

**Consequences.**

- `ticket list` shows bare references. If that proves unreadable in practice, the fix is to render
  a label derived from attributed evidence at display time, not to store free text.
- **The first schema migration exists because of this**, which is the useful part. A governance
  tool that discarded stored decisions whenever its schema changed would contradict product
  rule 5 on exactly the surface where it matters most. Version bumps carry migrations; only a
  version with no migration path is refused.
- `executescript()` is not used for migrations: it implicitly commits, which would silently defeat
  the surrounding transaction and could leave a workspace half-migrated. Statements are listed and
  executed individually. Found by a test that failed with "cannot commit - no transaction is
  active".
- Tests build a real version-1 workspace, migrate it, and assert the row survives while the column
  does not. Asserting the version number alone would not have shown that data was preserved.

**Status.** accepted

---

## D-031 · 2026-11-10 · A ticket is expected to be merged, but not yet into mainline

**Refines D-030.** The commit set is not searched across all of history; it is searched in the
window between mainline and everything else.

**Decision.** Constat expects a ticket's work to be **already implemented and merged** — onto an
integration or release branch — but **not yet in mainline**. The commit set for ticket `T` is
therefore:

```
commits reachable from any ref, excluding those reachable from mainline,
that are attributable to T
```

In Git terms, `git log --all --not <mainline>`, filtered by the attribution rules in D-030.

**Why this formulation rather than a configured integration branch.** Naming one integration
branch per repository would need configuration, and would be wrong the moment work sits on a
release branch instead of `develop`. "Reachable from anything, but not from mainline" describes
the same window without naming it, and covers `develop`, `release/*` and a still-open ticket
branch identically. Subject A has `develop` *and* seven release branches; Subject B has release
branches and no `develop` at all, so no single configured name would have served both.

**Consequences.**

- **The search space is bounded and small.** Not "all 1130 commits" but "whatever is staged ahead
  of mainline", which is the set a reviewer actually cares about.
- **Three outcomes, which must not be conflated.** `unknown` is an acceptable result (product
  rule 1), and so is "already landed":

  | Outcome | Meaning |
  | --- | --- |
  | Commits found outside mainline | Documentable. This is the expected case. |
  | Commits found, but only in mainline | Already landed. Not nothing — a different answer. |
  | No commits anywhere | The reference matched nothing. Not "this ticket changed nothing". |

- **`ticket add` warns rather than refuses** when the expected case does not hold. A ticket may
  legitimately be registered before its repositories are, or before the attribution pattern is
  tuned. Refusing would make a tuning problem look like a missing ticket.
- **The ref a commit was found on is evidence and must be recorded.** "Found on
  `refs/heads/develop`" and "found on an abandoned branch" are different provenance (product
  rule 3), and only the first should carry weight.
- Searching `--all` includes remote-tracking and stale refs, so an abandoned branch can
  contribute. Recording the ref is what makes that visible rather than silently misleading.
- This is the assumption that makes mainline-only (D-028) coherent: there is divergence to measure
  precisely because the work has not reached mainline yet. Documenting *after* a mainline merge
  falls back to the attribution rules alone.

**Status.** accepted

---

## D-030 · 2026-11-09 · A ticket resolves to a commit set; mainline stays the reference

**Resolves CON-37.**

**Decision.** The *reference point* is always mainline (D-028 stands). The *target* is a **commit
set** attributable to a ticket, not a branch tip. A ticket's commits are resolved from, in order:

1. **A branch whose name encodes the ticket** — `feat/622-prune-dead-fcm-tokens` names ticket 622.
   Unambiguous while the branch exists.
2. **Commit-message references** — the configurable pattern from CON-29.
3. **An explicit commit list**, supplied by a human.

The effect of that set is expressed against the mainline tree.

**Context.** An integration-branch workflow was proposed as the answer, and in principle it works:
work on `develop` diverges from mainline, so there is something to measure. Checked against the
real subjects on 2026-11-09, it does not hold:

| Branch | Ahead of mainline | Behind |
| --- | --- | --- |
| Subject A `develop` | **0** | 1119 |
| Subject A `feat/622-…` | **0** | 10 |
| Subject A `release/…` | **0** | 362 |
| Subject B `release/1.2.0` | **0** | 182 |

Every branch is zero ahead; Subject B has no integration branch at all. Ticket 622's commit is
already in mainline, `merge-base(main, feat/622) == tip of feat/622`, and the diff between them is
**0 files**. Under branch-divergence alone, documenting ticket 622 would produce an empty
document while the work sits plainly in history.

Both teams also rebase rather than merge — 3 merge commits in Subject A's last 200, zero in
Subject B's — so a ticket's commits do not survive as a distinguishable merge group.

**Consequences.**

- This is the `commit_set` selection reserved in D-025, now required rather than speculative.
- **Already-merged work becomes documentable**, which matters because all of both subjects is
  already merged. Branch divergence alone would have made Constat unable to document its own
  primary test data — a failure that would otherwise have surfaced at CON-34.
- Branch-name resolution is a genuinely better signal than commit messages where it exists:
  unambiguous, and it does not depend on commit discipline. Only ~5% of Subject A's commits carry
  any reference at all.
- Resolution order matters and must be reported. A document has to state *how* its commit set was
  determined, because "the branch said so" and "a human listed them" are different provenance
  (product rule 3).
- A commit set may be **empty**, and that is a legitimate answer meaning "no commits reference this
  ticket" — not "this ticket changed nothing". The two must not be rendered alike.
- Prospective documentation still works and is still better: a ticket documented before it merges
  has a live branch, and approval freezes the version (D-029) so it survives the merge.

**Status.** accepted

---

## D-029 · 2026-11-09 · A ticket owns one living document, frozen on approval

**Supersedes D-025's proposal-per-run model.** D-025's identity reasoning survives; its top-level
object does not.

**Decision.** A **ticket** owns exactly one **document**. Operations expand or edit that document
rather than creating new top-level records. Approval freezes an immutable, versioned snapshot;
later operations continue editing the draft, and every approved version stays recoverable.

| Artefact | Mutable? | Lifetime |
| --- | --- | --- |
| Document (draft) | yes — operations append, humans edit | one per ticket, ongoing |
| Document version | **no** — frozen at approval | one per approval, forever |

> **Authorship amended by D-043.** The draft is written by operations only. Humans comment,
> validate a rule or reject an implementation; they do not edit the body. The lifetimes above are
> unchanged.

**Context.** The user's model, and it is better than mine for a reason I had already logged
without recognising: CON-30 ("re-running `analyse` fills the store with near-duplicate proposals")
was not a storage problem, it was evidence that proposal-per-run was the wrong unit. Ten runs
against one ticket should deepen one document, not create ten.

It also promotes CON-29 from a peripheral idea to the primary workflow.

**Consequences.**

- **CON-30 is withdrawn**, not deferred. The problem does not exist in this model.
- Product rules 4 and 5 are satisfied by the split, not by the draft: the draft is working
  material and carries no authority; the frozen version is the governance record. "Edit the doc"
  and "immutable baselines" only contradict each other if there is one artefact.
- From D-025, kept: identity is generated rather than derived, and repository identity is the root
  commit. A document version gets a fresh ID per approval for exactly the reason a proposal did.
- From D-025, dropped: one top-level record per analysis run.
- Persistence moves much earlier. A registry and an accumulating document both need storage before
  any of this works, so CON-13's SQLite is now a prerequisite rather than a Phase 4 task.
- An operation needs to be a first-class, recorded thing — what ran, against which repository, when,
  and what it contributed. Otherwise a document becomes unattributable prose, which is the failure
  this product exists to prevent.

**Status.** accepted

---

## D-028 · 2026-11-09 · Mainline is the only reference point

**Supersedes the closed-range half of D-016.** `snapshot` survives; arbitrary `--base`/`--target`
does not.

**Decision.** Every comparison is against the repository's **default branch**, resolved per
repository and never assumed to be literally `main` (product rule 6, and D-009 found both subjects
use `main` only by coincidence). Explicit base/target range selection is removed.

**Context.** Chosen deliberately for a sharper model: the question Constat answers becomes "what
does this work add that mainline does not have", which is the question a ticket actually poses.
Merge-base semantics (D-021) already implement exactly this, with base = mainline.

**Consequences — including one that is a real loss.**

- **MVP acceptance criterion 2 is amended.** It read "a user can compare two commits or tags".
  Release-to-release documentation is no longer possible: a release tag is normally an *ancestor*
  of mainline, so `compare(mainline, v2.3.1)` is a backwards range and is refused by design
  (D-021). PRODUCT_SPEC.md section 6.3 is updated to say comparison is against mainline.
  Recorded rather than quietly dropped — this was flagged before the choice was made and accepted
  with the cost understood.
- The default branch must be **resolved** from each repository and stored in the registry. Hardcoding
  `main` would break product rule 6 and any repository still on `master`.
- `--base` and `--target` leave the CLI. The machinery behind them stays: `compare_revisions` is
  unchanged, it simply always receives mainline as base.
- Open and needing a decision during implementation: **what happens once a ticket's work is merged
  into mainline.** At that point there is no divergence left, and "what does this add to mainline"
  answers "nothing". The document must describe the commits' effect rather than the branch's
  divergence, or every merged ticket goes blank. This is the one unresolved piece of the model.

**Status.** accepted

---

## D-027 · 2026-11-09 · Constat holds a workspace of registered repositories

**Amends D-001**, which kept the MVP to one repository per run. Local-first is unchanged;
single-repository is not.

**Decision.** Constat maintains persistent state: a **workspace** holding registered repositories.
Repositories are added and removed at setup or at any later point. A remote is registered by URL
and **cloned into a local cache**, then read with the existing read-only Git layer.

**Context.** Operating on a set is the point of the product — "connect changes across several
repositories to one capability" is the first stated differentiator, and `--repo` once per
invocation never served it. The cross-repository demo was parked at CON-19, which made the
differentiator the last thing to be proven.

**Consequences.**

- **Everything in `constat/git/` and `constat/evidence/` keeps working unchanged.** A cached clone
  is an ordinary local repository, which is why clone-and-cache was chosen over API access: one
  code path, not two, and the security posture of D-001 is preserved.
- Fetching is a **write to the cache but never to the source**. Read-only against the user's
  repositories still holds; the cache is Constat's own.
- Credentials for private remotes are needed and must never be stored in the workspace
  (product rule 7). Defer to the system Git credential helper rather than handling tokens.
- A registered repository stores: alias, source (path or URL), cache location, root-commit identity
  (D-025), and resolved default branch (D-028).
- Staleness becomes a real concern. A cached clone is a point-in-time copy, so every document must
  record **when the cache was last fetched**, or evidence silently ages. Unstated staleness in a
  governance tool is the same class of failure as unstated truncation (D-023).

**Status.** accepted

---

## D-026 · 2026-11-09 · Pydantic bounds the published schema; internals stay dataclasses

**Decision.** Pydantic becomes the project's first runtime dependency, applied **only** to the
models that are persisted, serialised or reported — those in `constat/models.py`. The Git adapter,
diff and evidence types stay frozen dataclasses, with an explicit mapping layer between them.

**Context.** D-002 chose Pydantic; D-015 deferred it until there was something to validate. There
now is. The open question was how far it should reach, and the worst outcome would have been
ending up with two conventions by accident rather than by choice.

The boundary follows the layering in ARCHITECTURE.md section 2. The Git layer is deterministic
plumbing over `subprocess` whose "validation" is whether Git succeeded; schema enforcement there
would be ceremony. The proposal is the opposite: it is the stable contract that gets written to
SQLite (CON-13), rendered (CON-09) and frozen into baselines (CON-14), and a malformed one is a
governance failure rather than a bug.

**Consequences.**

- `pip install constat` now pulls one package. The security-review surface argument in D-015 still
  holds: one well-known dependency, and the deterministic evidence path remains free of any AI
  provider (D-003).
- A mapping layer is required, and is where the two worlds meet. It is deliberately one-directional:
  adapters build models, models never reach back into Git.
- `schema_version` lives on the proposal (D-008) and is asserted in tests, so a future format change
  cannot go unnoticed.
- Rejecting Pydantic in the Git layer means `Repository`, `Revision`, `ChangeSummary`,
  `EvidenceBundle` and friends stay dependency-free and trivially constructible in tests — which is
  why the existing 143 tests needed no changes.

**Status.** accepted

---

## D-025 · 2026-11-09 · The unit of a proposal, and how one is identified

**Decision.** Closes Q1 and CON-24, the last of the original ten open questions.

A proposal is **`(repository, selection)`**, where a selection is one of:

| Kind | Question | Status |
| --- | --- | --- |
| `change` | What changed between two revisions? | implemented (CON-05) |
| `state` | What does this revision contain now? | implemented (CON-05) |
| `commit_set` | What changed for this reference? | reserved for CON-29 |

**A proposal belongs to exactly one repository.** Cross-repository work is a *group* referencing
several proposals, never one proposal spanning repositories. Forced by D-009: the two subjects have
no shared version space, so a single range cannot be meaningful in both. This also satisfies
product rule 6 structurally rather than by convention.

**Identity is generated, not derived.** Each run produces a new proposal with a fresh UUID, and
additionally carries a deterministic `selection_key` — a hash of the repository identity, the
selection kind and the resolved SHAs.

**Context.** The tempting choice is a derived identity: hash the inputs, so re-analysing a range
yields "the same" proposal. It breaks on the governance model. An approved baseline and a later
re-analysis of the same range are *different things* — one is a human decision, the other a fresh
machine output — and giving them one identity would force the re-analysis either to collide with
the approved record or to silently overwrite it. History must be durable (product rule 5), which
means append-only, which means new identity per run.

The `selection_key` recovers what derivation was for: "show me every proposal for this range" and
"has this been documented before?" remain single lookups. Append-only history and idempotent lookup
are not actually in tension; they just need two fields rather than one.

**Repository identity is the root commit, not the path.** A filesystem path changes when a clone
moves, and a remote URL changes when a project migrates host — this project changed both its name
and its forge inside two days. The SHA of the earliest root commit does not. Where a repository has
several root commits (orphan branches), all are recorded and the lexicographically smallest is used
as the key, so the choice is deterministic.

**Consequences.**

- CON-13 gets its stable identifier, and CON-14's baselines can reference a proposal UUID that will
  never be reused.
- CON-15 compares against the last approved baseline *for the same `selection_key`*, which is what
  "since the last approved state" has to mean.
- Re-running `analyse` ten times produces ten proposals. That is correct but needs surfacing in the
  UI eventually, or the store fills with near-duplicates; worth a ticket when CON-13 lands.
- Computing repository identity costs one extra `git rev-list --max-parents=0` per run. Cheap, and
  it buys identity that survives moving, renaming and re-cloning.
- `commit_set` is reserved in the schema now so adding CON-29 later is additive rather than a
  schema break.

**Status.** accepted

---

## D-024 · 2026-11-09 · Excerpt budget is shared fairly, not spent first-come

**Decision.** The total line budget is allocated across changed files *before* any text is kept,
smallest need first: each file is offered an equal share of what remains, takes only what it needs,
and the surplus is redistributed. Files are never served in path order.

**Context.** The first implementation spent the budget as it walked the sorted change list. Run
against a Subject B release range it produced the obvious failure: a generated lockfile sorts
early, took its full 400-line allowance out of a 4000-line budget, and files later in the alphabet
received **nothing**. Which evidence a reviewer saw depended on filename ordering.

For a governance tool that is indefensible. A file named `zzz_pricing_rules.java` would be silently
excerpt-free while a generated lockfile was quoted at length — and the report would look equally
confident either way.

**Consequences.**

- Measured on the same real range after the change: **49 of 50 files captured whole**, with only
  the lockfile truncated (393 of 3835 lines). The generated file absorbs the loss instead of
  imposing it on source files.
- Allocation requires reading every diff before keeping any of it, so the whole range is held in
  memory briefly. Acceptable at this scale (7442 lines is well under a megabyte); revisit if a range
  ever approaches repository size.
- Ties break on path, so allocation is deterministic and does not depend on dictionary ordering.
- A test asserts that two equally-sized files get shares within one line of each other, and another
  asserts a small file survives alongside a 2000-line sibling. Both would fail under first-come.
- This is **not** classification. Constat is not deciding that lockfiles matter less — it has no
  opinion about any file. Fair sharing simply removes an arbitrary bias. Treating generated files
  differently on purpose would be CON-08's business, and would need evidence.

**Status.** accepted

---

## D-023 · 2026-11-09 · Evidence is bounded by measured limits, and every omission is stated

**Decision.** Diff excerpts are capped at **400 lines per file** and **4000 lines per comparison**.
Every excerpt records its true total line count, whether it was truncated, how many lines were
omitted and why. Every excerpt — including a fully omitted one — carries a source pointer and the
exact `git` command that regenerates it in full.

**Context.** D-005 required bounded evidence but named no numbers. These were measured against the
subject repositories on 2026-11-08 rather than invented:

| Range | Files | Diff lines | Largest file |
| --- | --- | --- | --- |
| Subject A, a build-tag range | 29 | 2255 | 345 |
| Subject B, a release range | 50 | 7442 | 3835 (a generated lockfile) |

A 400-line per-file cap captures essentially all genuine source changes in both ranges while
containing the generated lockfile. The per-file and total caps are separate precisely because one
pathological file should not be able to consume a whole range's budget.

**Consequences.**

- **Truncation is only safe because the original stays reachable.** The recorded command is tested
  by actually running it and confirming it returns content the excerpt does not contain. Without
  that, bounding would violate "evidence is inspectable" (product rule 2).
- **A file is never dropped from the record.** Running out of budget removes an excerpt's *text*,
  never its entry — omitting the file would under-report the change itself.
- `EvidenceBundle.is_complete` and `completeness_note()` exist so a report can never imply
  completeness it does not have. CON-09 must surface the note.
- Binary files are recorded as binary with no excerpt and a zero line count, rather than being given
  a fabricated textual diff.
- Author and committer are both captured and never collapsed: a rebase or cherry-pick rewrites the
  committer while preserving the author, so merging them would misattribute work.
- **Privacy note for later:** evidence includes author and committer email addresses. That is fine
  locally, but when the optional AI provider arrives (D-003), sending commit metadata to a third
  party means sending personal data. PRODUCT_SPEC.md rule 7 applies and the question must be
  settled before any provider is wired up, not after.

  > **Settled by D-040** on 2026-11-10, with the provider interface and before any provider exists.
  > Identity does not cross the boundary at all. This entry is unchanged; the obligation it
  > recorded is discharged.

**Status.** accepted

---

## D-022 · 2026-11-08 · State is read with `ls-tree`, not as a diff against the empty tree

**Decision.** `summarise_state` lists the files present at a revision using `ls-tree -r`, and
returns a `StateSummary` carrying plain paths. It does **not** diff against Git's empty tree, and it
shares no return type with `compare_revisions`.

**Context.** Diffing against the empty tree is the idiomatic trick for "everything at this
revision", and it was the plan recorded in CON-05's notes. It is wrong here: every file comes back
labelled `ADDED`. That is change vocabulary answering a state question, and D-016 exists precisely to
keep the two apart. A snapshot asserts "this is what is present", not "this was all just added" —
and a reviewer skimming a report full of `ADDED` would reasonably conclude the latter.

`ls-tree` also avoids needing the empty-tree hash, which differs between SHA-1 and SHA-256
repositories.

**Consequences.**

- `StateSummary` has `paths: tuple[str, ...]`, not `changes`. There is no `ChangeType` present to
  misread. A test asserts the absence of a `changes` attribute, so a future refactor cannot quietly
  merge the two shapes.
- The two renderers stay separate at CON-09, as that ticket's note already requires.
- Sharing the *evidence collector* between state and change at CON-06 is still fine; it is the
  vocabulary and the output type that must not be shared.

**Status.** accepted

---

## D-021 · 2026-11-08 · Comparison runs from the merge base, not between endpoints

**Decision.** `compare_revisions` computes `merge-base(base, target)` and diffs from there to
`target` — equivalent to `git diff base...target`. The merge base is stored on the summary and
always stated in output.

**Context.** `git diff base..target` compares two endpoints; the merge base asks what `target`
introduced since it diverged. The second is the question Constat exists to answer: a report
documenting a change should describe what the change *added*, not how two trees happen to differ.
Under endpoint comparison, work done only on `base` after the fork appears as a **deletion** in
`target` — a claim that is simply false, and one that would look exactly as confident as a true one.

**Consequences.**

- **The merge base must be reported.** The comparison does not necessarily start at `base`, and a
  reviewer cannot verify the summary without knowing where it did start. `base_is_merge_base`
  distinguishes the simple ancestor case from the diverged one, and the CLI says which applies.
- **A backwards range had to become an error** (`BackwardsRange`). If `target` is an ancestor of
  `base`, the merge base *is* `target`, so the diff is empty — "no changes" in answer to reversed
  arguments. That is the confidently-wrong-empty-report failure, so it is refused with a message
  naming the fix. This fired immediately on real data: a Subject A build-tag pair supplied in the
  wrong order was caught rather than reported as unchanged.
- `git log A..B` already has merge-base semantics for commit listing, so commit enumeration in
  CON-06 will agree with this without special handling. Note the asymmetry: `A...B` means
  merge-base-to-B for `diff` but *symmetric difference* for `log`. Use the explicit merge base
  rather than three-dot notation, so the two can never be confused.

**Evidence, stated precisely.** The semantics provably differ — a constructed test
(`test_endpoint_diff_would_have_differed`) shows the endpoint diff reporting a base-only file as a
deletion while the merge-base diff excludes it. On real data the difference has **not yet been
observed to change a report**: two adjacent Subject B release tags are on divergent lines (the
merge base is neither tag), yet both semantics yield identical results — 50 changed files with one
deletion either way. The decision rests on correctness of the question being asked, not on an
observed discrepancy in this repository.

**Status.** accepted

---

## D-020 · 2026-11-08 · An ambiguous revision is an error, not a precedence decision

**Decision.** When a revision name matches more than one ref — a branch and a tag of the same name —
Constat raises `AmbiguousRevision` rather than letting Git's precedence rules pick one. The caller
must qualify the name (`refs/heads/…`, `refs/tags/…`).

**Context.** Git resolves `collision` to the branch and prints a warning. Accepting that would mean
documenting one revision while the reviewer may have meant the other, and the report would look
exactly as confident either way. That is the failure product rule 1 exists to prevent, arriving on
the input path where it is cheapest to stop.

**Consequences.**

- `rev-parse` must **not** be passed `--quiet`: that flag suppresses the ambiguity warning, which is
  the only signal Git gives. Verified empirically — with `--quiet` the call exits 0 with empty
  stderr and the ambiguity is invisible.
- Detection depends on Git's warning text, so `LC_ALL=C` is set for every Git call to keep the
  message stable regardless of the user's locale.
- Not-found must be decided *before* ambiguity: Git's message for an unresolvable revision can also
  contain the word "ambiguous". A genuinely ambiguous name exits 0; an unknown one exits non-zero.
- A test pins this behaviour, so a future Git changing its wording fails loudly rather than silently
  disabling the check.

**Status.** accepted

---

## D-019 · 2026-11-08 · Revisions always resolve through `^{commit}`

**Decision.** Every revision is resolved with `rev-parse --verify --end-of-options <rev>^{commit}`,
and both the symbolic name and the full 40-character SHA are retained.

**Context.** An annotated tag names a *tag object*, not a commit. Resolving `v2.0.0` without
`^{commit}` yields the tag object's SHA, which would corrupt every later diff and every piece of
evidence anchored to it.

This is a bug the real subject repositories **cannot** catch: Subjects A and B both use lightweight
tags, where `rev-parse <tag>` and `rev-parse <tag>^{commit}` return the same SHA (verified
2026-11-08). The test fixture therefore creates one annotated and one lightweight tag on
purpose, and asserts the two SHAs differ before asserting which one is used.

**Consequences.**

- Keeping both forms is load-bearing, not redundant: the SHA is what evidence points at and what
  integrity depends on; the symbolic name is what a reviewer recognises. A report showing only SHAs
  would be correct and unreadable.
- `--end-of-options` (Git 2.24+) prevents a revision beginning with `-` being parsed as a flag.
- Test fixtures must not mirror only the subject repositories' conventions, or they inherit their
  blind spots.

**Status.** accepted

---

## D-018 · 2026-11-08 · `document` initialises a proposal; `review` stays the governance verb

**Decision.** The ticket-scoped command is **`constat document <ref>`**. The word **`review`** is
reserved for the human approval step (CON-12) and will not be used for anything else.

**Context.** The natural phrasing for "start documenting this ticket's changes" is *review the
ticket*, but `review` already carries a precise meaning here: a person examining a proposal and
approving, editing or rejecting it. Two meanings of *review* in one CLI is exactly the conflation
this product exists to prevent — and it would land on the governance surface, where clarity matters
most.

**Consequences.**

- `document` is the verb for initialising a proposal from a reference; `review` is the verb for
  deciding on one. A reader can tell which stage of the workflow a command belongs to from the verb
  alone.
- CON-12 keeps `review`, so no ticket needs renaming.
- The vocabulary is now a fixed, small set worth protecting: `snapshot` (state), `analyse` (change
  between revisions), `document` (change for a reference), `review` (human decision). A new command
  should reuse one of these or justify a genuinely new concept.

**Status.** accepted

---

## D-017 · 2026-11-08 · Work is tracked as `CON-NN` tickets in an in-repo backlog

**Decision.** Work is tracked in [BACKLOG.md](BACKLOG.md) as `CON-NN` tickets, versioned alongside
the code rather than in an external tracker. Sessions 01–20 are `CON-01`–`CON-20`, so session *N* is
always `CON-NN`. `CON-21` onwards is non-session work. Commits reference the ticket in the subject
and close it in a `Closes:` trailer.

**Context.** Correlating changes needed stable identifiers. GitHub Issues was the alternative and
would have given automatic cross-referencing plus a dogfooding story for CON-17/CON-18 — but an
in-repo register is versioned with the code, works offline, needs no credentials, and is readable in
a clone. For a project whose premise is durable, inspectable records, keeping the register in the
repository is the more consistent choice.

**Consequences.**

- **Tickets are not decisions.** A ticket is work that gets closed; a `D-NNN` entry is an immutable
  record of why. Closing a ticket never deletes or supersedes a decision. Both are referenced from
  the same commit when a ticket forces one.
- The register must be updated in the same commit as the work, or it drifts. Added to the
  end-of-session checklist in `CLAUDE.md`.
- No automatic cross-referencing: a reader must grep for `CON-NN` rather than following a link. An
  acceptable cost at this size; revisit if collaborators arrive.
- `CON-21`–`CON-28` capture the legal, commercial and validation work that no session forces. Two
  are already overdue — the domain is unregistered and no discovery conversations have been held.
  Making them tickets is the point: they are the items most easily avoided in favour of code.

**Status.** accepted

---

## D-016 · 2026-11-08 · Constat documents state as well as change

**Decision.** Constat produces two kinds of document, via two commands:

| Command | Question | Unit |
| --- | --- | --- |
| `analyse --repo --base --target` | What changed between two revisions? | closed range |
| `snapshot --repo --rev` | What does this revision do now? | open range |

This supersedes the implicit assumption in D-001 and PRODUCT_SPEC.md section 6 that the MVP only
ever compares two revisions.

**Context.** The specified MVP produced deltas only, which left a real hole:

- **The first baseline had nothing to diff against.** With delta-only analysis, the earliest
  approved record for a repository would describe a *change* rather than a *behaviour*, which is not
  what "approved product knowledge" should mean.
- **The product promise is present-tense** — "knowledge about how a product behaves" — and the two
  stated audiences ask what the system *does*, not only what moved last week.
- **Drift (D-012) presumes a documented present state** to measure approved claims against.

**Consequences.**

- **Q1 is generalised rather than ratified.** The unit of a change proposal is
  `(repository, revision_range)`, where a range is either *closed* (`base` → `target`) or *open* (a
  single revision). The earlier working assumption of `(repo, base_rev, target_rev)` was too narrow;
  it is good that it was never ratified. Q1 remains open pending Session 07.
- Reports must distinguish the two. A state description and a change description carry different
  claims, and conflating them would blur provenance — "this is how it behaves" is a different
  assertion from "this is what moved".
- `--rev` is required rather than defaulting to HEAD. A snapshot can become an approved baseline, so
  the revision must be stated by the reviewer, not inferred from whichever branch is checked out.
- `--rev` is not restricted to a branch name: a tag or SHA is equally valid, and not every release
  stream has a branch called `main` (product rule 6).
- Snapshot plumbing can share the evidence collector with analyse — in Git terms a snapshot is a
  diff against the empty tree — but the *reports* must stay separate documents. Sharing the renderer
  would be a false economy.
- PRODUCT_SPEC.md section 6 is updated accordingly. ARCHITECTURE.md section 4's data model needs the
  open-range case at Session 07.

**Status.** accepted

---

## D-015 · 2026-11-08 · argparse, and zero runtime dependencies for now

**Decision.** The CLI uses stdlib `argparse` rather than `click`. The package declares **no runtime
dependencies**; `pytest` is the only dev dependency. Build backend is setuptools, version derived
from `constat.__version__` so metadata cannot drift.

**Context.** ARCHITECTURE.md section 1 left the choice open ("click/argparse"). The roadmap says to
keep the first version deliberately boring, and CLAUDE.md forbids a new runtime dependency without
a stated reason. For `--version` and `--help`, argparse is entirely adequate, and argparse handles
subcommands fine when Session 03 needs them.

Pydantic is still the intended choice for data validation (D-002) and will be added in Session 07
when there are models to validate — not before.

**Consequences.**

- `pip install constat` pulls nothing else, which keeps the security-review surface minimal for an
  enterprise pilot. That matters more for this product than CLI ergonomics do.
- The deterministic evidence path demonstrably cannot depend on an AI provider (D-003), because
  there is nothing in `dependencies` at all.
- Revisit if Session 03's revision/option handling becomes unwieldy. Switching to click later is a
  contained change, because `cli.py` is thin by design and `build_parser()` is isolated from
  `main()`.
- Development on NixOS has no system pip; a venv with `ensurepip` supplies one. Recorded in the
  README so a new contributor is not stuck.

**Status.** accepted

---

## D-014 · 2026-11-08 · The project website is tryconstat.com

**Decision.** The web presence is **`tryconstat.com`**. Confirmed unregistered on 2026-11-08
(NXDOMAIN on both NS and SOA lookups).

**Context.** Closes the domain open item from D-013. Every primary TLD for the bare name was gone:
`constat.com` sits with a legacy Network Solutions owner, `constat.dev` and `constat.fr` are live,
and `constat.ai` and `constat.io` are held on aftermarket nameservers — `constat.ai` redirects to a
GoDaddy for-sale page, so it is purchasable at an unknown price. Paying aftermarket rates before any
user validation would contradict the roadmap's own guiding principle.

**Consequences.**

- **`constat.ai` remains the upgrade path.** It is listed for sale rather than in use. If validation
  succeeds and a brand budget exists, it is the domain to buy. Worth re-checking periodically; a
  listed domain can be withdrawn or bought by someone else.
- A `try<name>.com` form reads as a product landing page, which suits the pilot-recruitment phase
  the roadmap schedules for weeks 3–8. It reads less well as a long-term corporate identity.
- `getconstat.com` and `constathq.com` are already taken, so the two next-most-obvious prefix
  patterns are unavailable. If `tryconstat.com` is ever abandoned, the fallback is a different TLD,
  not a different prefix.
- Nothing is deployed to it yet, and nothing should be: there is no product to show. Registering it
  now is about securing the name, not launching.

**Status.** accepted

---

## D-013 · 2026-11-08 · The product is named Constat

**Decision.** The working name "Claudine" was rejected and the product is renamed **Constat**. The
GitHub repository is `padjis/constat`. Done before the initial commit, so no public history or
external reference needed rewriting.

**Context.** Resolves the escalated name blocker. Preliminary research found that "Claudine"
conflicted with Anthropic's registered CLAUDE mark (US #7645254) in the same class of goods and
services, with an enforcement precedent from 2026-01-27 against *Clawdbot* — a weaker, merely
phonetic resemblance. "Claudine" contains the literal string `Claud` and parses as *Claude* plus the
French diminutive `-ine`, which is a textbook formative mark. Full analysis in
[BRAND_NAME_REVIEW.md](BRAND_NAME_REVIEW.md).

Under D-011 the trademark is the primary defensible asset, because Apache-2.0 makes the code
forkable. Building that asset on a name that might have to be surrendered inverted the whole
strategy.

**Why Constat specifically.** In French law a *constat* is a formal written statement of observed
fact; a `constat d'huissier` is admissible evidence. That is precisely what this product emits —
observed facts, formally recorded, attested by a named person, distinguishable from inference. The
name states the product thesis rather than gesturing at it, and it is institutional rather than
persona-flavoured, which suits a governance and audit buyer.

**Consequences.**

- **The name is not cleared.** No USPTO, EUIPO or INPI search has been run. See
  BRAND_NAME_REVIEW.md § 9 for the outstanding list. Do not print it on anything expensive yet.
- **No primary domain is available.** `constat.com`, `.ai`, `.dev` and `.io` were all registered as
  of 2026-11-08. A domain must be acquired before outbound discovery work. This is the one naming
  criterion the choice knowingly fails, traded against the strength of the semantic fit.
- **Jurisdictional asymmetry.** In France and before the EUIPO, `constat` applied to evidence
  software is suggestive of the goods and therefore a weaker mark; in the US and UK it is arbitrary
  and stronger. If the first customers are French or EU, this may argue for a distinctive composite
  rather than the bare noun. A question for counsel, not a reason to revisit now.
- The Python package is `constat/`; the CLI command name is settled at Session 02.

**Status.** accepted

---

## D-012 · 2026-11-08 · Drift is per-claim evidence staleness, not a correctness verdict

**Decision.** Resolves open question Q4. Documentation drift is defined as **"the evidence
supporting this claim has moved"**, evaluated per claim rather than per document, using the
evidence source pointers established in D-005. Three states:

| State | Meaning | How it is determined |
| --- | --- | --- |
| `current` | No commit since the baseline's target revision touched the cited evidence. | Deterministic |
| `unverified` | The cited evidence changed. The claim **may or may not** still hold. | Deterministic |
| `orphaned` | The cited path no longer exists. | Deterministic |

**Context.** The tempting definition — "the documentation is now wrong" — is one Constat cannot
support. Detecting that an approved description no longer matches current behaviour requires
semantic understanding, i.e. AI inference, which would make the headline governance feature the
least trustworthy thing in the product and break product rule 1 on exactly the surface where trust
matters most.

**Consequences.**

- **Drift is a signal, never a verdict.** Reports say "this claim's evidence has changed;
  re-verify", never "this claim is false". Non-negotiable; it is the difference between a reviewer
  trusting the tool and dismissing it.
- Fully deterministic, so it works with no AI provider configured and `unverified` counts are
  directly testable.
- It aggregates into a sentence a reviewer can act on: *"7 of 23 approved claims are unverified
  since baseline v4."*
- **Noise suppression is required, not optional.** Rename-following (`--follow`) and
  whitespace-insensitive comparison (`-w`) must be in from the start. Against a repository with
  Subject A's commit volume, drift without these flags fires on everything and the feature becomes
  noise.
- **Known weakness, must be documented at Session 20:** a business rule changed in a file the
  baseline never cited produces *no* drift signal. Constat under-reports rather than over-reports.
  That is the correct direction to fail, but a pilot will find it and it must be disclosed rather
  than discovered.

**Status.** accepted

---

## D-011 · 2026-11-08 · Apache-2.0, with a DCO on all contributions

**Decision.** Resolves open question Q10. Constat is licensed under Apache License 2.0
(`LICENSE`, `NOTICE`). All contributions require a Developer Certificate of Origin sign-off
(`git commit -s`), documented in `CONTRIBUTING.md` with the DCO 1.1 text in `DCO`.

**Context.** Three factors decided it:

1. *Procurement survivability.* The roadmap has us asking pilot customers in weeks 6–8 what
   procurement and security checks apply. Apache-2.0 is on effectively every enterprise allowlist;
   AGPL is on many deny lists, and for a tool pointed at a customer's private source code an AGPL
   licence invites a legal discussion unrelated to the product.
2. *The patent grant.* MIT offers none. Apache-2.0's explicit grant is what an enterprise reviewer
   looks for and costs nothing to give.
3. *BUSL is premature.* Source-available non-compete licensing is the right tool when there is
   revenue to protect. At zero users it signals paranoia and still fails some allowlists. The real
   risk is obscurity, not cloning.

**Consequences.**

- **Relicensing freedom depends on the copyright position staying clear.** A future commercially
  licensed edition is only possible while contributions are traceable. Accepting a single outside
  pull request without a sign-off would permanently foreclose that option — hence the DCO is in
  place *before* the repository attracts contributors, not after.
- The DCO was chosen over a CLA deliberately: it preserves the same optionality with no paperwork
  and no signing ceremony, which is appropriate for a project with one contributor.
- The copyright holder is recorded as "Emmanuel Padjinou" in `LICENSE` and `NOTICE`. If the work
  should be held by a company rather than an individual, both files need updating before any
  outside contribution is accepted.

**Status.** accepted

---

## D-010 · 2026-11-08 · "Behaviour change" means business rule change

**Decision.** Constat's subject is **business rule change** — not any code change, and not all
externally observable behaviour. Refactors, dependency bumps, build changes, formatting and
infrastructure edits are reported as context but are not the thing Constat claims to explain.

**Context.** Resolves open question Q2. "Any code change" makes Constat a diff viewer; "externally
observable behaviour" still includes performance, UX and operational change that Constat has no
evidence for. Business rules are what product owners, business analysts and engineering leaders
actually argue about, which matches the stated audiences.

**Consequences — the hard part.** Business rules are *not* reliably detectable from a diff. A rule
living in a service-layer `if` statement is invisible to deterministic analysis. Inferring it would
violate product rule 1 (no unsupported certainty). So the MVP needs a deterministic spine of
rule-bearing evidence and must return `unknown` elsewhere.

In the chosen sample repository (D-009) that spine exists and is strong:

> **This table is withdrawn.** It listed three code signals — feature flags, SQL migrations and
> bean validation — as deterministic sources of business rules. Flags were removed by D-034,
> migrations and the remainder by **D-038**. None of them are rules: under D-035 a rule is a
> business statement, and a migration or an annotation is at most *evidence* that one exists.
> Rules now come from a human-declared catalogue.

Classification (Session 08) targets these three first. Everything else is `unknown` until a human
says otherwise. This is a narrower and more defensible MVP than "explain the diff".

**Status.** accepted; the rule-source table withdrawn by D-038

---

## D-009 · 2026-11-08 · Sample subjects are two private repositories, aliased A and B

**Decision.** The primary test subjects are two private repositories belonging to the author,
referred to throughout as:

| Alias | What it is | Scale | Tagging |
| --- | --- | --- | --- |
| **Subject A** | Java/Gradle backend, four modules | 1130 commits, 777 tags | machine-generated build tags, one per build |
| **Subject B** | Mobile application | 444 commits, 11 tags | semver release tags |

The Session 19 cross-repo scenario uses this pair. They are **private**, so they are named only in
a gitignored `SUBJECTS.local.md`; this public repository carries the measurements and properties
the decisions rest on, but not the identities.

**Context.** Resolves open question Q8. The roadmap asks for a small project we own and can safely
analyse. These are owned, local, actively developed, and — critically — the owner knows them well
enough to judge whether Constat's output is *accurate*, which is what prototype validation
requires.

**Consequences.**

- **The two repos version incompatibly.** Subject A uses machine-generated build tags (date plus
  hash, one per build); Subject B uses semver release tags.
  There is no shared version space. This is a gift rather than a problem: it forces product rule 6
  ("release streams are distinct") to be honoured from the start instead of being discovered late.
- **Constat must distinguish release tags from build tags** or drown in 777 of them. Tag selection
  needs to be a deliberate feature, not an afterthought — revisit at Session 04 (revision
  resolution).
- Subject A carries an in-repo architecture decision log. That is a real source for the
  `requirement_ref` provenance type, which anchors Session 18 traceability in something that already
  exists rather than something hypothetical.
- Analysis must respect `.gitignore`: Subject A's build-output directories contain generated
  artefacts and are correctly untracked. Evidence collection reads tracked files only.

**Status.** accepted

---

## D-008 · 2026-11-08 · Report and proposal schemas are versioned from day one

**Decision.** Every stored proposal and rendered report carries a `schema_version`. No backward
compatibility is promised before the MVP ships.

**Context.** Governance data is meant to survive; a stored baseline is useless if we cannot tell
which schema produced it. Versioning is cheap now and expensive to retrofit.

**Consequences.** One extra field everywhere. Migration logic is deferred until a real schema break
occurs.

**Status.** accepted

---

## D-007 · 2026-11-08 · Reviewer identity is asserted, not authenticated

**Decision.** The reviewer recorded on a decision comes from explicit CLI input or configuration, and
is stored as an *asserted* identity. No authentication in the MVP.

**Context.** Authentication is explicitly deferred. A solo-founder prototype has no identity
provider, but "approval is explicit" still requires knowing *who* approved.

**Consequences.** The audit trail is honest about its own weakness: it records a claim of identity,
not proof. This must be stated in the README limitations section (Session 20), because an enterprise
pilot will ask.

**Status.** accepted

---

## D-006 · 2026-11-08 · Baselines are append-only rows with a content hash, not a signed chain

**Decision.** Immutability is implemented as append-only versioned rows plus a content hash per
baseline version, linked to the previous version. No cryptographic signing.

**Context.** Resolves open question Q3. The product rule is "history is durable and traceable", not
"history is tamper-proof against a hostile local user". Signing solves a threat the MVP does not
have.

**Consequences.** A user with direct SQLite access could still edit history. Acceptable locally;
revisit if a pilot raises an audit requirement.

**Status.** accepted

---

## D-005 · 2026-11-08 · Evidence is bounded, but always re-derivable from Git

**Decision.** Diff excerpts are capped per file and per proposal. Every excerpt stores a source
pointer (`rev:path:line-range`) so the complete original can be re-read from Git on demand.

**Context.** Resolves open question Q7. "Diffs become too large or noisy" is a named risk, but
truncating evidence would violate "evidence is inspectable".

**Consequences.** Constat never becomes the sole copy of the evidence. Requires the repository to
remain available at review time — an accepted local-first constraint.

**Status.** accepted

---

## D-004 · 2026-11-08 · The structured proposal is the system of record; Markdown is a view

**Decision.** Reviewer edits apply to the structured proposal. The Markdown report is a rendered
projection and is never parsed back into the model.

**Context.** Resolves open question Q5. Round-tripping Markdown into structured data would lose
provenance, which is the one thing Constat cannot afford to lose.

**Consequences.** The review experience must be good enough to edit structure directly. Rendering is
a pure function and therefore easy to test.

**Status.** accepted

---

## D-003 · 2026-11-08 · AI is optional and isolated behind a provider interface

**Decision.** The deterministic evidence pipeline has no dependency on any AI provider. A null
provider is the default. All AI output is labelled `ai_interpretation`.

**Context.** Avoids recurring API costs before the workflow is validated, keeps the "no unsupported
certainty" rule structurally enforceable, and means the prototype works offline.

**Consequences.** A test asserts the full pipeline produces a valid report with zero
`ai_interpretation` claims when no provider is configured.

**Status.** accepted

---

## D-002 · 2026-11-08 · Python CLI, Git subprocess, Pydantic, SQLite, Markdown, pytest

**Decision.** Adopt the roadmap's technology table unchanged for the first version.

**Context.** The goal is to validate the product workflow, not the infrastructure. These choices are
fast to build, easy to test and need no running services.

**Consequences.** Shelling out to `git` means depending on a `git` binary and parsing its output —
accepted, because reimplementing Git internals is strictly worse. No web UI, so the first users must
be comfortable with a terminal.

**Status.** accepted

---

## D-001 · 2026-11-08 · Local-first, single-repository MVP; defer the platform

**Decision.** The first release proves one complete workflow end to end — select, analyse, propose,
review, baseline, compare — locally, against one Git repository. Dashboard, SaaS, auth, billing,
Kubernetes, Kafka, graph database, multi-agent orchestration and automatic approval are all
deferred.

**Context.** The roadmap's guiding principle: build a small, trustworthy change-governance workflow
first and prove teams value it before investing in a platform. "Overbuilding before validation" is a
named top risk.

**Consequences.** Cross-repository value — the actual differentiator — is only demonstrated at
Session 19, via a scenario spanning two repositories or simulated linked PRs. That demo is therefore
a milestone, not an afterthought.

**Status.** accepted

---

## Open items (not yet decided)

- **Trademark clearance for "Constat"** — the name is chosen (D-013) but **not cleared**. No USPTO,
  EUIPO or INPI search has been run. Needed before the first pilot conversation. See
  [BRAND_NAME_REVIEW.md](BRAND_NAME_REVIEW.md) § 9.
- **Register `tryconstat.com`** — chosen in D-014 and confirmed unregistered on 2026-11-08, but
  **not yet actually registered**. Do this before it is discussed publicly.
- **Unit of a change proposal** (spec Q1) — has a working assumption (one proposal per
  `(repository, base_rev, target_rev)`) but no ratifying decision. Needed by Session 07.
- **Release tag vs build tag discrimination** — surfaced by D-009: Subject A carries 777
  machine-generated build tags. Revision resolution must not treat them as release points. Needed
  by Session 04.
- **Copyright holder: individual or company** — see D-011 consequences.

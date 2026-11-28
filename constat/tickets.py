"""Attributing commits to a ticket.

A ticket's work is expected to be merged onto an integration or release branch
but not yet into mainline (D-031), so the search window is everything
reachable from any ref *except* what mainline already has.

Two attribution sources, in the priority order set by D-030:

1. **A branch whose name encodes the ticket** — `feat/622-prune-dead-tokens`.
   Unambiguous, and independent of commit-message discipline.
2. **Commit-message references** — only about 5% of Subject A's commits carry
   any reference at all, so this finds less than it appears to.

Where a commit was found is recorded. "On `refs/heads/develop`" and "on an
abandoned branch" are different provenance (product rule 3).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from .errors import GitCommandFailed
from .git.adapter import LANDED_TRAILER, Repository, run_git


class Attribution(str, Enum):
    """How a commit was tied to a ticket."""

    BRANCH_NAME = "branch_name"
    COMMIT_MESSAGE = "commit_message"


class TicketStatus(str, Enum):
    """Where a ticket's work was found. Three distinct answers (D-031)."""

    PENDING = "pending"
    """Commits found outside mainline. The expected case: merged, not landed."""

    LANDED = "landed"
    """Commits found, but only in mainline. Already shipped — not "nothing"."""

    NOT_FOUND = "not_found"
    """No commits matched anywhere. The reference matched nothing, which is not
    the same as "this ticket changed nothing"."""


@dataclass(frozen=True)
class TicketCommit:
    sha: str
    subject: str
    attribution: Attribution
    found_on: tuple[str, ...]
    """Refs this commit is reachable from. Evidence, not decoration."""


@dataclass(frozen=True)
class TicketMatch:
    """What a repository knows about a ticket."""

    repository_alias: str
    status: TicketStatus
    commits: tuple[TicketCommit, ...] = ()
    branches: tuple[str, ...] = ()
    """Branches whose name encodes the ticket."""
    claimed_by_another: tuple[tuple[str, str, str], ...] = ()
    """(sha, subject, the other ticket) for commits a named branch carried but
    whose message names a different ticket (CON-121).

    Reported rather than dropped in silence, for the reason every omission in
    this product is: the exclusion is a heuristic, and a commit of this
    ticket's own work that mentions another in passing is excluded too. A gap
    a reader can see is a different thing from one they cannot."""

    excluded_own_commits: tuple[str, ...] = ()
    """Commits Constat itself made, left out of the evidence (CON-75).

    Kept as SHAs rather than a count, so the document can name them and a
    reviewer can check the claim — the same reason evidence points at commits
    at all (product rule 2). Reported rather than silently dropped: every
    other omission in this product states itself, and evidence that quietly
    disagrees with `git log` is worse than evidence with a line of
    explanation."""

    @property
    def commit_count(self) -> int:
        return len(self.commits)


def reference_pattern(reference: str) -> str:
    """A regex matching the reference as a whole token.

    Bare numeric references are the reason this exists: a plain `622` would
    otherwise match `6220` and `1622`. Anchored on non-alphanumeric
    boundaries rather than `\\b`, because `#617` and `ABC-123` both start or
    end on punctuation.
    """
    escaped = re.escape(reference)
    return f"(^|[^0-9A-Za-z]){escaped}([^0-9A-Za-z]|$)"


def branches_naming(repo: Repository, reference: str) -> tuple[str, ...]:
    """Refs whose name contains the reference as a token.

    Matches `feat/622-prune-dead-tokens` for `622`, but not `feat/6220-other`.
    """
    result = run_git(
        ["for-each-ref", "--format=%(refname)", "refs/heads/", "refs/remotes/"],
        cwd=repo.root,
    )
    if result.returncode != 0:
        return ()

    pattern = re.compile(reference_pattern(reference))
    names = (line.strip() for line in result.stdout.split("\n") if line.strip())
    return tuple(sorted(name for name in names if pattern.search(name)))


#: How a commit names a ticket when it names one deliberately: `#632`,
#: `feat/632-…`, `ABC-123`. Narrow on purpose — a message says "30 days" and
#: "22,100 articles" far more often than it names a ticket, and a pattern
#: that guessed there would drop real evidence (CON-121).
NAMES_A_TICKET = re.compile(r"#(\d{2,})|feat/(\d{2,})|\b([A-Z]{2,}-\d+)\b")


def claims_another_ticket(message: str, reference: str) -> str | None:
    """The other ticket this message names, or `None`.

    Branch-name attribution takes everything a branch adds to mainline, which
    is right when the branch was cut from mainline and wrong the moment it was
    cut from an integration branch: it then inherits that branch's unmerged
    work. `feat/630-…`, branched from a `develop` holding 632's work, claimed
    four of 632's commits as 630's evidence — **wrong evidence**, which is
    worse than a wrong summary (product rule 2).

    A commit that says "Merge feat/632-… for 632" is 632's, whatever branch
    carries it. So where the branch says one thing and the commit says
    another, the commit wins.

    **A heuristic, and it is reported rather than applied silently.** A commit
    of this ticket's own work that mentions another ticket in passing — "fixes
    the regression from #612" — is excluded too. Saying so is the difference
    between a gap a reader can see and one they cannot.
    """
    mine = re.compile(reference_pattern(reference))
    for match in NAMES_A_TICKET.finditer(message):
        named = next(group for group in match.groups() if group)
        if not mine.search(named):
            return named
    return None


def claimed_before_this_one(message: str, reference: str) -> str | None:
    """The other ticket a commit found *by message* really belongs to (CON-126).

    The narrower sibling of `claims_another_ticket`, and it has to be narrower
    because the two paths rest on different strength of evidence. A branch
    carries whatever it was cut from, so there any mention of another ticket is
    enough and over-excluding is the accepted cost (D-125). A commit that names
    this ticket is strong evidence, and excluding it on any other mention would
    drop "Fix the crash for #622 / regression from #612" from 622 — the silent
    error D-125 chose against, because under-excluding is visible and
    over-excluding is not.

    Two rules, in order, both read off how people actually write commits:

    1. **The subject naming this ticket settles it.** A subject is where a
       commit says what it is. "Fix #622 and #630 in one pass" belongs to both
       and is kept for both.
    2. **Otherwise, whoever is named first wins.** A message leads with the
       work it does and refers to other tickets afterwards, so a ticket named
       before this one is the one the commit belongs to.

    The two live cases this was found on, both in one repository:

    - `Merge feat/631-… for 631`, whose body explains the half of #631 that
       "#632's drain cannot fix". 631 is named first; 632 is a reference.
    - `Stop offering the owned-article system tag as a followable interest`,
       whose subject names nothing at all and whose body opens "237feed-ai
       #631, the half #632's drain cannot fix". Rule 2 is what catches this
       one, and rule 1 alone would not have.

    Without this, `document 632` returned 631's work and nothing else, and
    rules for 632 would have been anchored to 631's files — wrong evidence,
    which product rule 2 exists to prevent.
    """
    subject = message.split("\n", 1)[0]
    mine = re.compile(reference_pattern(reference))
    if mine.search(subject):
        return None

    for match in NAMES_A_TICKET.finditer(message):
        named = next(group for group in match.groups() if group)
        # The first ticket named anywhere. If it is ours, the commit is ours;
        # if it is somebody else's, this one is a reference in their prose.
        return None if mine.search(named) else named
    return None


def _message(repo: Repository, sha: str) -> str:
    """A commit's subject and body, for attribution only."""
    result = run_git(["show", "-s", "--format=%s%n%b", sha], cwd=repo.root)
    return result.stdout if result.returncode == 0 else ""


def _refs_containing(repo: Repository, sha: str) -> tuple[str, ...]:
    result = run_git(
        ["for-each-ref", "--contains", sha, "--format=%(refname)"], cwd=repo.root
    )
    if result.returncode != 0:
        return ()
    return tuple(sorted(line.strip() for line in result.stdout.split("\n") if line.strip()))


def _log(repo: Repository, args: list[str]) -> list[tuple[str, str, str]]:
    """Commits as (sha, subject, own-marker).

    The third field is the `Constat-Landed` trailer, read through git's own
    trailer support rather than by grepping the message. A trailer has a
    defined syntax and git parses it; a pattern over a commit message is a
    guess about someone else's prose (CON-75).
    """
    result = run_git(
        [
            "log",
            f"--format=%H%x1f%s%x1f%(trailers:key={LANDED_TRAILER},valueonly,separator=%x2c)",
            *args,
        ],
        cwd=repo.root,
    )
    if result.returncode != 0:
        raise GitCommandFailed(
            f"could not search commits in {repo.root}: {result.stderr.strip()}"
        )

    found = []
    for line in result.stdout.split("\n"):
        if "\x1f" not in line:
            continue
        parts = line.split("\x1f")
        sha, subject = parts[0], parts[1]
        own = parts[2].strip() if len(parts) > 2 else ""
        if sha.strip():
            found.append((sha.strip(), subject, own))
    return found


def _partition_own(
    entries: list[tuple[str, str, str]]
) -> tuple[list[tuple[str, str]], list[str]]:
    """Split a log into the team's commits and Constat's own.

    Constat's merge is its own output. Counting it as implementation evidence
    double-counts every file in the branch it merged and credits the team with
    a commit Constat wrote (CON-75)."""
    theirs: list[tuple[str, str]] = []
    ours: list[str] = []
    for sha, subject, own in entries:
        if own:
            ours.append(sha)
        else:
            theirs.append((sha, subject))
    return theirs, ours


def find_ticket_commits(
    repo: Repository, reference: str, mainline: str, alias: str | None = None
) -> TicketMatch:
    """Find commits attributable to `reference` that mainline does not have.

    Returns a match whose status distinguishes "not yet in mainline" from
    "already landed" from "found nothing" (D-031). The three are different
    answers and must not be rendered alike.
    """
    alias = alias or repo.root.name
    pattern = reference_pattern(reference)
    named_branches = branches_naming(repo, reference)

    collected: dict[str, TicketCommit] = {}
    excluded: list[str] = []

    # 1. Branch-name attribution: everything those branches add to mainline,
    #    **except** a commit that names another ticket (CON-121). A branch cut
    #    from an integration branch inherits its unmerged work, and attributing
    #    that to this ticket is wrong evidence rather than a wrong summary.
    # Keyed by sha: a ticket usually has both a local and a remote branch
    # naming it, and the loop below walks each.
    claimed_elsewhere: dict[str, tuple[str, str, str]] = {}
    for branch in named_branches:
        theirs, ours = _partition_own(_log(repo, [branch, "--not", mainline]))
        excluded += ours
        for sha, subject in theirs:
            other = claims_another_ticket(
                _message(repo, sha), reference
            )
            if other is not None:
                claimed_elsewhere[sha] = (sha, subject, other)
                continue
            collected[sha] = TicketCommit(
                sha=sha,
                subject=subject,
                attribution=Attribution.BRANCH_NAME,
                found_on=_refs_containing(repo, sha),
            )

    # 2. Commit-message attribution, across everything mainline lacks.
    theirs, ours = _partition_own(
        _log(repo, ["--all", "--not", mainline, "-E", f"--grep={pattern}"])
    )
    excluded += ours
    for sha, subject in theirs:
        if sha in collected:
            continue
        # The same exclusion as step 1, by the narrower rule (CON-126). The
        # commit named this ticket, so it takes more than a mention to
        # override that — see `claimed_before_this_one` for why the two steps
        # cannot share one rule.
        other = claimed_before_this_one(_message(repo, sha), reference)
        if other is not None:
            claimed_elsewhere.setdefault(sha, (sha, subject, other))
            continue
        collected[sha] = TicketCommit(
            sha=sha,
            subject=subject,
            attribution=Attribution.COMMIT_MESSAGE,
            found_on=_refs_containing(repo, sha),
        )

    own = tuple(sorted(set(excluded)))

    if collected:
        commits = tuple(sorted(collected.values(), key=lambda c: c.sha))
        return TicketMatch(
            repository_alias=alias,
            status=TicketStatus.PENDING,
            commits=commits,
            branches=named_branches,
            excluded_own_commits=own,
            claimed_by_another=tuple(claimed_elsewhere.values()),
        )

    # Nothing ahead of mainline. Distinguish "already landed" from "no such
    # reference" — reporting both as "nothing found" would be misleading.
    landed, landed_own = _partition_own(
        _log(repo, [mainline, "-E", f"--grep={pattern}"])
    )
    own = tuple(sorted(set(excluded) | set(landed_own)))
    # The same grep, so the same exclusion (CON-126). A ticket reported as
    # *landed* on the strength of another ticket's commit is the same wrong
    # answer as a pending one, and it is the worse of the two to find later:
    # "already landed" is what stops anyone looking again.
    for sha, subject in landed:
        other = claimed_before_this_one(_message(repo, sha), reference)
        if other is not None:
            claimed_elsewhere.setdefault(sha, (sha, subject, other))
    landed = [
        (sha, subject) for sha, subject in landed if sha not in claimed_elsewhere
    ]
    if landed:
        return TicketMatch(
            repository_alias=alias,
            status=TicketStatus.LANDED,
            commits=tuple(
                TicketCommit(
                    sha=sha,
                    subject=subject,
                    attribution=Attribution.COMMIT_MESSAGE,
                    found_on=(mainline,),
                )
                for sha, subject in sorted(landed)
            ),
            branches=named_branches,
            excluded_own_commits=own,
            # Reported here too (CON-126). It was omitted on this path only,
            # so an exclusion that changed the answer from "pending with
            # somebody else's commit" to "landed" was invisible — and silence
            # is what CON-121's third property exists to prevent.
            claimed_by_another=tuple(claimed_elsewhere.values()),
            )

    # Constat's own merge is not evidence that a ticket exists either. A
    # reference known only to a commit Constat wrote has not been seen in the
    # team's work, and saying otherwise would make the tool its own witness.
    return TicketMatch(
        repository_alias=alias,
        status=TicketStatus.NOT_FOUND,
        branches=named_branches,
        excluded_own_commits=own,
        claimed_by_another=tuple(claimed_elsewhere.values()),
    )

"""Recording decisions a reviewer wrote in the published target (CON-58, D-106).

The other half of D-105. Reading was implemented there and recorded nothing,
because D-089 said the amendment to D-055 had to land with the mechanism that
enforces it. This is that mechanism, so these tests are as much about what it
refuses as about what it records.

**The boundary D-055 was protecting is not the channel.** It is that a *model*
must not accept. Every decision recorded here exists because a person committed
a line to a repository, and `TestTheBoundaryThatSurvives` holds the MCP surface
to the same absence it always had.

The properties:

1. **An approval in the target becomes a recorded decision**, with the channel
   and what attested to it.
2. **Identity comes from the commit**, never from the file's text, and a line
   nothing can attribute is refused rather than credited to whoever ran the
   command.
3. **Reading twice records once**, enforced by the database rather than by this
   code remembering to look.
4. **A verdict rewritten in a new commit is reported, not applied.** A recorded
   decision is append-only.
5. **One bad line never swallows a good one**, and every refusal is reported
   with what to do about it — silence would leave a reviewer believing their
   decision had landed.

Every test runs against a bare repository on disk, like D-105's: nothing in the
path knows what a host is.
"""

from __future__ import annotations

import sqlite3
import subprocess
from pathlib import Path

import pytest

from constat.cli import EXIT_DECISIONS, EXIT_OK, EXIT_USAGE, main
from constat.operations import open_run, record_read_decisions
from constat.publish.decisions import (
    GENERATED_MARKER,
    file_for,
    folder_for,
    ticket_page_for,
)
from constat.publish import Awaiting
from constat.publish.targets.git_pages import GitPages
from constat.store import Catalogue, Review, RuleProposals, TicketStore, Workspace

from test_acceptance import a_reading, record, register

REFERENCE = "622"
PAGE = "622.md"

#: A ticket page as the renderer writes one. The marker is what tells the
#: target this page is its own rather than a reviewer's (CON-123).
BODY = f"# a page\n\n{GENERATED_MARKER}\n"
BODY_AGAIN = f"# a page, again\n\n{GENERATED_MARKER}\n"


def git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True
    )
    return done.stdout.strip()


@pytest.fixture
def wiki(tmp_path: Path) -> Path:
    """A bare repository standing in for any git documentation target."""
    bare = tmp_path / "wiki.git"
    bare.mkdir()
    subprocess.run(
        ["git", "init", "--bare", "--quiet", "--initial-branch=main", str(bare)],
        check=True,
        capture_output=True,
    )
    return bare


@pytest.fixture
def published(wiki: Path) -> GitPages:
    """The target, published once so every decision file these tests write in
    exists. One file per proposal since CON-122, so the fixture has to name
    the proposals rather than seeding a single page."""
    target = GitPages(str(wiki))
    target.publish(
        REFERENCE,
        f"# Document for {REFERENCE}\n\n- [ ] `#1` a rule\n\n{GENERATED_MARKER}\n",
        awaiting=tuple(_awaiting(str(i)) for i in range(1, 10)) + (_awaiting("R-7"),),
    )
    return target


@pytest.fixture
def workspace(tmp_path: Path):
    """A workspace with a registered repository and ticket 622 open."""
    with Workspace.create(tmp_path / "ws") as ws:
        register(ws, tmp_path)
        yield ws


def a_proposal(workspace, name: str = "daily-limit") -> int:
    return record(workspace, a_reading(name=name))


def decide_in_target(
    tmp_path: Path,
    wiki: Path,
    lines: str,
    *,
    sign: bool = False,
    replace: bool = False,
    who: str = "A Business Reviewer",
) -> str:
    """A reviewer clones, writes decisions and pushes. Returns the commit sha.

    A browser edit on any forge produces the same commit, which is why nothing
    here needs a forge. `replace` rewrites the decisions region instead of
    appending, which is what changing one's mind looks like in a file.
    """
    clone = tmp_path / f"review-{abs(hash((lines, replace, who))) % 100000}"
    subprocess.run(
        ["git", "clone", "--quiet", str(wiki), str(clone)],
        check=True,
        capture_output=True,
    )
    git(clone, "config", "user.name", who)
    git(clone, "config", "user.email", "biz@example.invalid")

    if sign:
        key = tmp_path / "signer"
        if not key.exists():
            subprocess.run(
                ["ssh-keygen", "-t", "ed25519", "-N", "", "-q", "-f", str(key)],
                check=True,
                capture_output=True,
            )
        git(clone, "config", "gpg.format", "ssh")
        git(clone, "config", "user.signingkey", str(key) + ".pub")

    for line in lines.strip("\n").split("\n"):
        # One file per proposal (CON-122): the line goes to the page for the
        # proposal it decides, which is the page the Edit button opens.
        proposal = line.split(":", 1)[0].strip()
        file = _decision_file(clone, proposal)
        file.parent.mkdir(parents=True, exist_ok=True)
        text = file.read_text() if file.exists() else ""
        if replace:
            head, marker, _ = text.partition("## Decisions")
            text = head + marker + "\n\n"
        file.write_text(text + line + "\n")
    git(clone, "add", "-A")
    git(clone, "commit", "--quiet", *(["-S"] if sign else []), "-m", "decide")
    git(clone, "push", "--quiet", "origin", "HEAD")
    return git(clone, "rev-parse", "HEAD")


def _decision_file(clone: Path, proposal: str) -> Path:
    """The page for one proposal, wherever it is and whatever it is called.

    Found by its leading number rather than by an exact path: the filename
    carries the rule's name since CON-125, and the folder carries the
    ticket's state — a reviewer opens whichever page the navigation shows
    them, and so does this.
    """
    for decided in (False, True):
        folder = clone / folder_for(REFERENCE, decided=decided)
        for existing in sorted(folder.glob("*.md")):
            if existing.name.split("-", 1)[0].removesuffix(".md") == proposal:
                return existing
    return clone / file_for(REFERENCE, proposal)


def decisions_of(workspace, proposal_id: int) -> list[dict]:
    return [
        dict(row)
        for row in workspace.execute(
            "SELECT decision, decided_by, attribution, channel, verification, "
            "       source_commit, source_line, rationale "
            "FROM rule_proposal_decision WHERE rule_proposal_id = ? ORDER BY id",
            (proposal_id,),
        )
    ]


# -- recording ----------------------------------------------------------------


class TestAnApprovalIsRecorded:
    def test_it_becomes_an_accepted_rule_in_the_catalogue(
        self, tmp_path, wiki, published, workspace
    ):
        """The amendment to D-055, in one test: nobody typed `rule accept`."""
        proposal_id = a_proposal(workspace)
        decide_in_target(tmp_path, wiki, f"{proposal_id}: approved\n")

        result = record_read_decisions(workspace, REFERENCE, published)

        assert [o.outcome for o in result.outcomes] == ["accepted"]
        assert [r.name for r in Catalogue(workspace).list()] == ["daily-limit"]
        assert RuleProposals(workspace).find(proposal_id).decision == "accepted"

    def test_the_record_says_where_it_was_decided_and_what_attested_to_it(
        self, tmp_path, wiki, published, workspace
    ):
        proposal_id = a_proposal(workspace)
        sha = decide_in_target(tmp_path, wiki, f"{proposal_id}: approved\n")

        record_read_decisions(workspace, REFERENCE, published)

        (stored,) = decisions_of(workspace, proposal_id)
        assert stored["channel"] == "git_pages"
        assert stored["verification"] == "git_commit"
        assert stored["attribution"] == "commit"
        assert stored["source_commit"] == sha
        assert stored["source_line"] is not None

    def test_the_decider_is_the_commit_author_and_not_a_name_in_the_file(
        self, tmp_path, wiki, published, workspace
    ):
        """The template says *do not write your name*, and this is why: a typed
        name is no better than the CLI's unchecked `--by` (D-061). A name
        written anyway is prose, and the commit author is what is recorded."""
        proposal_id = a_proposal(workspace)
        decide_in_target(
            tmp_path,
            wiki,
            f"Signed off by Someone Else\n{proposal_id}: approved\n",
        )

        record_read_decisions(workspace, REFERENCE, published)

        (stored,) = decisions_of(workspace, proposal_id)
        assert stored["decided_by"] == "A Business Reviewer"
        assert "Someone Else" not in str(stored["decided_by"])

    def test_every_display_site_says_the_decision_came_from_the_target(
        self, tmp_path, wiki, published, workspace
    ):
        """One property rather than a string built per site: a decision nobody
        typed at the command line must not render like one that was."""
        proposal_id = a_proposal(workspace)
        decide_in_target(tmp_path, wiki, f"{proposal_id}: approved\n")

        record_read_decisions(workspace, REFERENCE, published)

        described = RuleProposals(workspace).find(proposal_id).decided_by_description
        assert "A Business Reviewer" in described
        assert "documentation target" in described
        assert "git_commit" in described

    def test_a_signed_commit_records_the_state_git_could_actually_check(
        self, tmp_path, wiki, published, workspace
    ):
        """D-105's finding, carried into the record. The signature verifies on
        the signer's machine and reads as unverifiable through a clone Constat
        made, so `signed_unverified` is what is stored — rounding it up would
        claim a check nobody performed."""
        proposal_id = a_proposal(workspace)
        decide_in_target(tmp_path, wiki, f"{proposal_id}: approved\n", sign=True)

        record_read_decisions(workspace, REFERENCE, published)

        (stored,) = decisions_of(workspace, proposal_id)
        assert stored["verification"] == "signed_unverified"


class TestARejectionIsRecorded:
    def test_it_is_recorded_with_the_reviewer_s_reason(
        self, tmp_path, wiki, published, workspace
    ):
        proposal_id = a_proposal(workspace)
        decide_in_target(
            tmp_path,
            wiki,
            f"{proposal_id}: rejected — the limit is per account, not per customer\n",
        )

        result = record_read_decisions(workspace, REFERENCE, published)

        assert [o.outcome for o in result.outcomes] == ["rejected"]
        (stored,) = decisions_of(workspace, proposal_id)
        assert stored["rationale"] == "the limit is per account, not per customer"

    def test_the_catalogue_is_unchanged_because_rejection_means_inconclusive(
        self, tmp_path, wiki, published, workspace
    ):
        """D-036: a rejection does not say the rule is wrong, so there is
        nothing to unwind and nothing to add."""
        proposal_id = a_proposal(workspace)
        decide_in_target(tmp_path, wiki, f"{proposal_id}: rejected\n")

        record_read_decisions(workspace, REFERENCE, published)

        assert Catalogue(workspace).list() == ()
        assert RuleProposals(workspace).find(proposal_id).decision == "rejected"


# -- reading twice -------------------------------------------------------------


class TestItIsIdempotent:
    def test_reading_the_same_target_twice_records_once(
        self, tmp_path, wiki, published, workspace
    ):
        proposal_id = a_proposal(workspace)
        decide_in_target(tmp_path, wiki, f"{proposal_id}: approved\n")

        first = record_read_decisions(workspace, REFERENCE, published)
        second = record_read_decisions(workspace, REFERENCE, published)

        assert [o.outcome for o in first.outcomes] == ["accepted"]
        assert [o.outcome for o in second.outcomes] == ["already"]
        assert len(decisions_of(workspace, proposal_id)) == 1

    def test_a_second_pass_does_not_baseline_a_second_version(
        self, tmp_path, wiki, published, workspace
    ):
        """The consequence that would hurt: a duplicate decision would freeze a
        second identical version of the rule and make `rule history` report a
        revision nobody made."""
        proposal_id = a_proposal(workspace)
        decide_in_target(tmp_path, wiki, f"{proposal_id}: approved\n")

        record_read_decisions(workspace, REFERENCE, published)
        record_read_decisions(workspace, REFERENCE, published)

        assert len(Catalogue(workspace).list()) == 1
        frozen = workspace.execute(
            "SELECT COUNT(*) AS n FROM rule_version"
        ).fetchone()["n"]
        assert frozen == 1

    def test_a_second_pass_reports_what_already_stood(
        self, tmp_path, wiki, published, workspace
    ):
        proposal_id = a_proposal(workspace)
        decide_in_target(tmp_path, wiki, f"{proposal_id}: approved\n")

        record_read_decisions(workspace, REFERENCE, published)
        (outcome,) = record_read_decisions(workspace, REFERENCE, published).outcomes

        assert "accepted" in outcome.detail
        assert "same commit" in outcome.detail

    def test_the_database_refuses_a_duplicate_even_when_nothing_looks_first(
        self, tmp_path, wiki, published, workspace
    ):
        """Idempotence is a constraint, not a check this code remembers to
        make. A future caller that skips the lookup still cannot write twice."""
        proposal_id = a_proposal(workspace)
        proposals = RuleProposals(workspace)
        proposals.decide(
            proposal_id,
            "accepted",
            "A Business Reviewer",
            channel="git_pages",
            source_commit="abc123",
        )

        with pytest.raises(sqlite3.IntegrityError):
            proposals.decide(
                proposal_id,
                "rejected",
                "A Business Reviewer",
                channel="git_pages",
                source_commit="abc123",
            )

    def test_two_command_line_decisions_are_still_allowed(self, workspace):
        """The constraint must not reach the CLI channel. A null source commit
        is distinct from another null in SQLite, which is what keeps changing
        one's mind at the command line possible (D-061)."""
        proposal_id = a_proposal(workspace)
        proposals = RuleProposals(workspace)

        proposals.decide(proposal_id, "rejected", "A Reviewer")
        proposals.decide(proposal_id, "accepted", "A Reviewer")

        assert len(decisions_of(workspace, proposal_id)) == 2


class TestChangingAVerdictLater:
    def test_a_new_commit_with_a_different_verdict_is_reported_not_applied(
        self, tmp_path, wiki, published, workspace
    ):
        """A recorded decision is append-only. Overturning one is `rule
        retire`'s job — a second quiet write would rewrite the record a
        reviewer was shown."""
        proposal_id = a_proposal(workspace)
        decide_in_target(tmp_path, wiki, f"{proposal_id}: approved\n")
        record_read_decisions(workspace, REFERENCE, published)

        decide_in_target(
            tmp_path, wiki, f"{proposal_id}: rejected\n", replace=True
        )
        result = record_read_decisions(workspace, REFERENCE, published)

        assert [o.outcome for o in result.outcomes] == ["refused"]
        assert "already accepted" in result.outcomes[0].detail
        assert RuleProposals(workspace).find(proposal_id).decision == "accepted"
        assert len(decisions_of(workspace, proposal_id)) == 1


# -- what it refuses -----------------------------------------------------------


class TestWhatItRefuses:
    def test_a_rule_citation_is_not_a_rule_proposal(
        self, tmp_path, wiki, published, workspace
    ):
        """`R-7` names a rule in the catalogue; a decision is taken on the
        proposal that would become a version of it. Recording one would have to
        guess which pending reading was meant."""
        a_proposal(workspace)
        decide_in_target(tmp_path, wiki, "R-7: approved\n")

        result = record_read_decisions(workspace, REFERENCE, published)

        assert [o.outcome for o in result.outcomes] == ["refused"]
        assert "rule citation" in result.outcomes[0].detail
        assert Catalogue(workspace).list() == ()

    def test_an_unknown_proposal_id_is_refused(
        self, tmp_path, wiki, published, workspace
    ):
        a_proposal(workspace)
        decide_in_target(tmp_path, wiki, "4321: approved\n")

        result = record_read_decisions(workspace, REFERENCE, published)

        assert [o.outcome for o in result.outcomes] == ["refused"]
        assert "no rule proposal 4321" in result.outcomes[0].detail

    def test_a_proposal_from_another_ticket_is_refused(
        self, tmp_path, wiki, published, workspace
    ):
        """The decision file is per ticket. A line naming another ticket's
        proposal means somebody is looking at the wrong page, and recording it
        would decide something nobody was reading."""
        TicketStore(workspace).add("623")
        other_run = open_run(workspace, "623", "submit_reply")
        elsewhere = RuleProposals(workspace).record(
            other_run, a_reading(name="other-rule"), provider="claude"
        )
        decide_in_target(tmp_path, wiki, f"{elsewhere}: approved\n")

        result = record_read_decisions(workspace, REFERENCE, published)

        assert [o.outcome for o in result.outcomes] == ["refused"]
        assert "belongs to ticket 623" in result.outcomes[0].detail
        assert RuleProposals(workspace).find(elsewhere).decision is None

    def test_one_proposal_decided_twice_in_one_file_refuses_both(
        self, tmp_path, wiki, published, workspace
    ):
        """Two verdicts for one proposal is an ambiguity, and taking whichever
        came first would choose for the reviewer (product rule 1)."""
        proposal_id = a_proposal(workspace)
        decide_in_target(
            tmp_path,
            wiki,
            f"{proposal_id}: approved\n{proposal_id}: rejected\n",
        )

        result = record_read_decisions(workspace, REFERENCE, published)

        assert [o.outcome for o in result.outcomes] == ["refused", "refused"]
        assert "more than once" in result.outcomes[0].detail
        assert RuleProposals(workspace).find(proposal_id).decision is None

    def test_a_proposal_already_decided_at_the_command_line_is_refused(
        self, tmp_path, wiki, published, workspace
    ):
        proposal_id = a_proposal(workspace)
        Review(workspace).accept(proposal_id, decided_by="Someone At A Terminal")
        decide_in_target(tmp_path, wiki, f"{proposal_id}: rejected\n")

        result = record_read_decisions(workspace, REFERENCE, published)

        assert [o.outcome for o in result.outcomes] == ["refused"]
        assert "already accepted" in result.outcomes[0].detail
        assert "Someone At A Terminal" in result.outcomes[0].detail

    def test_a_bad_line_does_not_swallow_a_good_one(
        self, tmp_path, wiki, published, workspace
    ):
        """Stopping at the first refusal would make one typo discard decisions
        that were perfectly readable."""
        first = a_proposal(workspace, name="first-rule")
        second = a_proposal(workspace, name="second-rule")
        decide_in_target(
            tmp_path,
            wiki,
            f"R-7: approved\n{first}: approved\n9999: rejected\n{second}: rejected\n",
        )

        result = record_read_decisions(workspace, REFERENCE, published)

        # In proposal order, not written order: since CON-122 each verdict
        # lives in its own file, and the read walks the folder by proposal id
        # with non-numeric names last.
        assert [o.outcome for o in result.outcomes] == [
            "accepted",
            "rejected",
            "refused",
            "refused",
        ]
        assert [r.name for r in Catalogue(workspace).list()] == ["first-rule"]

    def test_an_unreadable_line_leaves_the_pass_incomplete(
        self, tmp_path, wiki, published, workspace
    ):
        """Even with every readable line recorded. Somebody wrote `1: aproved`
        meaning to decide, and Constat holds no decision for it — reporting
        success would leave them believing it had landed (D-041)."""
        proposal_id = a_proposal(workspace)
        decide_in_target(
            tmp_path, wiki, f"{proposal_id}: approved\n7: aproved\n"
        )

        result = record_read_decisions(workspace, REFERENCE, published)

        assert [o.outcome for o in result.outcomes] == ["accepted"]
        assert result.read.unreadable
        assert result.unrecorded

    def test_a_file_nobody_has_written_in_records_nothing(
        self, published, workspace
    ):
        a_proposal(workspace)

        result = record_read_decisions(workspace, REFERENCE, published)

        assert result.outcomes == ()
        assert result.read.present
        assert not result.unrecorded


# -- the schema -----------------------------------------------------------------


class TestTheMigration:
    """Schema 23 on a workspace that already holds decisions.

    `tests/test_releases.py` compares a migrated workspace's *shape* against a
    fresh one, which catches a column added in one place and not the other.
    These are about the rows: an existing decision has to keep meaning what it
    meant, and the migrated table has to actually work.
    """

    def _rewound(self, tmp_path: Path) -> Path:
        from helpers import rewind_workspace

        home = tmp_path / "old"
        with Workspace.create(home) as ws:
            register(ws, tmp_path)
            proposal_id = record(ws, a_reading())
            Review(ws).accept(proposal_id, decided_by="Someone", attribution="stated")
        rewind_workspace(home / "workspace.db", 22)
        return home

    def test_a_decision_taken_before_this_version_reads_as_the_cli_channel(
        self, tmp_path: Path
    ):
        """A back-fill of fact, not of guesswork. Until schema 23 there was one
        way to decide and `--by` was never checked by anything, so `cli` /
        `asserted` restates what the row already meant."""
        home = self._rewound(tmp_path)

        with Workspace.open(home) as ws:
            (stored,) = decisions_of(ws, 1)

        assert stored["channel"] == "cli"
        assert stored["verification"] == "asserted"
        assert stored["attribution"] == "stated"
        assert stored["source_commit"] is None

    def test_the_uniqueness_survives_the_migration(self, tmp_path: Path):
        """The migration has to produce a working constraint, not just the
        columns. `ALTER TABLE` cannot add a unique constraint inline, so this
        is the half a migration is most likely to leave out."""
        home = self._rewound(tmp_path)

        with Workspace.open(home) as ws:
            second = record(ws, a_reading(name="another-rule"))
            proposals = RuleProposals(ws)
            proposals.decide(
                second,
                "accepted",
                "A Business Reviewer",
                channel="git_pages",
                source_commit="abc123",
            )

            with pytest.raises(sqlite3.IntegrityError):
                proposals.decide(
                    second,
                    "rejected",
                    "A Business Reviewer",
                    channel="git_pages",
                    source_commit="abc123",
                )

    def test_recording_from_a_target_works_on_a_migrated_workspace(
        self, tmp_path, wiki, published
    ):
        home = self._rewound(tmp_path)
        with Workspace.open(home) as ws:
            second = record(ws, a_reading(name="another-rule"))
        decide_in_target(tmp_path, wiki, f"{second}: approved\n")

        with Workspace.open(home) as ws:
            result = record_read_decisions(ws, REFERENCE, published)

            assert [o.outcome for o in result.outcomes] == ["accepted"]
            assert RuleProposals(ws).find(second).decided_channel == "git_pages"


# -- the boundary D-055 was protecting ----------------------------------------


class TestTheBoundaryThatSurvives:
    def test_no_tool_on_the_mcp_surface_can_accept_or_reject(self, tmp_path):
        """D-055 amended, not weakened. The objection was never the channel —
        it was that a model must not accept (D-089). An approval committed by a
        person is a human decision that happened elsewhere; a tool call is not,
        whatever it is named."""
        pytest.importorskip("mcp")
        from constat.mcp import build_server

        home = str(tmp_path / "ws")
        main(["--workspace", home, "init", "--reader", "mcp"])
        server = build_server(home)

        names = {tool.name for tool in server._tool_manager.list_tools()}
        assert not {n for n in names if "accept" in n or "reject" in n}

    def test_a_line_git_cannot_attribute_is_refused(
        self, tmp_path, wiki, published, workspace
    ):
        """No attested decider, no decision. Crediting an unattributable line
        to whoever ran the command would put the CLI's unchecked name on a
        channel whose whole claim is that it does better."""
        from dataclasses import replace as replace_field

        from constat.publish.decisions import DecisionLine, DecisionsRead

        proposal_id = a_proposal(workspace)
        line = DecisionLine(
            reference=str(proposal_id), verdict="approved", reason=None, line_no=1
        )

        class Uncommitted:
            def read_decisions(self, reference):
                return DecisionsRead(
                    reference=reference,
                    location="somewhere",
                    decisions=(replace_field(line, decided_by=None, commit=None),),
                )

        result = record_read_decisions(workspace, REFERENCE, Uncommitted())

        assert [o.outcome for o in result.outcomes] == ["refused"]
        assert "who wrote this line" in result.outcomes[0].detail
        assert RuleProposals(workspace).find(proposal_id).decision is None


# -- the command line ----------------------------------------------------------


class TestTheCommandLine:
    @pytest.fixture
    def home(self, tmp_path: Path) -> str:
        ws = str(tmp_path / "ws")
        main(["--workspace", ws, "init", "--reader", "mcp"])
        with Workspace.open(ws) as workspace:
            register(workspace, tmp_path)
            record(workspace, a_reading())
        return ws

    def _publish(self, home: str, wiki: Path, *flags: str) -> int:
        return main(
            [
                "--workspace",
                home,
                "review",
                REFERENCE,
                "--target",
                str(wiki),
                *flags,
            ]
        )

    def test_recording_from_the_target_exits_zero_and_says_what_it_did(
        self, tmp_path, wiki, published, home, capsys
    ):
        decide_in_target(tmp_path, wiki, "1: approved\n")

        code = self._publish(home, wiki, "--record-decisions")

        out = capsys.readouterr().out
        assert code == EXIT_OK
        assert "1 decision(s) recorded" in out
        assert "A Business Reviewer" in out
        with Workspace.open(home) as ws:
            assert RuleProposals(ws).find(1).decision == "accepted"

    def test_recording_refreshes_the_catalogue_page(
        self, tmp_path, wiki, published, home, capsys
    ):
        """CON-107. Recording accepts rules, so the catalogue changed.

        Leaving the record page stale would publish a catalogue that
        disagrees with the decisions just read from the target it was
        published to — the two pages contradicting each other on the same
        remote.
        """
        decide_in_target(tmp_path, wiki, "1: approved\n")

        self._publish(home, wiki, "--record-decisions")

        assert "catalogue:" in capsys.readouterr().out
        clone = tmp_path / "after-recording"
        git(tmp_path, "clone", "--quiet", str(wiki), str(clone))
        assert (clone / "status.md").exists()

    def test_a_refusal_exits_non_zero_so_a_script_cannot_miss_it(
        self, tmp_path, wiki, published, home, capsys
    ):
        decide_in_target(tmp_path, wiki, "R-7: approved\n")

        code = self._publish(home, wiki, "--record-decisions")

        assert code == EXIT_DECISIONS
        assert "could NOT be recorded" in capsys.readouterr().out

    def test_reading_still_records_nothing(
        self, tmp_path, wiki, published, home, capsys
    ):
        """The reporting path is what a reviewer uses to see what Constat read
        before anything acts on it, so it must stay inert."""
        decide_in_target(tmp_path, wiki, "1: approved\n")

        code = self._publish(home, wiki, "--read-decisions")

        assert code == EXIT_OK
        assert "Nothing here is recorded" in capsys.readouterr().out
        with Workspace.open(home) as ws:
            assert RuleProposals(ws).find(1).decision is None

    def test_asking_for_both_at_once_refuses(self, wiki, published, home, capsys):
        """One flag promises it records nothing and the other records. There is
        no sensible union, and one of the two guesses writes to the
        catalogue."""
        code = self._publish(home, wiki, "--read-decisions", "--record-decisions")

        assert code == EXIT_USAGE
        assert "Pick one" in capsys.readouterr().err

    def test_the_audit_view_says_the_decision_was_not_made_at_a_terminal(
        self, tmp_path, wiki, published, home, capsys
    ):
        """`rule history` is the audit view, and it is where rendering a
        committed decision like a typed `--by` string would hide exactly the
        difference the record exists to keep (product rule 3)."""
        decide_in_target(tmp_path, wiki, "1: approved\n")
        self._publish(home, wiki, "--record-decisions")
        capsys.readouterr()

        main(["--workspace", home, "rule", "show", "R-1", "--history"])

        out = capsys.readouterr().out
        assert "accepted by A Business Reviewer" in out
        assert "decided in the documentation target" in out
        assert "git_commit" in out

    def test_recording_twice_from_the_command_line_is_safe(
        self, tmp_path, wiki, published, home, capsys
    ):
        decide_in_target(tmp_path, wiki, "1: approved\n")
        self._publish(home, wiki, "--record-decisions")
        capsys.readouterr()

        code = self._publish(home, wiki, "--record-decisions")

        out = capsys.readouterr().out
        assert code == EXIT_OK
        assert "already recorded" in out
        assert "Reading a target twice is safe" in out


def _awaiting(
    id: str,
    previous: str | None = None,
    examples: tuple[tuple[str, str], ...] = (),
    messages: tuple[str, ...] = (),
) -> Awaiting:
    return Awaiting(
        id=id,
        name=f"rule-{id}",
        statement=f"A statement for {id}.",
        previous=previous,
        examples=examples,
        messages=messages,
    )


class TestAPagePerProposal:
    """One decisions file per proposal, seeded once and never written again
    (CON-122).

    The expectation this came from: *I would expect to be able to decide on
    every rule change individually.* CON-115 put a prompt per proposal into
    the ticket's one file, which made the ids visible but left the unit of
    editing the ticket — on a wiki, one Edit button for every rule at once.

    A file per proposal makes the page the unit: its own URL, its own history,
    its own commit. It also restores D-105's promise literally — a file is
    created when its proposal appears and never touched afterwards — which the
    ticket-wide file could only keep by appending.
    """

    def _file(self, tmp_path: Path, wiki: Path, name: str, proposal: str) -> str:
        clone = tmp_path / name
        git(tmp_path, "clone", "--quiet", str(wiki), str(clone))
        return _decision_file(clone, proposal).read_text()

    def test_each_undecided_proposal_gets_its_own_file(self, tmp_path, wiki):
        target = GitPages(str(wiki))

        target.publish(
            REFERENCE, BODY,
            awaiting=(_awaiting("1"), _awaiting("2")),
        )

        clone = tmp_path / "per-proposal"
        git(tmp_path, "clone", "--quiet", str(wiki), str(clone))
        folder = clone / folder_for(REFERENCE)
        # The name is in the filename (CON-125), because a wiki's navigation
        # shows filenames and a tree of bare numbers says nothing about what
        # is waiting.
        assert sorted(f.name for f in folder.glob("*.md")) == [
            "1-rule-1.md", "2-rule-2.md"
        ]

    def test_the_file_asks_for_one_verdict_and_names_the_proposal(
        self, tmp_path, wiki
    ):
        GitPages(str(wiki)).publish(
            REFERENCE, BODY, awaiting=(_awaiting("7"),)
        )

        body = self._file(tmp_path, wiki, "one", "7")
        assert body.startswith("# 7 — rule-7")
        # The worked example uses this proposal's own id, not a
        # stranger's: a reviewer copies the line below it.
        assert "    7: rejected" in body
        assert body.endswith("## Decisions\n\n7: \n")

    def test_an_unanswered_file_is_not_a_refusal(self, tmp_path, wiki):
        """Or every proposal nobody had reached yet would come back as one."""
        target = GitPages(str(wiki))
        target.publish(
            REFERENCE, BODY,
            awaiting=(_awaiting("1"), _awaiting("2")),
        )

        read = target.read_decisions(REFERENCE)

        assert read.decisions == ()
        assert read.unreadable == ()

    def test_a_reviewers_own_file_is_never_rewritten(self, tmp_path, wiki):
        """The promise D-105 made, kept while the queue keeps growing."""
        target = GitPages(str(wiki))
        target.publish(REFERENCE, BODY, awaiting=(_awaiting("1"),))
        decide_in_target(tmp_path, wiki, "1: approved — mine\n")

        target.publish(
            REFERENCE, BODY_AGAIN,
            awaiting=(_awaiting("1"), _awaiting("2")),
        )

        assert "1: approved — mine" in self._file(tmp_path, wiki, "kept-1", "1")
        assert self._file(tmp_path, wiki, "kept-2", "2").endswith("2: \n")

    def test_republishing_adds_no_second_prompt(self, tmp_path, wiki):
        target = GitPages(str(wiki))
        target.publish(REFERENCE, BODY, awaiting=(_awaiting("1"),))
        decide_in_target(tmp_path, wiki, "1: approved\n")

        target.publish(REFERENCE, BODY, awaiting=(_awaiting("1"),))

        body = self._file(tmp_path, wiki, "once", "1")
        assert body.count("\n1: \n") == 1

    def test_a_generated_page_is_prompted_for_nothing(self, tmp_path, wiki):
        """It has no proposals and no decisions file at all (D-117)."""
        target = GitPages(str(wiki))

        target.publish("index", "# index\n", awaiting=(_awaiting("1"),))

        clone = tmp_path / "generated"
        git(tmp_path, "clone", "--quiet", str(wiki), str(clone))
        assert not (clone / "decisions" / "to-review" / "index").exists()
        assert not (clone / "decisions" / "reviewed" / "index").exists()

    def test_a_revision_shows_both_statements(self, tmp_path, wiki):
        """"Is this a change, and is the change right" is the reviewer's whole
        question, and the new statement alone cannot answer it."""
        GitPages(str(wiki)).publish(
            REFERENCE, BODY,
            awaiting=(_awaiting("7", previous="The old statement."),),
        )

        body = self._file(tmp_path, wiki, "revision", "7")
        assert "It said: The old statement." in body
        assert "**It would now say:** A statement for 7." in body

    def test_a_new_rule_says_so_rather_than_showing_an_empty_before(
        self, tmp_path, wiki
    ):
        GitPages(str(wiki)).publish(
            REFERENCE, BODY, awaiting=(_awaiting("7"),)
        )

        body = self._file(tmp_path, wiki, "new", "7")
        assert "**It says:** A statement for 7." in body
        assert "It said:" not in body

    def test_the_examples_reach_the_page_the_verdict_is_written_on(
        self, tmp_path, wiki
    ):
        """Asked for in those words: *I do not see example for rules in the
        decision.* They were stored since CON-80 and shown by `rule
        proposals`, and the one page where a reviewer has to judge the rule
        did not carry them. A statement is one sentence; the example is the
        case that says whether you agree with it."""
        GitPages(str(wiki)).publish(
            REFERENCE, BODY,
            awaiting=(
                _awaiting(
                    "7",
                    examples=(
                        ("An upload of 64 MB", "Refused, and nothing is processed"),
                        ("An upload of 2 MB", "Accepted"),
                    ),
                ),
            ),
        )

        body = self._file(tmp_path, wiki, "examples", "7")
        assert "| In this situation | This happens |" in body
        assert "| An upload of 64 MB | Refused, and nothing is processed |" in body
        assert "| An upload of 2 MB | Accepted |" in body

    def test_the_messages_reach_the_page_the_verdict_is_written_on(
        self, tmp_path, wiki
    ):
        """CON-133, and the CON-127 argument one field over — on the sharper
        case. A reviewer can be unsure whether a limit is really enforced;
        they are never unsure whether the screen says what the catalogue
        claims it says. Approving "the user is told why" without the words is
        approving a claim whose evidence is on another page."""
        GitPages(str(wiki)).publish(
            REFERENCE, BODY,
            awaiting=(
                _awaiting(
                    "7",
                    messages=(
                        "That file is too large to upload.",
                        "A transfer above your daily limit was refused.",
                    ),
                ),
            ),
        )

        body = self._file(tmp_path, wiki, "messages", "7")
        assert "**The user is shown these exact words:**" in body
        assert "> That file is too large to upload." in body
        assert "> A transfer above your daily limit was refused." in body

    def test_a_proposal_with_no_messages_shows_no_quotation(
        self, tmp_path, wiki
    ):
        """An empty heading would read as "this rule shows the user nothing",
        which is a claim. Absent says nothing."""
        GitPages(str(wiki)).publish(
            REFERENCE, BODY, awaiting=(_awaiting("7"),)
        )

        body = self._file(tmp_path, wiki, "no-messages", "7")
        assert "exact words" not in body

    def test_a_message_that_looks_like_a_verdict_is_not_read_as_one(
        self, tmp_path, wiki
    ):
        """The case that makes a blockquote the right rendering rather than a
        stylistic choice.

        `parse` reads a decision **wherever it appears**, not only below the
        `## Decisions` heading — only *unreadable* lines are confined to the
        reviewer's region. A message is verbatim product text and may say
        anything, so a string that happens to read `7: approved` would
        otherwise arrive as a verdict nobody gave. `DECISION_LINE` is anchored
        and cannot match a line beginning `>`, which is what makes the
        quotation safe where a bare line would not be.
        """
        target = GitPages(str(wiki))
        target.publish(
            REFERENCE, BODY,
            awaiting=(
                _awaiting("7", messages=("7: approved", "8: rejected — fine")),
            ),
        )

        read = target.read_decisions(REFERENCE)

        assert read.decisions == ()
        assert read.unreadable == ()

    def test_a_newline_in_a_message_stays_inside_the_quotation(
        self, tmp_path, wiki
    ):
        """Real product text wraps. A bare second line would escape the
        blockquote, and under the test above that is not cosmetic: an escaped
        line is a line `parse` reads."""
        target = GitPages(str(wiki))
        target.publish(
            REFERENCE, BODY,
            awaiting=(_awaiting("7", messages=("First line.\n7: approved",)),),
        )

        body = self._file(tmp_path, wiki, "newline", "7")
        assert "> First line." in body
        assert "> 7: approved" in body

        read = target.read_decisions(REFERENCE)
        assert read.decisions == ()

    def test_a_proposal_with_no_examples_shows_no_table(self, tmp_path, wiki):
        """An empty table heading would read as "there are no cases", which is
        a claim. Absent says nothing, which is the honest answer."""
        GitPages(str(wiki)).publish(
            REFERENCE, BODY, awaiting=(_awaiting("7"),)
        )

        body = self._file(tmp_path, wiki, "no-examples", "7")
        assert "In this situation" not in body

    def test_a_pipe_in_an_example_does_not_break_the_table(
        self, tmp_path, wiki
    ):
        """A statement is free text written by a model, and a pipe would split
        the row into the wrong columns."""
        GitPages(str(wiki)).publish(
            REFERENCE, BODY,
            awaiting=(
                _awaiting("7", examples=(("A | B", "C"),)),
            ),
        )

        body = self._file(tmp_path, wiki, "pipe", "7")
        assert r"| A \| B | C |" in body

    def test_the_examples_are_not_read_back_as_verdicts(self, tmp_path, wiki):
        """They sit above the `## Decisions` heading, which is what keeps
        everything Constat writes out of the results."""
        target = GitPages(str(wiki))
        target.publish(
            REFERENCE, BODY,
            awaiting=(
                _awaiting("7", examples=(("7: approved", "8: rejected"),)),
            ),
        )

        read = target.read_decisions(REFERENCE)

        assert read.decisions == ()
        assert read.unreadable == ()

    def test_the_context_is_never_read_as_a_verdict(self, tmp_path, wiki):
        """It sits above the `## Decisions` marker, which `parse` does not
        scan — the mechanism that keeps the instructions out of the results."""
        target = GitPages(str(wiki))
        target.publish(
            REFERENCE, BODY,
            awaiting=(_awaiting("7", previous="The old statement."),),
        )

        read = target.read_decisions(REFERENCE)

        assert read.decisions == ()
        assert read.unreadable == ()

    def test_the_file_this_replaced_is_still_read(self, tmp_path, wiki):
        """A target published before CON-122 holds `decisions/<REF>.md`, and
        it may already carry verdicts nobody has recorded. Constat neither
        rewrites nor deletes it, and keeps reading it: a reader that stopped
        looking would drop a decision somebody believes they made."""
        target = GitPages(str(wiki))
        target.publish(REFERENCE, BODY, awaiting=(_awaiting("1"),))

        clone = tmp_path / "legacy"
        git(tmp_path, "clone", "--quiet", str(wiki), str(clone))
        git(clone, "config", "user.name", "An Earlier Reviewer")
        git(clone, "config", "user.email", "biz@example.invalid")
        (clone / "decisions" / f"{REFERENCE}.md").write_text(
            "## Decisions\n\n4: approved — written before the move\n"
        )
        git(clone, "add", "-A")
        git(clone, "commit", "--quiet", "-m", "an older verdict")
        git(clone, "push", "--quiet", "origin", "HEAD")

        read = target.read_decisions(REFERENCE)

        assert [(d.reference, d.verdict) for d in read.decisions] == [
            ("4", "approved")
        ]
        assert read.decisions[0].decided_by == "An Earlier Reviewer"

    def test_publishing_leaves_the_file_this_replaced_alone(
        self, tmp_path, wiki
    ):
        """It holds verdicts that may not have been recorded, and nothing
        Constat writes lands on its path any more: the ticket page is in a
        state folder (CON-125). So it is read and never touched."""
        target = GitPages(str(wiki))
        clone = tmp_path / "legacy-left-alone"
        git(tmp_path, "clone", "--quiet", str(wiki), str(clone))
        git(clone, "config", "user.name", "An Earlier Reviewer")
        git(clone, "config", "user.email", "biz@example.invalid")
        legacy = clone / "decisions" / f"{REFERENCE}.md"
        legacy.parent.mkdir(parents=True, exist_ok=True)
        legacy.write_text("## Decisions\n\n4: approved — mine\n")
        git(clone, "add", "-A")
        git(clone, "commit", "--quiet", "-m", "an older verdict")
        git(clone, "push", "--quiet", "origin", "HEAD")

        target.publish(REFERENCE, BODY, awaiting=(_awaiting("1"),))

        after = tmp_path / "legacy-after"
        git(tmp_path, "clone", "--quiet", str(wiki), str(after))
        assert (after / "decisions" / f"{REFERENCE}.md").read_text() == (
            "## Decisions\n\n4: approved — mine\n"
        )

    def test_a_hand_written_page_at_the_tickets_path_refuses(
        self, tmp_path, wiki
    ):
        """Nothing has ever put a reviewer's file there, and the guard stays
        anyway: the cost of being wrong is a decision somebody believes they
        made, and the cost of the check is a string comparison."""
        from constat.errors import PublishFailed

        target = GitPages(str(wiki))
        clone = tmp_path / "hand-written"
        git(tmp_path, "clone", "--quiet", str(wiki), str(clone))
        git(clone, "config", "user.name", "Somebody")
        git(clone, "config", "user.email", "biz@example.invalid")
        page = clone / ticket_page_for(REFERENCE)
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text("## Decisions\n\n4: approved — mine\n")
        git(clone, "add", "-A")
        git(clone, "commit", "--quiet", "-m", "by hand")
        git(clone, "push", "--quiet", "origin", "HEAD")

        with pytest.raises(PublishFailed) as raised:
            target.publish(REFERENCE, BODY, awaiting=(_awaiting("1"),))

        assert "--record-decisions" in str(raised.value)
        assert "Nothing has been published" in str(raised.value)

    def test_a_credential_in_an_example_cannot_reach_the_page(
        self, tmp_path, wiki, workspace
    ):
        """The CON-123 defect, one field earlier. An example travels to the
        target as `Awaiting` data the target renders itself, so the scan has
        to read it from the moment it is carried — not after someone finds out
        it was not."""
        from constat.ai.scanning import PublicationRefused
        from constat.operations import publish_document

        from constat.models import Example

        reading = a_reading(name="leaky-example")
        record(
            workspace,
            reading.model_copy(
                update={
                    "examples": (
                        Example(
                            situation=(
                                "A request carrying "
                                "ghp_01234567890123456789012345678901234567"
                            ),
                            outcome="Accepted",
                        ),
                    )
                }
            ),
        )

        with pytest.raises(PublicationRefused):
            publish_document(workspace, REFERENCE, GitPages(str(wiki)))

    def test_a_credential_in_a_message_cannot_reach_the_page(
        self, tmp_path, wiki, workspace
    ):
        """The same defect a third time, on the field most likely to carry one.

        D-082 exempts a message from the **code-leakage** gate, because real
        product text contains file names and error codes and refusing those
        would corrupt the one field whose whole value is being verbatim. That
        exemption is about D-066 and nothing else: a credential quoted inside
        an error string is still a credential leaving the machine, and this is
        the route it would leave by.
        """
        from constat.ai.scanning import PublicationRefused
        from constat.operations import publish_document

        from constat.models import Message

        reading = a_reading(name="leaky-message")
        record(
            workspace,
            reading.model_copy(
                update={
                    "messages": (
                        Message(
                            text=(
                                "Upload failed. Retry with token "
                                "ghp_01234567890123456789012345678901234567"
                            ),
                        ),
                    )
                }
            ),
        )

        with pytest.raises(PublicationRefused):
            publish_document(workspace, REFERENCE, GitPages(str(wiki)))

    def test_a_message_naming_a_file_still_publishes(
        self, tmp_path, wiki, workspace
    ):
        """The other direction, which matters more than the refusal.

        D-082's exemption has to still hold: `Could not read render.ts` is
        real product text, it trips the code-leakage gate, and refusing it
        would leave a reviewer with a tidied approximation — worse than
        nothing, because it still looks like evidence.
        """
        from constat.operations import publish_document

        from constat.models import Message

        reading = a_reading(name="a-file-is-named")
        record(
            workspace,
            reading.model_copy(
                update={
                    "messages": (Message(text="Could not read render.ts"),)
                }
            ),
        )

        result = publish_document(workspace, REFERENCE, GitPages(str(wiki)))

        assert result.ref is not None

    def test_two_proposals_are_decided_in_two_commits(self, tmp_path, wiki):
        """What a decision per rule means in history: the commit carrying a
        verdict touches that proposal's page and no other."""
        target = GitPages(str(wiki))
        target.publish(
            REFERENCE, BODY,
            awaiting=(_awaiting("1"), _awaiting("2")),
        )

        decide_in_target(tmp_path, wiki, "1: approved\n")
        decide_in_target(tmp_path, wiki, "2: rejected — not settled\n")

        read = target.read_decisions(REFERENCE)
        assert [(d.reference, d.verdict) for d in read.decisions] == [
            ("1", "approved"), ("2", "rejected")
        ]
        assert len({d.commit for d in read.decisions}) == 2

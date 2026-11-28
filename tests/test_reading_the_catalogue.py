"""The catalogue can be read over MCP without a document run (CON-129).

From the question *"can we implement the actions which cannot be used through
mcp as skills?"* — answered no. A skill is one vendor's instruction format
where MCP is the protocol (D-045), and D-055's absence of an `accept` tool is
enforceable only *as a tool list*: a skill telling a model to run
`constat rule accept 1` with the shell it already has is the same act with a
weaker guard.

Asking it exposed that "not on MCP" had been covering three unrelated reasons,
and only one of them is a principle:

1. **A person must decide** — `rule accept`, `reject`, `retire`. Never
   exposed, by any mechanism.
2. **It writes outside the workspace** — `review`, `publish` (D-058).
3. **Nobody got round to it** — everything read-only.

These tools are the third group. The gap was narrower than it first looked:
`get_payload` already carries the catalogue (D-098), so a reading sees it
*during* a document run. Outside one, an agent asked "what do we already say
about retention" had no way to find out, and a reading that cannot see the
catalogue proposes duplicates (D-050).

Five properties carry these tests:

1. **No run needed.** The catalogue reads without gathering anything.
2. **Accepted rules only.** An undecided proposal is not in it — the queue is
   `list_rule_proposals`, and nothing here can be decided.
3. **Absent is not empty.** An unknown citation says there is no such rule; an
   area with no rules says so without claiming the area has none.
4. **It is a front door, so it is gated.** A credential in an accepted rule's
   statement refuses rather than being returned — the hole D-045 named when it
   chose MCP, and the defect CON-123 shipped twice by adding a field without
   the scan.
5. **It writes nothing**, not even a run row.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from constat.errors import PayloadRefused
from constat.mcp import EXPOSED_TOOLS, FORBIDDEN_TOOLS, build_server
from constat.operations import read_catalogue, read_rule
from constat.store import Review, Workspace

from test_acceptance import a_reading, record, register
from test_runs import distinct_subject


AWS_KEY = "AKIA" + "IOSFODNN7EXAMPLE"


@pytest.fixture
def workspace(tmp_path: Path):
    with Workspace.create(tmp_path / "ws") as ws:
        register(ws, tmp_path)
        yield ws


def _accept(workspace, area: str | None = None, **kwargs) -> int:
    """An accepted rule. `a_reading` files nothing under an area, and an area
    is free text frozen on each accepted version (D-079), so it is set here."""
    reading = a_reading(**kwargs)
    if area is not None:
        reading = reading.model_copy(update={"area": area})
    proposal = record(workspace, reading)
    Review(workspace).accept(proposal, decided_by="a person")
    return proposal


# -- it reads without a run ----------------------------------------------------


class TestReadingWithoutADocumentRun:
    def test_an_accepted_rule_is_there(self, workspace) -> None:
        _accept(workspace)

        found = read_catalogue(workspace)

        assert [r["name"] for r in found.rules] == ["daily-limit"]

    def test_the_areas_come_with_it(self, workspace) -> None:
        """So an agent can narrow without guessing an area name."""
        _accept(workspace, area="payments")

        found = read_catalogue(workspace)

        assert found.areas == ("payments",)

    def test_an_area_narrows_it(self, workspace) -> None:
        _accept(workspace, name="first-rule", area="payments")
        _accept(workspace, name="second-rule", area="reporting")

        found = read_catalogue(workspace, area="payments")

        assert [r["name"] for r in found.rules] == ["first-rule"]

    def test_an_area_name_is_matched_case_insensitively(self, workspace) -> None:
        """An area is free text frozen on each accepted version (D-079), so an
        agent retyping it from a page gets the capitalisation it was shown."""
        _accept(workspace, area="article retention")

        assert read_catalogue(workspace, area="Article Retention").rules


# -- accepted rules only -------------------------------------------------------


class TestItShowsOnlyWhatWasAccepted:
    def test_an_undecided_proposal_is_absent(self, workspace) -> None:
        """The whole point of the separation. A proposal carries no authority
        (D-036, D-037), and a tool that returned both would invite a reading
        to treat its own output as the catalogue."""
        record(workspace, a_reading(name="not-yet-decided"))

        found = read_catalogue(workspace)

        assert found.rules == ()

    def test_an_empty_catalogue_is_not_a_claim_about_the_product(
        self, workspace
    ) -> None:
        found = read_catalogue(workspace)

        assert found.rules == ()
        assert found.areas == ()


# -- absent is not empty -------------------------------------------------------


class TestAbsentIsNotEmpty:
    def test_an_unknown_citation_is_none(self, workspace) -> None:
        assert read_rule(workspace, "R-999") is None

    def test_a_known_citation_carries_its_evidence(self, workspace) -> None:
        """Paths included: this is the technical view, and the audience is the
        reading that will propose against it. D-115's separation is about
        published business pages, not about what a reading may see."""
        _accept(workspace)

        found = read_rule(workspace, "R-1")

        assert found["citation"] == "R-1"
        assert found["anchors"][0]["path"] == "rules.py"
        assert found["anchors"][0]["repository"] == "billing"
        # Which ground supports it, so a reading can tell a rule read from a
        # ticket's own changes from one grounded in mainline (D-072).
        assert "grounded_in" in found["anchors"][0]

    def test_an_unknown_area_returns_nothing_and_says_what_exists(
        self, workspace
    ) -> None:
        _accept(workspace, area="payments")

        found = read_catalogue(workspace, area="no such area")

        assert found.rules == ()
        # The real ones, so the caller can correct itself rather than conclude
        # the product has no documented rules.
        assert found.areas == ("payments",)


# -- the gate ------------------------------------------------------------------


class TestItIsAFrontDoorAndIsGated:
    """D-045 named this hole when it chose MCP: redaction and the credential
    refusal gate on the provider path, and a gate covering only the first door
    is decoration. CON-123 then shipped the defect twice — a field added to
    what reaches the target, without the scan reaching it too."""

    def test_a_credential_in_an_accepted_statement_refuses(
        self, workspace
    ) -> None:
        _accept(
            workspace,
            name="leaky-rule",
            statement=f"The service authenticates with {AWS_KEY}.",
        )

        with pytest.raises(PayloadRefused):
            read_catalogue(workspace)

    def test_reading_one_rule_is_gated_too(self, workspace) -> None:
        """Both doors or neither. A narrower read is not a safer one."""
        _accept(
            workspace,
            name="leaky-rule",
            statement=f"The service authenticates with {AWS_KEY}.",
        )

        with pytest.raises(PayloadRefused):
            read_rule(workspace, "R-1")

    def test_the_refusal_says_the_scan_knows_known_formats_only(
        self, workspace
    ) -> None:
        """An empty scan is not a clean bill of health, and every other gate
        in Constat says so rather than implying one."""
        _accept(
            workspace,
            name="leaky-rule",
            statement=f"The service authenticates with {AWS_KEY}.",
        )

        with pytest.raises(PayloadRefused) as raised:
            read_catalogue(workspace)

        assert "known formats only" in str(raised.value)

    def test_an_accepted_override_returns_it_and_reports_the_findings(
        self, workspace
    ) -> None:
        _accept(
            workspace,
            name="leaky-rule",
            statement=f"The service authenticates with {AWS_KEY}.",
        )

        found = read_catalogue(workspace, accept_scan_findings=True)

        assert found.rules
        assert found.scan_findings

    def test_a_business_figure_is_not_refused(self, workspace) -> None:
        """Credentials only, deliberately. `scan_disclosure` is for a page
        published to a business audience, and its commercial detector refuses
        "a transfer above 500 euros is refused" — this project's own canonical
        example of a legitimate business rule (D-095)."""
        _accept(
            workspace,
            name="transfer-limit",
            statement="A transfer above 500 euros is refused.",
        )

        assert read_catalogue(workspace).rules


# -- it writes nothing ---------------------------------------------------------


class TestItWritesNothing:
    def test_no_run_is_recorded(self, workspace) -> None:
        """An export records a run when a human accepted findings, because the
        payload then left and the decision is an event. Here the same
        acceptance is reported to the caller and the read is repeatable, so a
        run row would be an event with no decision in it."""
        _accept(workspace)
        before = workspace.execute("SELECT COUNT(*) AS n FROM run").fetchone()["n"]

        read_catalogue(workspace)
        read_rule(workspace, "R-1")

        after = workspace.execute("SELECT COUNT(*) AS n FROM run").fetchone()["n"]
        assert after == before

    def test_no_operation_is_recorded(self, workspace) -> None:
        _accept(workspace)
        before = workspace.execute(
            "SELECT COUNT(*) AS n FROM operation"
        ).fetchone()["n"]

        read_catalogue(workspace)

        after = workspace.execute(
            "SELECT COUNT(*) AS n FROM operation"
        ).fetchone()["n"]
        assert after == before


# -- over the wire -------------------------------------------------------------


class TestOverTheTools:
    @pytest.fixture
    def home(self, tmp_path: Path) -> str:
        from constat.cli import main

        ws = str(tmp_path / "ws")
        main(["--workspace", ws, "init"])
        clone = distinct_subject(tmp_path, "billing", "LIMIT = 250\n")
        main(["--workspace", ws, "repo", "add", str(clone), "--name", "billing"])
        main(["--workspace", ws, "ticket", "add", "622", "--no-provider"])
        with Workspace.open(ws) as workspace:
            _accept(workspace)
        return ws

    def _call(self, home: str, tool: str, **arguments):
        server = build_server(home)
        result = asyncio.run(server.call_tool(tool, arguments))
        return json.loads(result.content[0].text)

    def test_the_catalogue_tool_returns_the_accepted_rules(self, home) -> None:
        answer = self._call(home, "read_catalogue_tool")

        assert [r["name"] for r in answer["rules"]] == ["daily-limit"]

    def test_the_catalogue_tool_says_what_an_empty_area_means(self, home) -> None:
        """A tool that returned `[]` for an undocumented area would be read as
        "the area has no rules", which is a claim nobody made."""
        answer = self._call(home, "read_catalogue_tool", area="no such area")

        assert answer["rules"] == []
        assert "not a statement that it has none" in answer["note"]

    def test_the_rule_tool_reports_an_unknown_citation_as_absent(
        self, home
    ) -> None:
        answer = self._call(home, "read_rule_tool", citation="R-999")

        assert answer["found"] is False
        assert "no such rule" in answer["note"]

    def test_the_rule_tool_returns_the_rule(self, home) -> None:
        answer = self._call(home, "read_rule_tool", citation="R-1")

        assert answer["found"] is True
        assert answer["statement"]
        assert answer["anchors"]

    def test_adding_them_did_not_add_a_way_to_decide(self, home) -> None:
        """The property the whole surface rests on, re-asserted now that the
        tool list has grown. Checked against the live list rather than the
        source, so a tool added by a decorator anywhere shows up."""
        server = build_server(home)
        names = [t.name for t in asyncio.run(server.list_tools())]

        assert sorted(names) == sorted(EXPOSED_TOOLS)
        for forbidden in FORBIDDEN_TOOLS:
            assert not any(forbidden in name for name in names)

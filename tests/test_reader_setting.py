"""Tests for the reader setting (D-060).

D-059 made a rule-generating command refuse when nothing could read the
evidence, and the signal for "something else will read it" was
`--no-provider` on every invocation. That punished the recommended workflow:
on MCP the host supplies the model, so having no provider is correct.

How evidence gets read belongs to a *setup*, not an invocation. These tests
are mostly about that: the setting is remembered, it is consulted, the default
leans towards the refusal, and an existing workspace does not have one
switched off by a migration.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from helpers import rewind_workspace

from constat.cli import EXIT_OK, EXIT_PROVIDER, EXIT_USAGE, main
from constat.errors import InvalidInput
from constat.store import SCHEMA_VERSION, READER_MCP, READER_PROVIDER, Settings, TicketStore, Workspace

from test_ai import make_subject


@pytest.fixture
def home(tmp_path: Path, monkeypatch) -> str:
    """A workspace with one repository and no provider configured."""
    monkeypatch.delenv("CONSTAT_AI_PROVIDER", raising=False)
    ws = str(tmp_path / "ws")
    main(["--workspace", ws, "init"])
    main([
        "--workspace", ws, "repo", "add",
        str(make_subject(tmp_path, "billing")), "--name", "billing",
    ])
    return ws


class TestTheSettingIsConsulted:
    def test_mcp_does_not_ask_for_a_provider(self, home):
        """The point of the whole entry."""
        main(["--workspace", home, "config", "reader", "mcp"])
        assert main(["--workspace", home, "ticket", "add", "622"]) == EXIT_OK

    def test_provider_still_refuses(self, home):
        """D-059 is amended, not reverted. The case it was built for — a
        provider workspace with nothing configured — still fails."""
        assert main(["--workspace", home, "ticket", "add", "622"]) == EXIT_PROVIDER

    def test_document_follows_the_same_setting(self, home):
        main(["--workspace", home, "config", "reader", "mcp"])
        main(["--workspace", home, "ticket", "add", "622"])
        assert main(["--workspace", home, "gather", "622"]) == EXIT_OK

    def test_the_setting_survives_the_process(self, home):
        """It is a setup, so it has to outlive the command that set it."""
        main(["--workspace", home, "config", "reader", "mcp"])
        with Workspace.open(home) as ws:
            assert Settings(ws).reader == READER_MCP

    def test_it_can_be_set_at_creation(self, tmp_path: Path):
        ws = str(tmp_path / "fresh")
        assert main(["--workspace", ws, "init", "--reader", "mcp"]) == EXIT_OK
        with Workspace.open(ws) as workspace:
            assert Settings(workspace).reader == READER_MCP

    def test_it_can_be_changed_back(self, home):
        main(["--workspace", home, "config", "reader", "mcp"])
        main(["--workspace", home, "config", "reader", "provider"])
        assert main(["--workspace", home, "ticket", "add", "622"]) == EXIT_PROVIDER


class TestTheDefaultLeansTowardsTheRefusal:
    def test_a_new_workspace_expects_a_provider(self, tmp_path: Path):
        ws = str(tmp_path / "fresh")
        main(["--workspace", ws, "init"])
        with Workspace.open(ws) as workspace:
            assert Settings(workspace).reader == READER_PROVIDER

    def test_a_workspace_that_never_said_is_treated_as_strict(self, home):
        """Belt and braces: even with the row deleted, the default holds."""
        with Workspace.open(home) as ws:
            with ws.transaction() as tx:
                tx.execute("DELETE FROM setting WHERE key = 'reader'")
            assert Settings(ws).reader == READER_PROVIDER

    def test_init_tells_an_mcp_user_what_to_do(self, tmp_path: Path, capsys):
        """The one time they meet this, they should fix it permanently rather
        than learn a flag to repeat."""
        main(["--workspace", str(tmp_path / "fresh"), "init"])
        out = capsys.readouterr().out

        assert "config reader mcp" in out

    def test_the_refusal_names_the_cure_first(self, home, capsys):
        main(["--workspace", home, "ticket", "add", "622"])
        err = capsys.readouterr().err

        assert "constat config reader mcp" in err
        assert err.index("config reader mcp") < err.index("CONSTAT_AI_PROVIDER=anthropic")


class TestTheOverrideStillWorks:
    def test_no_provider_works_on_a_provider_workspace(self, home):
        """The genuine one-off: gather evidence without spending anything."""
        code = main([
            "--workspace", home, "ticket", "add", "622", "--no-provider"
        ])
        assert code == EXIT_OK

    def test_it_does_not_change_the_setting(self, home):
        """A per-run override must not quietly reconfigure the workspace."""
        main(["--workspace", home, "ticket", "add", "622", "--no-provider"])
        with Workspace.open(home) as ws:
            assert Settings(ws).reader == READER_PROVIDER


class TestMigrationDoesNotChangeBehaviour:
    def test_an_existing_workspace_becomes_strict(self, tmp_path: Path):
        """Schema 7 had no setting, and refused without a provider. Migrating
        it to `mcp` would silently switch that off — a migration must not
        change behaviour on a guess."""
        import sqlite3

        ws = str(tmp_path / "old")
        main(["--workspace", ws, "init"])
        db = Path(ws) / "workspace.db"

        # Rewound by the shared helper, which knows every later schema's
        # additions. Doing it inline here meant three test files each undoing
        # the same migrations by hand, and every new migration broke all of
        # them.
        rewind_workspace(db, 7)

        with Workspace.open(ws) as workspace:   # migrates 7 -> current
            # Asserted against SCHEMA_VERSION rather than a literal, so the
            # next migration does not have to come back and edit this.
            assert workspace.schema_version == SCHEMA_VERSION
            assert Settings(workspace).reader == READER_PROVIDER


class TestTheSettingIsValidated:
    def test_an_unknown_reader_is_refused(self, home):
        with Workspace.open(home) as ws:
            with pytest.raises(InvalidInput, match="must be one of"):
                Settings(ws).set_reader("telepathy")

    def test_the_cli_refuses_one_too(self, home, capsys):
        """Validated in the runner since CON-135, because the accepted set
        depends on the key — so this asserts the *behaviour* rather than
        argparse's SystemExit: exit 2, and a message naming the alternatives.
        That is the stronger assertion, and it is what the refusal has to
        keep being worth."""
        assert main(["--workspace", home, "config", "reader", "telepathy"]) == 2

        err = capsys.readouterr().err
        assert "telepathy" in err
        assert "mcp" in err and "provider" in err

    def test_settings_are_not_append_only(self, home):
        """Deliberately unlike every other table here. A setting says how the
        workspace is operated, never what anyone decided, so a history of
        changes would imply an authority it does not have."""
        with Workspace.open(home) as ws:
            settings = Settings(ws)
            settings.set_reader(READER_MCP)
            settings.set_reader(READER_PROVIDER)

            rows = ws.execute("SELECT * FROM setting WHERE key = 'reader'").fetchall()
            assert len(rows) == 1


class TestTheNoRulesNoteMatchesTheReader:
    """Found by using it. On an MCP workspace, "no AI provider is configured"
    reports a misconfiguration to someone whose setup is correct and complete
    — product rule 1's failure mode in the product's own output, which is the
    same shape of bug D-056 fixed one layer up.

    The note is set in one place (`gather`) and the CLI follows it. They each
    worked it out separately at first, and said different things.
    """

    def test_an_mcp_workspace_is_not_told_it_is_misconfigured(self, home, capsys):
        main(["--workspace", home, "config", "reader", "mcp"])
        main(["--workspace", home, "ticket", "add", "622"])
        out = capsys.readouterr().out

        assert "no AI provider is configured" not in out
        assert "reads through an agent" in out

    def test_it_says_what_to_do_instead(self, home, capsys):
        main(["--workspace", home, "config", "reader", "mcp"])
        main(["--workspace", home, "ticket", "add", "622"])
        out = capsys.readouterr().out

        assert "ask your agent" in out

    def test_a_provider_workspace_keeps_the_original_note(self, home, capsys):
        """D-041's wording must survive: there, the configuration really is
        the problem."""
        main(["--workspace", home, "ticket", "add", "622", "--no-provider"])
        out = capsys.readouterr().out

        assert "no AI provider is configured" in out

    def test_the_document_body_says_the_same_thing(self, home):
        """The line and the body must not diverge — the line is what most
        people read, and the body is what gets published."""
        from constat.ai import MCP_READER_NOTE
        from constat.store import TicketStore, Workspace

        main(["--workspace", home, "config", "reader", "mcp"])
        main(["--workspace", home, "ticket", "add", "622"])

        with Workspace.open(home) as ws:
            body = TicketStore(ws).document("622").body

        assert MCP_READER_NOTE in body
        assert "No AI provider is configured" not in body

    def test_a_published_document_does_not_report_a_fault(self, home):
        """This body is what reaches a wiki (D-058). Telling a business reader
        that Constat is misconfigured, when it is not, is worse there than in
        a terminal."""
        from constat.store import TicketStore, Workspace

        main(["--workspace", home, "config", "reader", "mcp"])
        main(["--workspace", home, "ticket", "add", "622"])

        with Workspace.open(home) as ws:
            body = TicketStore(ws).document("622").body

        assert "not a fault" in body


class TestOneConfigCommand:
    """`config` is one command over a settings table (CON-135, D-137).

    Three keys had identical shapes — a value, omitted to show it — and the
    split meant nothing could print them all, which is the first question
    anybody has about a workspace they did not set up.
    """

    def test_bare_config_shows_every_setting(self, home, capsys):
        """What the split could not answer: it printed the help, which lists
        the keys and none of the values."""
        capsys.readouterr()

        assert main(["--workspace", home, "config"]) == EXIT_OK

        out = capsys.readouterr().out
        assert "reader:" in out
        assert "merge-on-accept:" in out
        assert "target:" in out

    def test_one_key_still_shows_just_that_one(self, home, capsys):
        capsys.readouterr()

        assert main(["--workspace", home, "config", "reader"]) == EXIT_OK

        out = capsys.readouterr().out
        assert "reader:" in out
        assert "merge-on-accept" not in out

    def test_unset_is_refused_on_a_key_that_always_has_a_value(
        self, home, capsys
    ):
        """`--unset` belongs to `target` alone. Silently ignoring it on
        another key would leave somebody believing they had cleared it."""
        capsys.readouterr()

        assert main(["--workspace", home, "config", "reader", "--unset"]) == 2

        err = capsys.readouterr().err
        assert "cannot be unset" in err

    def test_unset_without_a_key_is_refused(self, home, capsys):
        capsys.readouterr()

        assert main(["--workspace", home, "config", "--unset"]) == 2

        assert "needs a key" in capsys.readouterr().err

    def test_an_unknown_key_is_refused_by_the_parser(self, home):
        """The key *is* a closed set, so argparse still validates it — only
        the value had to move into the runner, because what it accepts
        depends on the key."""
        with pytest.raises(SystemExit):
            main(["--workspace", home, "config", "nonsense"])

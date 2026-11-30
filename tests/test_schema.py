"""Properties of the schema itself, independent of any one migration.

These tests are not about a feature. They are about the **shape** of the store,
and they live in their own file because the one that mattered most used to live
in `tests/test_releases.py` — housed there incidentally, because schema 21
happened to be the migration that first wrote it down. Removing the release
concept (CON-131) would have deleted the only check of a property the schema
comments have claimed since CON-81, which is the near-miss D-109 recorded when
deleting `test_models.py` nearly dropped the only coverage of `Frozen`.

So: a test that guards every migration belongs beside none of them.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from constat.store import Workspace
from constat.store.schema import MIGRATIONS, SCHEMA_VERSION, requires_sqlite

from helpers import rewind_workspace

EQUAL_FROM = 19
"""The oldest schema a migrated workspace is known to match a fresh one from.

**Not a claim that older ones diverge harmlessly — a statement of what is
checked.** The test this file inherited wound back to 20 only, so nothing below
that was ever compared. Generalising it found real pre-existing drift at every
point from 18 down, in two kinds:

- **Column order** in `rule`, `behaviour`, `example`, `anchor`,
  `rule_proposal`, `rule_version` and the two frozen detail tables. `ALTER
  TABLE` appends, and the fresh DDL lists those columns where they read best,
  so the two disagree on order from the migration that added each one.
- **A trigger's message.** Migration 19 writes `rule_retirement is
  append-only: a retirement cannot be undone`; the fresh DDL says `… undone —
  accept a new rule`.

Neither is a correctness bug today: no query depends on column order, and the
trigger aborts identically either way. Both are exactly what this property
exists to catch, so they are **raised as CON-132 and not fixed here** —
CON-131 is a removal, and widening it into a schema-alignment pass is how a
focused diff stops being one.
"""


def _shape(workspace) -> dict[str, object]:
    """Every table's columns, and every index and trigger, for comparison.

    **Tables are compared by `PRAGMA table_info`, not by their SQL text.** The
    fresh DDL carries its `--` comments inside `sqlite_master.sql` and a
    migration's does not, so comparing the text could never match however it
    was normalised — and the text is not the structure anyway. The pragma
    gives name, type, nullability, default and primary key, in order, which is
    what a query actually depends on.

    Indexes and triggers *are* compared by SQL, with whitespace collapsed: the
    fresh DDL is formatted for reading and a migration's is written on one
    line, and the difference that matters is what they say.
    """
    shape: dict[str, object] = {}
    for row in workspace.execute(
        "SELECT name, type, sql FROM sqlite_master "
        "WHERE name NOT LIKE 'sqlite_%' ORDER BY name"
    ):
        if row["type"] == "table":
            shape[f"table:{row['name']}"] = tuple(
                (c["name"], c["type"], c["notnull"], c["dflt_value"], c["pk"])
                for c in workspace.execute(f"PRAGMA table_info({row['name']})")
            )
        else:
            shape[f"{row['type']}:{row['name']}"] = " ".join(
                (row["sql"] or "").split()
            )
    return shape


def _rewound(home: Path, to_version: int) -> Path:
    """A real workspace wound back to `to_version`, with a ticket in it.

    Built and wound back rather than written as hand-rolled DDL for an old
    schema: the latter tests the transcription, not the migration.
    """
    with Workspace.create(home) as ws:
        ws.execute(
            "INSERT INTO ticket (reference, created_at) VALUES ('402', '2026-01-01')"
        )
    rewind_workspace(home / "workspace.db", to_version)
    return home


class TestAMigratedWorkspaceMatchesAFreshOne:
    """The property the schema comments have claimed since CON-81.

    `ALTER TABLE` cannot add an inline `UNIQUE`, so a migration has to use an
    explicit index — and two shapes of the same table is a difference waiting
    to surprise somebody. Compared across every table, index and trigger.
    """

    @pytest.mark.parametrize(
        "from_version", [v for v in sorted(MIGRATIONS) if v >= EQUAL_FROM]
    )
    def test_from_every_version_the_property_holds_for(
        self, tmp_path: Path, from_version: int
    ):
        """Parametrised over a range of rewind points, not one.

        A migration that *removes* something is the case this catches and a
        single rewind point would not: schema 21 creates `release` and schema
        24 drops it, so a workspace wound back inside that window has to
        arrive at the same shape as one that never had either.
        """
        migrated = _rewound(tmp_path / f"old-{from_version}", from_version)
        with Workspace.open(migrated) as ws:
            assert ws.schema_version == SCHEMA_VERSION
            was_migrated = _shape(ws)

        with Workspace.create(tmp_path / f"fresh-{from_version}") as ws:
            was_fresh = _shape(ws)

        assert was_migrated == was_fresh

    def test_the_existing_data_survives_the_whole_chain(self, tmp_path: Path):
        """Structure matching is not enough: a migration that dropped and
        recreated a table would pass the shape check and lose the rows."""
        migrated = _rewound(tmp_path / "old", EQUAL_FROM)

        with Workspace.open(migrated) as ws:
            rows = ws.execute("SELECT reference FROM ticket").fetchall()

        assert [row["reference"] for row in rows] == ["402"]


class TestRemovingTheRelease:
    """Schema 24 drops `release` and `rule_version.release_id` (CON-131).

    The live workspace declared none, so the empty case is the one that will
    actually run — and it is the one that proves least. These exercise a
    workspace that *used* the concept, because that is what the migration was
    written for.
    """

    def _with_a_release(self, home: Path) -> Path:
        """A schema-23 workspace holding a release and a version agreed for it."""
        _rewound(home, 23)
        connection = sqlite3.connect(home / "workspace.db")
        try:
            connection.execute(
                "INSERT INTO release (id, name, declared_by, created_at) "
                "VALUES (1, '2026.11', 'A Reviewer', '2026-11-21T09:00:00+00:00')"
            )
            connection.execute(
                "INSERT INTO rule (id, name, statement, created_at) "
                "VALUES (1, 'daily-limit', 'A transfer above the daily limit "
                "is refused.', '2026-11-21T09:00:00+00:00')"
            )
            # A proposal needs the run that produced it, and a run needs the
            # document it belongs to: the chain from a frozen version back to
            # the evidence a human read is NOT NULL the whole way, which is
            # D-073 enforced by the schema rather than by convention.
            connection.execute(
                "INSERT INTO document (id, ticket_id, created_at, updated_at) "
                "SELECT 1, id, '2026-11-21T09:00:00+00:00', "
                "'2026-11-21T09:00:00+00:00' FROM ticket WHERE reference = '402'"
            )
            connection.execute(
                "INSERT INTO run (id, document_id, kind, started_at) "
                "VALUES (1, 1, 'submit_reply', '2026-11-21T09:00:00+00:00')"
            )
            connection.execute(
                "INSERT INTO rule_proposal "
                "(id, run_id, name, statement, provider, created_at) "
                "VALUES (1, 1, 'daily-limit', 'A transfer above the daily "
                "limit is refused.', 'mcp', '2026-11-21T09:00:00+00:00')"
            )
            connection.execute(
                "INSERT INTO rule_version (id, rule_id, version_no, name, "
                " statement, from_rule_proposal_id, created_at, release_id) "
                "VALUES (1, 1, 1, 'daily-limit', 'A transfer above the daily "
                "limit is refused.', 1, '2026-11-21T09:00:00+00:00', 1)"
            )
            connection.commit()
        finally:
            connection.close()
        return home

    def test_a_workspace_that_used_a_release_migrates(self, tmp_path: Path):
        home = self._with_a_release(tmp_path / "used")

        with Workspace.open(home) as ws:
            assert ws.schema_version == SCHEMA_VERSION
            tables = {
                row["name"]
                for row in ws.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
            columns = {
                row["name"] for row in ws.execute("PRAGMA table_info(rule_version)")
            }

        assert "release" not in tables
        assert "release_id" not in columns

    def test_the_frozen_version_survives_losing_its_release(self, tmp_path: Path):
        """The decision the release hung off is the durable part (product rule
        5). Dropping the label must not touch the version a human accepted."""
        home = self._with_a_release(tmp_path / "used")

        with Workspace.open(home) as ws:
            rows = ws.execute(
                "SELECT name, statement, version_no FROM rule_version"
            ).fetchall()

        assert len(rows) == 1
        assert rows[0]["name"] == "daily-limit"
        assert rows[0]["version_no"] == 1

    def test_it_matches_a_fresh_workspace_afterwards(self, tmp_path: Path):
        """Having held a release must leave no trace in the shape — an index or
        a trigger left behind would make this workspace unlike every other."""
        home = self._with_a_release(tmp_path / "used")
        with Workspace.open(home) as ws:
            was_migrated = _shape(ws)

        with Workspace.create(tmp_path / "fresh") as ws:
            was_fresh = _shape(ws)

        assert was_migrated == was_fresh


class TestTheSqliteRequirement:
    """Schema 24 drops a column, which needs SQLite 3.35 (2021).

    Stated and checked rather than assumed. `rewind_workspace` has used
    `DROP COLUMN` since it was written, so the *suite* has always needed 3.35;
    CON-131 is the first time the *product* does, and a user on an older
    library must be told which version they have rather than watching a
    migration fail part-way.
    """

    def test_the_requirement_is_the_version_drop_column_landed_in(self):
        assert requires_sqlite() == (3, 35, 0)

    def test_this_interpreter_meets_it(self):
        have = tuple(int(part) for part in sqlite3.sqlite_version.split("."))
        assert have >= requires_sqlite(), (
            f"this SQLite is {sqlite3.sqlite_version}; the migrations need "
            "3.35 or later"
        )

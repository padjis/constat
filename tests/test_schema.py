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

from helpers import REWINDABLE_FROM, rewind_workspace

EQUAL_FROM = REWINDABLE_FROM
"""The oldest schema a migrated workspace is compared against a fresh one from.

**Computed, and it is now every version a rewind can build** (CON-132, D-142).
It was 19, written by hand, and the entry recording why said plainly that
nothing below had ever been compared and that generalising the test found real
drift at every point from 18 down — in two kinds:

- **Column order** in eight tables. `ALTER TABLE` appends, and the fresh DDL
  listed each column where it read best, so the two disagreed from the
  migration that added it. Settled by aligning the DDL to what the migrations
  produce. Aligning the *data* instead would mean rebuilding the tables that
  hold every frozen decision, which migration 23 already declined to do for a
  smaller reason.
- **A trigger's message.** Migration 19 wrote "a retirement cannot be undone";
  the fresh DDL said "… undone — accept a new rule". Settled by migration 26,
  which recreates the trigger, so a workspace that passed through 19 converges
  instead of carrying the shorter text forever.

**What is still not covered, and why it is a floor rather than a gap.**
Migration 4 rebuilds a table — create a replacement, copy, drop the original,
rename — and no helper should try to invert that by pattern-matching. So a
rewind cannot construct a workspace at or below that version, and
`REWINDABLE_FROM` is computed as one past it. A future rebuild moves the
boundary by itself rather than quietly invalidating what this file claims.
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


class TestNoCommaHidesInAComment:
    """A comma inside a `CREATE TABLE` body breaks a later `DROP COLUMN`.

    Found by misdiagnosing it (D-142). The first explanation was "a `--`
    comment inside a `CREATE TABLE` breaks `DROP COLUMN`", written from one
    error message and wrong: comments are fine, and so are parentheses inside
    them. What breaks is a **comma**, in either comment style, because SQLite
    rewrites the stored DDL by splitting column definitions on commas and does
    not skip comment text. The comma reads as a column separator and the
    rewritten DDL comes out malformed — "incomplete input".

    It is latent, not immediate: the table works perfectly until something
    drops a column from it, which may be months later and will be somebody
    else's migration. `rule_version` carried one for a day, and that is the
    table holding every frozen decision.

    Not fixable in SQLite from here, and entirely avoidable: notes go above
    the `CREATE TABLE`, not inside it.
    """

    def _table_bodies(self) -> dict[str, str]:
        import re

        from constat.store import schema as schema_module

        source = Path(schema_module.__file__).read_text()
        return {
            match.group(1): match.group(2)
            for match in re.finditer(
                r"CREATE TABLE (\w+) \((.*?)^\);", source, re.M | re.S
            )
        }

    def test_no_comment_inside_a_table_body_contains_a_comma(self) -> None:
        offenders = []
        for table, body in self._table_bodies().items():
            for number, line in enumerate(body.split("\n"), 1):
                comment = None
                if line.strip().startswith("--"):
                    comment = line.strip()
                elif "--" in line:
                    comment = line.split("--", 1)[1]
                if comment and "," in comment:
                    offenders.append(f"{table} line {number}: {comment.strip()[:60]}")

        assert not offenders, (
            "a comma inside a CREATE TABLE body breaks a later `ALTER TABLE "
            "DROP COLUMN` with \"incomplete input\", even inside a comment. "
            "Move the note above the CREATE TABLE.\n  " + "\n  ".join(offenders)
        )

    def test_the_failure_is_real_and_this_is_what_it_looks_like(self) -> None:
        """Asserted against SQLite rather than taken on trust, because the
        first explanation of this was wrong and plausible."""
        connection = sqlite3.connect(":memory:")
        connection.execute(
            "CREATE TABLE t (\n a INTEGER,\n -- one, two\n b TEXT)"
        )

        with pytest.raises(sqlite3.OperationalError) as raised:
            connection.execute("ALTER TABLE t DROP COLUMN b")

        assert "incomplete input" in str(raised.value)
        connection.close()

    def test_without_the_comma_the_same_drop_succeeds(self) -> None:
        """The control. It is the comma, not the comment."""
        connection = sqlite3.connect(":memory:")
        connection.execute(
            "CREATE TABLE t (\n a INTEGER,\n -- one two\n b TEXT)"
        )

        connection.execute("ALTER TABLE t DROP COLUMN b")

        assert [r[1] for r in connection.execute("PRAGMA table_info(t)")] == ["a"]
        connection.close()


class TestTheRewindCannotDriftFromTheMigrations:
    """What CON-132 was really about (D-142).

    The property below was only ever checked from version 19, and the rewind
    that makes it checkable was driven by three maps a person maintained by
    hand beside `MIGRATIONS`. They drifted, and nothing said so: `attribution`
    was listed as introduced at 8 when `MIGRATIONS[8]` is what adds it, so a
    workspace at 8 could not be wound back at all — invisible, because nothing
    wound back that far. The release line, added and removed in one day, had to
    be put into one map and then moved to another: the same trap re-set within
    hours.

    So the maps are derived from `MIGRATIONS`, and these tests are about the
    derivation rather than the schema.
    """

    def test_a_statement_shape_it_cannot_invert_is_a_failure(self) -> None:
        """Not a skip. A statement quietly ignored would let a rewind build a
        workspace that never existed, and the property below would then be
        proved about a fiction."""
        import helpers

        original = helpers.MIGRATIONS
        helpers.MIGRATIONS = {1: ("VACUUM",)}
        try:
            with pytest.raises(AssertionError) as raised:
                helpers._migration_effects()
        finally:
            helpers.MIGRATIONS = original

        assert "cannot invert" in str(raised.value)

    def test_a_column_is_dated_to_the_version_it_exists_from(self) -> None:
        """`MIGRATIONS[8]` adds `attribution`, so it exists from 9. The
        hand-written map said 8, which is the off-by-one that made 8
        unrewindable."""
        from helpers import INTRODUCED_AT

        dated = {
            version
            for version, columns in INTRODUCED_AT.items()
            if ("rule_proposal_decision", "attribution") in columns
        }

        assert dated == {9}

    def test_the_floor_is_computed_from_the_migrations(self) -> None:
        """Migration 4 rebuilds a table, and no helper should invert that by
        pattern. The boundary moves by itself if another rebuild lands, rather
        than leaving this file claiming coverage it has lost."""
        from helpers import REWINDABLE_FROM

        rebuilds = [
            version
            for version, statements in MIGRATIONS.items()
            if any("RENAME TO" in " ".join(s.split()).upper() for s in statements)
        ]

        # The version the rebuild *arrives at*: a workspace there has it
        # behind it and needs only later migrations undone.
        assert REWINDABLE_FROM == max(rebuilds) + 1
        assert REWINDABLE_FROM == 5

    def test_every_version_above_the_floor_is_parametrised(self) -> None:
        """The thing the old `EQUAL_FROM = 19` quietly excluded."""
        from helpers import REWINDABLE_FROM

        assert EQUAL_FROM == REWINDABLE_FROM
        covered = [v for v in sorted(MIGRATIONS) if v >= EQUAL_FROM]
        assert covered == list(range(REWINDABLE_FROM, max(MIGRATIONS) + 1))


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

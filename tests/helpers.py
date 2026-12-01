"""Helpers for building throwaway repositories and catalogue state in tests.

Kept out of conftest.py so they can be imported explicitly rather than arriving
as fixtures. Tests must not depend on the real subject repositories being
present, or on anything about the machine running them.

**Why the catalogue seeding lives here.** `Catalogue` used to carry
`add_rule`, `add_behaviour` and `add_anchor`. No CLI or MCP path ever reached
them — a rule is created only by `Review.accept` (D-048) — so they were a
writable door into the governance store that production could not use and
nothing guarded. They now live here, where a writable door is harmless, and
`Catalogue` is read-only.

Seeding writes rows directly, on purpose. A test about `rules_matching` or
`unmatched_paths` does not care how the rule got there, and routing every
fixture through a rule proposal and an acceptance would make those tests
slower and about something else. Tests that *are* about how a rule comes to
exist use `Review.accept`, which is the real path.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from constat.store.schema import MIGRATIONS

# Committing requires an identity, and the machine's own config must not leak
# into fixtures. Passed per-invocation rather than written to a config file.
IDENTITY = [
    "-c",
    "user.name=Test Fixture",
    "-c",
    "user.email=fixture@example.invalid",
    "-c",
    "commit.gpgsign=false",
]


def git(repo: Path, *args: str) -> str:
    """Run git in `repo` and return stdout, raising on failure."""
    result = subprocess.run(
        ["git", *IDENTITY, *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def commit_file(repo: Path, name: str, content: str, message: str) -> str:
    """Write a file, commit it, and return the commit SHA."""
    (repo / name).write_text(content)
    git(repo, "add", name)
    git(repo, "commit", "-m", message)
    return git(repo, "rev-parse", "HEAD")


# -- catalogue seeding --------------------------------------------------------


def seed_rule(
    workspace,
    name: str,
    statement: str = "A seeded business rule.",
    behaviours: tuple[str, ...] = (),
    anchors: tuple = (),
) -> int:
    """Put a rule in the catalogue directly, and return its id.

    `anchors` takes either a glob or a `(glob, repository_alias)` pair. An
    unknown alias is stored as an unscoped anchor rather than refused: this is
    a fixture, and validating a test's own input is not its job.
    """
    cursor = workspace.execute(
        "INSERT INTO rule (name, statement, created_at) VALUES (?, ?, ?)",
        (name, statement, _now()),
    )
    rule_id = int(cursor.lastrowid)

    for description in behaviours:
        seed_behaviour(workspace, name, description)
    for anchor in anchors:
        if isinstance(anchor, str):
            seed_anchor(workspace, name, anchor)
        else:
            seed_anchor(workspace, name, *anchor)
    return rule_id


def seed_behaviour(workspace, rule_name: str, description: str) -> None:
    """Add one behaviour to a seeded rule."""
    workspace.execute(
        "INSERT INTO behaviour (rule_id, description, created_at) VALUES (?, ?, ?)",
        (_rule_id(workspace, rule_name), description, _now()),
    )


def seed_anchor(
    workspace, rule_name: str, path_glob: str, repository_alias: str | None = None
) -> None:
    """Add one anchor to a seeded rule, optionally scoped to a repository."""
    repository_id = None
    if repository_alias is not None:
        row = workspace.execute(
            "SELECT id FROM repository WHERE alias = ?", (repository_alias,)
        ).fetchone()
        repository_id = int(row["id"]) if row is not None else None
    workspace.execute(
        "INSERT INTO anchor (rule_id, repository_id, path_glob, created_at) "
        "VALUES (?, ?, ?, ?)",
        (_rule_id(workspace, rule_name), repository_id, path_glob, _now()),
    )


def _rule_id(workspace, name: str) -> int:
    row = workspace.execute(
        "SELECT id FROM rule WHERE name = ? ORDER BY id DESC LIMIT 1", (name,)
    ).fetchone()
    if row is None:
        raise AssertionError(f"test fixture error: no seeded rule named {name!r}")
    return int(row["id"])


def _now() -> str:
    from constat.store.workspace import utc_now

    return utc_now()


# -- winding a workspace back for migration tests -----------------------------

APPEND_ONLY_TRIGGERS = {
    "rule_proposal": (
        "rule_proposal_is_append_only_update",
        "BEFORE UPDATE ON rule_proposal BEGIN "
        "SELECT RAISE(ABORT, 'rule_proposal is append-only: a reading "
        "cannot be edited'); END",
    ),
}
"""Triggers that must come off before a column can be dropped, and go back on
after. Only the ones a rewind actually trips."""

def _migration_effects() -> tuple[dict, dict, dict, int]:
    """What each migration adds and takes away, read from `MIGRATIONS`.

    **Derived, because the hand-written version was wrong and nothing said so**
    (CON-132, D-142). Three maps used to list the tables and columns each
    migration introduced, maintained by whoever wrote the migration, and they
    drifted: `attribution` was recorded as introduced at 8 when `MIGRATIONS[8]`
    is what adds it — so it exists from 9. That off-by-one made a workspace at
    8 unrewindable, and was invisible because nothing rewound that far. The
    release line, added and removed in one day, needed an entry put into one
    map and then moved to another: the same trap, set again.

    A migration keyed `k` takes a workspace *from* `k` *to* `k + 1`, so
    everything it creates exists from `k + 1`.

    Returns `(columns, tables, restores, rewindable_from)`:

    - `columns[v]` — `(table, column)` pairs that exist from version `v`
    - `tables[v]` — tables that exist from version `v`
    - `restores[v]` — statements putting back what the migration *to* `v`
      removed, each one the statement that had created the object
    - `rewindable_from` — the oldest version a rewind can honestly build, one
      past the newest migration that rebuilt a table. Migration 4 creates a
      replacement, copies, drops the original and renames, and nothing should
      try to invert that by pattern-matching.

    Only the statement shapes migrations actually use are parsed, and an
    unrecognised one **raises**. Skipping it would let a rewind build a
    workspace that never existed, which is worse than a test that will not run.
    """
    columns: dict[int, list[tuple[str, str]]] = {}
    tables: dict[int, list[str]] = {}
    restores: dict[int, list[str]] = {}

    # Every creating statement seen so far, by the object it creates, so a
    # later DROP can be undone with whatever last made it. A trigger recreated
    # with a corrected message appears twice, and the most recent is the one
    # that stood immediately before the drop.
    created: dict[tuple[str, str], str] = {}

    create_table = re.compile(r"^CREATE TABLE (\w+)", re.I)
    add_column = re.compile(r"^ALTER TABLE (\w+) ADD COLUMN (\w+)", re.I)
    drop_column = re.compile(r"^ALTER TABLE (\w+) DROP COLUMN (\w+)", re.I)
    create_other = re.compile(r"^CREATE (?:UNIQUE )?(INDEX|TRIGGER) (\w+)", re.I)
    drop_other = re.compile(r"^DROP (TABLE|INDEX|TRIGGER) (\w+)", re.I)
    data_only = re.compile(r"^(INSERT|UPDATE|DELETE)\b", re.I)
    # A table rebuild — create a replacement, copy, drop the original, rename
    # — is what migration 4 does, and nothing should try to invert it by
    # pattern. A rewind cannot construct a workspace at or below such a
    # version, and `REWINDABLE_FROM` below says so instead of a test pretending
    # to cover it.
    rebuild = re.compile(r"^ALTER TABLE (\w+) RENAME TO (\w+)", re.I)

    not_invertible: list[int] = []

    for version in sorted(MIGRATIONS):
        arrives_at = version + 1
        for statement in MIGRATIONS[version]:
            text = " ".join(statement.split())

            if rebuild.match(text):
                not_invertible.append(arrives_at)
                continue

            match = create_table.match(text)
            if match:
                tables.setdefault(arrives_at, []).append(match.group(1))
                created["table", match.group(1).lower()] = statement
                continue

            match = add_column.match(text)
            if match:
                table, column = match.group(1), match.group(2)
                columns.setdefault(arrives_at, []).append((table, column))
                created["column", f"{table}.{column}".lower()] = statement
                continue

            match = create_other.match(text)
            if match:
                created[match.group(1).lower(), match.group(2).lower()] = statement
                continue

            match = drop_other.match(text)
            if match:
                key = (match.group(1).lower(), match.group(2).lower())
                if key in created:
                    restores.setdefault(arrives_at, []).append(created[key])
                continue

            match = drop_column.match(text)
            if match:
                key = ("column", f"{match.group(1)}.{match.group(2)}".lower())
                if key in created:
                    restores.setdefault(arrives_at, []).append(created[key])
                continue

            if data_only.match(text):
                # Shape is what a rewind reproduces. A migration's INSERT runs
                # again on the way back up, so undoing it buys nothing.
                continue

            raise AssertionError(
                f"migration {version} has a statement this helper cannot "
                f"invert: {text[:80]!r}. Teach `_migration_effects` the shape "
                "rather than letting a rewind build a workspace that never "
                "existed."
            )

    # Dependency order, not drop order. A migration drops an index before the
    # column it covers, because SQLite insists; putting it back means the
    # reverse, and restoring in the order the drops appeared raised "no such
    # column: release_id". Tables, then columns, then indexes, then triggers
    # is sufficient for every shape here, and is checked by the test comparing
    # a rewound workspace against a fresh one.
    def rank(statement: str) -> int:
        text = " ".join(statement.split()).upper()
        if text.startswith("CREATE TABLE"):
            return 0
        if text.startswith("ALTER TABLE"):
            return 1
        if "INDEX" in text.split(" ", 3)[:3][-1] or text.startswith("CREATE UNIQUE INDEX"):
            return 2
        if "TRIGGER" in text:
            return 3
        return 2

    for key in restores:
        restores[key].sort(key=rank)

    # The oldest version a rewind can honestly build. `not_invertible` already
    # holds the version each rebuild *arrives at* — a workspace there has the
    # rebuild behind it and needs only later migrations undone — so the newest
    # of those is the floor, not one past it. Computed, so a future rebuild
    # moves the boundary rather than quietly invalidating what the test claims.
    floor = max(not_invertible) if not_invertible else min(MIGRATIONS)
    return columns, tables, restores, floor


INTRODUCED_AT, TABLES_INTRODUCED_AT, RESTORED_AT, REWINDABLE_FROM = (
    _migration_effects()
)
"""Computed from `MIGRATIONS` rather than written by hand — see above.

`RESTORED_AT[v]` replaces the old `REMOVED_AT`: a statement listed there is
re-run when winding back to a version at or after the one that created the
object and before the one that dropped it, which the loop below derives from
the keys instead of carrying a `present_from` by hand."""


def rewind_workspace(db: Path, to_version: int) -> None:
    """Make a current workspace look like one created at `to_version`.

    Drops every column and table introduced after that version and sets
    `schema_meta`, so opening it runs the real migrations.
    """
    import sqlite3

    connection = sqlite3.connect(db)
    try:
        # Restored first, before any column is dropped: putting a table back
        # cannot depend on what is about to come off, but dropping a column
        # from a restored table could.
        #
        # `gone_at` is the version the object stopped existing at, so anything
        # dropped on the way *to* a version above the one we want has to come
        # back. Whether it existed at `to_version` is then decided by the drop
        # loops below, which take it away again if it arrived later.
        for gone_at, statements in sorted(RESTORED_AT.items()):
            if to_version >= gone_at:
                continue
            for statement in statements:
                # Replaced, not added. A migration that *recreates* an object
                # — migration 26 corrects a trigger's message — leaves the
                # fresh workspace holding the new version, so restoring the
                # old one has to take it off first. Without this, winding back
                # to 26 raised "trigger already exists".
                shape = re.match(
                    r"^CREATE (?:UNIQUE )?(TABLE|INDEX|TRIGGER) (\w+)",
                    " ".join(statement.split()),
                    re.I,
                )
                if shape is not None:
                    connection.execute(
                        f"DROP {shape.group(1).upper()} IF EXISTS {shape.group(2)}"
                    )
                connection.execute(statement)

        dropped_triggers: set[str] = set()
        for version, columns in sorted(INTRODUCED_AT.items(), reverse=True):
            # `version` is the version the column exists *from*, so a
            # workspace at `to_version` has it only if it arrived at or before
            # then. The hand-written map was keyed one lower and this read
            # `<=`, which is the off-by-one that made 8 unrewindable.
            if version <= to_version:
                continue
            for table, column in columns:
                if table in APPEND_ONLY_TRIGGERS and table not in dropped_triggers:
                    name, _ = APPEND_ONLY_TRIGGERS[table]
                    connection.execute(f"DROP TRIGGER IF EXISTS {name}")
                    dropped_triggers.add(table)
                # SQLite refuses to drop an indexed column, so any index
                # mentioning it comes off first. Discovered rather than listed:
                # a map of index names would be one more thing to remember on
                # the next migration, which is what this helper exists to stop.
                for (index_name,) in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'index' "
                    "AND tbl_name = ? AND sql LIKE ?",
                    (table, f"%{column}%"),
                ).fetchall():
                    connection.execute(f"DROP INDEX IF EXISTS {index_name}")
                connection.execute(f"ALTER TABLE {table} DROP COLUMN {column}")

        for version, tables in sorted(TABLES_INTRODUCED_AT.items(), reverse=True):
            if version <= to_version:
                continue
            for table in tables:
                connection.execute(f"DROP TABLE IF EXISTS {table}")

        for table in dropped_triggers:
            name, body = APPEND_ONLY_TRIGGERS[table]
            connection.execute(f"CREATE TRIGGER {name} {body}")

        connection.execute(
            "UPDATE schema_meta SET schema_version = ? WHERE id = 1", (to_version,)
        )
        connection.commit()
    finally:
        connection.close()

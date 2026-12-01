"""No business page names a file, class or method (CON-109, D-115).

Product rule 8 asks for a business explanation **and** a technical evidence
view, *not conflated*. The catalogue page used to render
`- in 237feed-ui: src/components/Hero.tsx` under every rule, which is the
second view inside the first: a reader who wants to know what the product does
is handed a TypeScript path, and a reader who wants the evidence is better
served by the views built for it.

**The property has regressed twice**, which is why it is asserted here across
every page kind instead of once per renderer:

- **D-117** — the business repository had Java in it. D-115 took paths off the
  catalogue page, and an hour later a ticket page carrying 6 KB of
  `backend/src/main/java/…` went to the same repository, linked from the
  index. CON-109 had been scoped to a *renderer* when what mattered was the
  *target*.
- **D-120** — `render_state` and `render_area` emitted the same rule prose
  from two places, and only one of them knew which directory it was writing
  from. A property proved on one renderer said nothing about the other.

So the test below enumerates the business page kinds and checks all of them,
and `test_every_business_page_kind_is_covered_here` fails if a new kind is
added to `publish/port.py` without being added here. A guard that has to be
remembered is the thing that failed twice.

**What this does not assert.** A rule *statement* is written by a person who
approved it, and one could legitimately say "the site serves a robots.txt".
The property is about what Constat's renderers emit from the evidence — the
anchors — not about vocabulary a human chose.

Product rule 2 is not weakened: the anchors stay stored and stay inspectable
in `rule show`, which `test_product_state.py` asserts.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import constat.publish.port as port
from constat.operations import (
    area_labels,
    area_page,
    product_state,
    published_pages,
    render_area,
    render_index,
    render_state,
)
from constat.store import Registry, Workspace

from helpers import seed_rule
from test_runs import distinct_subject


#: Paths of the shape that actually reached a business page, from the three
#: ecosystems in the live registered set.
CODE_ANCHORS = (
    ("backend/src/main/java/padjis/feed/backend/service/DeleteService.java", "billing"),
    ("src/components/Hero.tsx", "billing"),
    ("api/src/main/resources/application.properties", "billing"),
)

#: Each business page kind, by the constant that names it in `port`.
COVERED_KINDS = ("STATE_REFERENCE", "INDEX_REFERENCE", "AREA_PREFIX")


@pytest.fixture
def documented(tmp_path: Path):
    """A workspace whose rules are anchored to real-looking code paths."""
    with Workspace.create(tmp_path / "ws") as ws:
        Registry(ws).add(
            str(distinct_subject(tmp_path, "billing", "LIMIT = 250\n")),
            alias="billing",
        )
        seed_rule(
            ws,
            "an-article-is-retired-in-two-stages-by-age",
            statement="An article is archived after 30 days and destroyed after 90.",
            anchors=CODE_ANCHORS,
        )
        yield ws


def _business_pages(workspace) -> dict[str, str]:
    """Every business page kind, rendered. One per kind is enough: the kinds
    differ in renderer, not in how many of them there are."""
    state = product_state(workspace)
    pages = {
        port.STATE_REFERENCE: render_state(state),
        port.INDEX_REFERENCE: render_index(
            published_pages(workspace), areas=tuple(state.by_area())
        ),
    }
    labels = area_labels(state)
    for area, states in state.by_area().items():
        pages[area_page(area)] = render_area(area, states, labels)
    return pages


class TestNoBusinessPageNamesCode:
    def test_no_path_appears_on_any_of_them(self, documented) -> None:
        for reference, body in _business_pages(documented).items():
            for path, _alias in CODE_ANCHORS:
                assert path not in body, f"{path} is on {reference}"

    def test_not_even_the_filename_alone(self, documented) -> None:
        """A bare `DeleteService.java` is the same disclosure one directory
        shorter, and the first fix for this stripped only the leading path."""
        for reference, body in _business_pages(documented).items():
            for path, _alias in CODE_ANCHORS:
                leaf = path.rsplit("/", 1)[-1]
                assert leaf not in body, f"{leaf} is on {reference}"

    def test_no_source_extension_appears(self, documented) -> None:
        """The class of thing rather than the instance, so a path shape this
        fixture does not happen to use is caught too."""
        for reference, body in _business_pages(documented).items():
            for extension in (".java", ".tsx", ".ts", ".py", ".properties"):
                assert extension not in body, f"{extension} is on {reference}"

    def test_the_rule_itself_is_still_there(self, documented) -> None:
        """The failure mode of a strip-everything fix: a page that names no
        code because it names nothing."""
        pages = _business_pages(documented)

        assert "an-article-is-retired-in-two-stages-by-age" in (
            pages[port.STATE_REFERENCE] + "".join(pages.values())
        )


class TestTheGuardCannotBeOutgrown:
    def test_every_business_page_kind_is_covered_here(self) -> None:
        """The guard that stops this test going stale.

        D-117 happened because the property was proved of the pages that
        existed when it was written, and a new page kind arrived without it.
        `port` names each kind in a `_REFERENCE` or `_PREFIX` constant, so a
        new one fails here until it is added to `COVERED_KINDS` and to
        `_business_pages` above.
        """
        declared = {
            name
            for name in dir(port)
            if name.endswith(("_REFERENCE", "_PREFIX"))
        }

        assert declared == set(COVERED_KINDS), (
            "a business page kind was added to publish/port.py without being "
            "checked for code references. Add it to COVERED_KINDS and to "
            "_business_pages, or D-115 holds only for the pages that happened "
            "to exist when this was written."
        )

    def test_every_covered_kind_is_one_is_generated_accepts(self) -> None:
        """And the other direction: a constant listed here that the target
        does not treat as generated would be checked on a page nobody
        publishes."""
        for name in COVERED_KINDS:
            value = getattr(port, name)
            reference = f"{value}x" if name.endswith("_PREFIX") else value
            assert port.is_generated(reference), name

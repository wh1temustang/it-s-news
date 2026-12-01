"""Several stories on one page: an edition.

An edition groups checked stories into sections, like a daily digest with
World, Business and Local news. Each story is an article and its storyboard,
drawn as on its own page, and the page opens with a link to every section.
Like a single story, the page is one self-contained file.

The manifest and the model are shared by every approach; see
itsnews_common.edition for the manifest's shape, host markup (Story.extra,
`head`, `foot`) and the element ids on the page.

This approach adds one rule of its own, checked here on top of the shared
edition check: the showpiece. At most one story per edition may carry
`"showpiece": true` in the manifest (the shared check enforces the count),
and that story must open with a hero scene — the cover number is what
makes it the showpiece. A hero anywhere else in the edition is a cover
with nothing to cover, so a non-showpiece story must not open with one.
(A single story on its own page may still open with a hero; this rule is
about editions, where the showpiece is the one cover.)
"""
from __future__ import annotations

from itsnews_common.edition import Edition, EditionError, Section, Story, edition_schema, load

from .kit import KIT

__all__ = ["Edition", "EditionError", "Section", "Story", "check", "edition_schema", "load",
           "render"]

render = KIT.render_edition


def check(issue: Edition, templates=None) -> list[str]:
    """The shared edition check, plus the showpiece rules."""
    errors = KIT.check_edition(issue, templates)
    for section in issue.sections:
        for n, story in enumerate(section.stories, 1):
            scenes = story.storyboard.get("scenes") or []
            opens_with_hero = bool(scenes) and scenes[0].get("template") == "hero"
            name = story.article.path.name if story.article.path else ""
            where = f"{section.id}, story {n}" + (f" ({name})" if name else "")
            if story.showpiece and not opens_with_hero:
                errors.append(
                    f"{where}: the showpiece story must open with a hero "
                    "scene — its first scene is the cover number, so the "
                    "reader meets the big figure first."
                )
            elif not story.showpiece and opens_with_hero:
                errors.append(
                    f"{where}: a hero on a story that is not the showpiece. "
                    "Mark the story \"showpiece\": true in the manifest, or "
                    "open with another template — one cover per edition."
                )
    return errors

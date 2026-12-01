"""The morning runbook routes every template, and only real ones.

The runbook is the short path an agent reads for routine editions, so a
template missing from its routing table is one the agent never picks,
and a row for a template that no longer exists sends it nowhere.
"""
from __future__ import annotations

import re
import unittest

from template_rendering.kit import KIT

RUNBOOK = KIT.agent_dir / "runbook.md"


def routed() -> set[str]:
    """Template ids in the runbook's routing table, column two."""
    text = RUNBOOK.read_text(encoding="utf-8")
    return set(re.findall(r"^\|[^|]+\| `([a-z-]+)` \|", text, re.M))


class RunbookTests(unittest.TestCase):
    def test_every_template_is_routed(self):
        missing = set(KIT.load_templates()) - routed()
        self.assertFalse(missing, f"add a routing row to agent/runbook.md for: {sorted(missing)}")

    def test_every_routed_template_exists(self):
        unknown = routed() - set(KIT.load_templates())
        self.assertFalse(unknown, f"agent/runbook.md routes to unknown templates: {sorted(unknown)}")


if __name__ == "__main__":
    unittest.main()

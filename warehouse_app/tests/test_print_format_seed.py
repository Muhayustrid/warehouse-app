import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

# Same frappe stub bootstrap as the other host-side unit tests.
_p = Path(__file__).resolve()
_apps = None
for parent in _p.parents:
    if (parent / "production_app" / "production_app" / "tests" / "frappe_stub.py").is_file():
        _apps = parent
        break
    if (parent / "apps" / "production_app" / "production_app" / "tests" / "frappe_stub.py").is_file():
        _apps = parent / "apps"
        break

if not _apps:
    raise RuntimeError("Cannot locate production_app frappe_stub")

sys.path.insert(0, str(_apps / "production_app" / "production_app" / "tests"))
sys.path.insert(0, str(_p.parents[2]))

import frappe_stub

if not getattr(sys.modules.get("frappe"), "__file__", None):
    frappe_stub.setup_frappe_stub()

from warehouse_app import upgrade


class TestPrintFormatSeed(unittest.TestCase):
    def _run(self, ensure):
        existing = SimpleNamespace(
            html="user-edited print format",
            custom_format=1,
            print_format_type="Jinja",
            save=Mock(),
        )
        frappe_mock = SimpleNamespace(
            db=SimpleNamespace(exists=Mock(return_value=True), commit=Mock()),
            get_doc=Mock(return_value=existing),
        )

        with patch.object(upgrade, "frappe", frappe_mock):
            result = ensure()

        self.assertEqual(result, "unchanged")
        frappe_mock.get_doc.assert_not_called()
        existing.save.assert_not_called()
        self.assertEqual(existing.html, "user-edited print format")

    def test_existing_pick_list_format_is_left_untouched(self):
        self._run(upgrade.ensure_format_print_pick_list)

    def test_existing_packing_slip_format_is_left_untouched(self):
        self._run(upgrade.ensure_format_print_packing_slip)

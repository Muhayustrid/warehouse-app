import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from warehouse_app import upgrade


class TestPickListPrintFormatSeed(unittest.TestCase):
	def test_existing_format_is_left_untouched(self):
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
			result = upgrade.ensure_format_print_pick_list()

		self.assertEqual(result, "unchanged")
		frappe_mock.get_doc.assert_not_called()
		existing.save.assert_not_called()
		self.assertEqual(existing.html, "user-edited print format")

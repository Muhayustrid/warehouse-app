import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import flt

from warehouse_app.warehouse_app.production import (
	_allowed_warehouses,
	create_work_order,
	production_context,
)


def configure_recipe(bom_name):
	settings = frappe.get_doc("Warehouse App Settings")
	original = [row.bom for row in settings.production_boms]
	if bom_name not in original:
		settings.set("production_boms", [{"bom": name} for name in original + [bom_name]])
		settings.save(ignore_permissions=True)
	return original


def restore_recipes(names):
	settings = frappe.get_doc("Warehouse App Settings")
	settings.set("production_boms", [{"bom": name} for name in names])
	settings.save(ignore_permissions=True)


class TestWarehouseProduction(IntegrationTestCase):
	def test_context_exposes_only_the_two_warehouses(self):
		context = production_context()
		self.assertEqual(len(context["warehouses"]), 2)
		self.assertEqual(
			{row["label"] for row in context["warehouses"]},
			{"Bahan Baku", "Barang Jadi"},
		)
		self.assertTrue(context["selected_warehouse"])

	def test_create_finishes_work_order_and_moves_stock(self):
		warehouse = _allowed_warehouses()[-1]
		company = warehouse["company"]
		suffix = frappe.generate_hash(length=6)
		fg_item = f"WAP-FG-{suffix}"
		rm_item = f"WAP-RM-{suffix}"
		for code in (fg_item, rm_item):
			frappe.get_doc(
				{
					"doctype": "Item",
					"item_code": code,
					"item_name": code,
					"item_group": frappe.db.get_single_value("Stock Settings", "item_group")
					or "Products",
					"stock_uom": "Pcs",
					"is_stock_item": 1,
					"standard_rate": 100,
				}
			).insert()

		# 1 Pack = 5 Pcs: proves material checks and BOM scaling use stock UOM.
		fg = frappe.get_doc("Item", fg_item)
		fg.custom_default_inventory_unit_of_measure = "Pack"
		fg.append("uoms", {"uom": "Pack", "conversion_factor": 5})
		fg.save()
		rm = frappe.get_doc("Item", rm_item)
		rm.append("uoms", {"uom": "Pack", "conversion_factor": 12})
		rm.save()

		receipt = frappe.get_doc(
			{
				"doctype": "Stock Entry",
				"stock_entry_type": "Material Receipt",
				"company": company,
				"items": [
					{"item_code": rm_item, "qty": 10, "basic_rate": 10, "t_warehouse": warehouse["name"]}
				],
			}
		)
		receipt.insert()
		receipt.submit()

		bom = frappe.get_doc(
			{
				"doctype": "BOM",
				"item": fg_item,
				"quantity": 1,
				"uom": "Pcs",
				"company": company,
				"items": [
					{
						"item_code": rm_item,
						"qty": 1,
						"uom": "Pack",
						"stock_uom": "Pcs",
					}
				],
			}
		)
		bom.flags.ignore_permissions = True
		bom.insert(ignore_permissions=True)
		bom.submit()
		original_recipes = configure_recipe(bom.name)
		context = production_context(warehouse["name"])
		row = next(item for item in context["boms"] if item["name"] == bom.name)
		self.assertEqual(row["display_uom"], "Pack")
		material = next(r for r in row["materials"] if r["item_code"] == rm_item)
		self.assertEqual(flt(material["qty"]), 12)

		result = None
		try:
			# 1 Pack = 5 Pcs output needs 5 x 12 = 60 Pcs material, only 10 on hand
			with self.assertRaises(frappe.ValidationError):
				create_work_order(bom.name, 1, warehouse["name"], uom="Pack")
			self.assertEqual(
				flt(frappe.db.get_value("Bin", {"item_code": rm_item, "warehouse": warehouse["name"]}, "actual_qty")),
				10,
			)

			receipt = frappe.get_doc(
				{
					"doctype": "Stock Entry",
					"stock_entry_type": "Material Receipt",
					"company": company,
					"items": [
						{
							"item_code": rm_item,
							"qty": 90,
							"basic_rate": 10,
							"t_warehouse": warehouse["name"],
						}
					],
				}
			)
			receipt.insert()
			receipt.submit()

			result = create_work_order(bom.name, 1, warehouse["name"], uom="Pack")
			self.assertEqual(
				frappe.db.get_value("Work Order", result["work_order"], "status"), "Completed"
			)
			self.assertEqual(
				frappe.db.get_value("Stock Entry", result["stock_entry"], "docstatus"), 1
			)
			self.assertEqual(
				flt(frappe.db.get_value("Bin", {"item_code": rm_item, "warehouse": warehouse["name"]}, "actual_qty")),
				40,
			)
			self.assertEqual(
				flt(frappe.db.get_value("Bin", {"item_code": fg_item, "warehouse": warehouse["name"]}, "actual_qty")),
				5,
			)
			self.assertEqual(result["display_qty"], 1)
			self.assertEqual(result["display_uom"], "Pack")
		finally:
			if result:
				se = frappe.get_doc("Stock Entry", result["stock_entry"])
				se.flags.ignore_permissions = True
				se.cancel()
				wo = frappe.get_doc("Work Order", result["work_order"])
				wo.flags.ignore_permissions = True
				wo.cancel()
			restore_recipes(original_recipes)
			bom.reload()
			if bom.docstatus == 1:
				bom.flags.ignore_permissions = True
				bom.cancel()
			frappe.delete_doc("BOM", bom.name, force=True, ignore_permissions=True)
			for code in (fg_item, rm_item):
				frappe.delete_doc("Item", code, force=True, ignore_permissions=True)

	def test_rejects_unselected_bom(self):
		warehouse = _allowed_warehouses()[-1]
		suffix = frappe.generate_hash(length=6)
		item = f"WAP-SKIP-{suffix}"
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": item,
				"item_name": item,
				"item_group": frappe.db.get_single_value("Stock Settings", "item_group")
				or "Products",
				"stock_uom": "Pcs",
				"is_stock_item": 1,
			}
		).insert()
		bom = frappe.get_doc(
			{
				"doctype": "BOM",
				"item": item,
				"quantity": 1,
				"company": warehouse["company"],
				"items": [{"item_code": item, "qty": 1, "uom": "Pcs", "stock_uom": "Pcs"}],
			}
		)
		bom.flags.ignore_permissions = True
		bom.insert(ignore_permissions=True)
		bom.submit()
		try:
			with self.assertRaises(frappe.ValidationError) as caught:
				create_work_order(bom.name, 1, warehouse["name"])
			self.assertIn("not selected in Warehouse App Settings", str(caught.exception))
		finally:
			bom.reload()
			if bom.docstatus == 1:
				bom.flags.ignore_permissions = True
				bom.cancel()
			frappe.delete_doc("BOM", bom.name, force=True, ignore_permissions=True)
			frappe.delete_doc("Item", item, force=True, ignore_permissions=True)

	def test_rejects_warehouse_outside_the_allowlist(self):
		with self.assertRaises(Exception):
			create_work_order("BOM-NOT-SELECTED", 1, "Gudang Produksi - JURI")

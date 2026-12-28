# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestBookfairStockBarcodes(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.option_group = cls.env["stock.barcodes.option.group"].create(
            {
                "name": "Assembly guide",
                "option_ids": [
                    Command.create(
                        {
                            "step": 1,
                            "name": "Location",
                            "field_name": "location_id",
                            "to_scan": True,
                            "required": True,
                            "filled_default": True,
                        }
                    ),
                    Command.create(
                        {
                            "step": 2,
                            "name": "Product",
                            "field_name": "product_id",
                            "to_scan": True,
                            "required": True,
                        }
                    ),
                    Command.create(
                        {
                            "step": 3,
                            "name": "Location Dest",
                            "field_name": "location_dest_id",
                            "filled_default": True,
                            "to_scan": False,
                            "required": True,
                        }
                    ),
                ],
            }
        )
        cls.stock_location = cls.env.ref("stock.stock_location_stock")
        cls.customer_location = cls.env.ref("stock.stock_location_customers")
        cls.picking_type = cls.env.ref("stock.picking_type_out")
        cls.picking_type.reservation_method = "manual"
        cls.picking_type.barcode_option_group_id = cls.option_group
        product_model = cls.env["product.product"]
        cls.book_isbn = product_model.create(
            {
                "name": "Math Book 6th Grade",
                "type": "product",
                "isbn": "978-0-306-40615-7",
                "barcode": "7890000000017",
            }
        )
        cls.book_ref = product_model.create(
            {
                "name": "History Book 6th Grade",
                "type": "product",
                "default_code": "BF-HIS6",
            }
        )
        cls.outsider = product_model.create(
            {
                "name": "Science Book 7th Grade",
                "type": "product",
                "barcode": "7890000000024",
            }
        )
        for product in (cls.book_isbn, cls.book_ref, cls.outsider):
            cls.env["stock.quant"]._update_available_quantity(
                product, cls.stock_location, 100
            )
        cls.picking = cls.env["stock.picking"].create(
            {
                "location_id": cls.stock_location.id,
                "location_dest_id": cls.customer_location.id,
                "picking_type_id": cls.picking_type.id,
                "move_ids": [
                    Command.create(
                        {
                            "name": product.name,
                            "product_id": product.id,
                            "product_uom_qty": 3,
                            "product_uom": product.uom_id.id,
                            "location_id": cls.stock_location.id,
                            "location_dest_id": cls.customer_location.id,
                        }
                    )
                    for product in (cls.book_isbn, cls.book_ref)
                ],
            }
        )
        cls.picking.action_confirm()
        cls.batch = cls.env["stock.picking.batch"].create(
            {"name": "Assembly guide 8050", "picking_ids": [(4, cls.picking.id)]}
        )
        cls.batch.action_confirm()
        cls.batch.action_assign()

    def _wizard(self):
        action = self.batch.action_barcode_scan()
        return self.env["wiz.stock.barcodes.read.picking"].browse(action["res_id"])

    def _scan(self, wizard, barcode):
        wizard._barcode_scanned = barcode
        wizard._on_barcode_scanned()
        wizard.dummy_on_barcode_scanned()

    def _qty_done(self, product):
        return sum(
            self.batch.move_line_ids.filtered(
                lambda line: line.product_id == product
            ).mapped("qty_done")
        )

    def test_scan_isbn_with_hyphens(self):
        wizard = self._wizard()
        self._scan(wizard, "978-0-306-40615-7")
        self.assertEqual(wizard.product_id, self.book_isbn)
        self.assertEqual(self._qty_done(self.book_isbn), 1)

    def test_scan_internal_reference(self):
        wizard = self._wizard()
        self._scan(wizard, "BF-HIS6")
        self.assertEqual(wizard.product_id, self.book_ref)
        self.assertEqual(self._qty_done(self.book_ref), 1)

    def test_scan_barcode_still_first(self):
        wizard = self._wizard()
        self._scan(wizard, "7890000000017")
        self.assertEqual(wizard.product_id, self.book_isbn)

    def test_product_out_of_the_guide_is_refused(self):
        self.option_group.only_planned_products = True
        wizard = self._wizard()
        self._scan(wizard, "7890000000024")
        self.assertEqual(wizard.message_type, "not_found")
        self.assertIn(self.outsider.name, wizard.message)
        self.assertFalse(self._qty_done(self.outsider))

    def test_product_out_of_the_guide_allowed_by_default(self):
        wizard = self._wizard()
        self._scan(wizard, "7890000000024")
        self.assertEqual(wizard.product_id, self.outsider)

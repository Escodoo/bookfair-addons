# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, models


class WizStockBarcodesReadPicking(models.TransientModel):
    _inherit = "wiz.stock.barcodes.read.picking"

    def _bookfair_planned_products(self):
        return self.get_moves_or_move_lines().product_id

    def process_barcode_product_id(self):
        if self.option_group_id.only_planned_products:
            product = self.env["product.product"].search(
                self.with_context(bookfair_stock_barcode=True)._barcode_domain(
                    self.barcode
                )
            )
            planned = self._bookfair_planned_products()
            if len(product) == 1 and planned and product not in planned:
                self._set_messagge_info(
                    "not_found",
                    _("%s is not in this transfer") % product.display_name,
                )
                return False
        return super().process_barcode_product_id()
